from __future__ import annotations

import dataclasses
import importlib
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import bank_db_path, sqlite_question_row


class DynamicExamAvailabilityContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = bank_db_path(self.tmp_path)
        self._initialize_seed_bank()

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_availability_by_course_counts_only_eligible_questions(self) -> None:
        request = _request(
            [
                _course_quota("aritmetica", 3),
            ],
            [
                _selection("aritmetica", 3, ["numeros_reales", "fracciones"]),
            ],
        )

        report = _calculate_availability(self, request, self.db_path)

        _assert_report_contract(self, report)
        self.assertTrue(report["can_generate"], report)
        self.assertEqual(3, report["total_required"])
        self.assertEqual(3, report["total_available"])
        course = _course(report, "aritmetica")
        self.assertEqual(3, course["quota"])
        self.assertEqual(3, course["available"])
        self.assertTrue(course["can_fill_quota"])

    def test_availability_by_topic_uses_selected_topics_only(self) -> None:
        request = _request(
            [
                _course_quota("aritmetica", 3),
            ],
            [
                _selection("aritmetica", 3, ["numeros_reales", "fracciones"]),
            ],
        )

        report = _calculate_availability(self, request, self.db_path)

        topics = _topics(_course(report, "aritmetica"))
        self.assertEqual(
            {
                "numeros_reales": 2,
                "fracciones": 1,
            },
            {topic["topic"]: topic["available"] for topic in topics},
        )
        _assert_no_bank_rows(self, report)

    def test_availability_reports_required_quota_by_topic(self) -> None:
        request = _request(
            [
                _course_quota(
                    "humanidades",
                    4,
                    allocation="topic_quotas",
                    topics=[
                        {"topic": "comunicacion_y_lengua", "quota": 2},
                        {"topic": "literatura", "quota": 2},
                    ],
                ),
            ],
            [
                _selection(
                    "humanidades",
                    4,
                    ["comunicacion_y_lengua", "literatura"],
                ),
            ],
        )

        report = _calculate_availability(self, request, self.db_path)

        self.assertTrue(report["can_generate"], report)
        course = _course(report, "humanidades")
        self.assertEqual(4, course["available"])
        topics = _topics(course)
        self.assertEqual(
            {
                "comunicacion_y_lengua": (2, 2),
                "literatura": (2, 2),
            },
            {
                topic["topic"]: (topic["available"], topic["quota_required"])
                for topic in topics
            },
        )

    def test_availability_with_topic_range_counts_only_range_topics(self) -> None:
        request = _request(
            [
                _course_quota("algebra", 3),
            ],
            [
                _selection(
                    "algebra",
                    3,
                    ["factorizacion", "ecuaciones"],
                    mode="topic_range",
                    from_topic="factorizacion",
                    to_topic="ecuaciones",
                ),
            ],
        )

        report = _calculate_availability(self, request, self.db_path)

        self.assertTrue(report["can_generate"], report)
        self.assertEqual(3, report["total_available"])
        course = _course(report, "algebra")
        self.assertEqual(3, course["available"])
        self.assertEqual(
            ["factorizacion", "ecuaciones"],
            [topic["topic"] for topic in _topics(course)],
        )

    def test_can_generate_is_false_when_course_quota_is_insufficient(self) -> None:
        request = _request(
            [
                _course_quota("trigonometria", 2),
            ],
            [
                _selection("trigonometria", 2, ["identidades"]),
            ],
        )

        report = _calculate_availability(self, request, self.db_path)

        _assert_report_contract(self, report)
        self.assertFalse(report["can_generate"], report)
        self.assertEqual(2, report["total_required"])
        self.assertEqual(1, report["total_available"])
        course = _course(report, "trigonometria")
        self.assertEqual(1, course["available"])
        self.assertFalse(course["can_fill_quota"])
        self.assertTrue(report["errors"] or report["warnings"], report)

    def _initialize_seed_bank(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db_path)) as connection:
            _create_questions_table(connection)
            for row in _seed_rows():
                _insert_question(connection, row)
            connection.commit()


def _calculate_availability(
    test_case: unittest.TestCase,
    request: dict[str, Any],
    db_path: Path,
) -> dict[str, Any]:
    module = _load_availability_module(test_case)
    calculator = getattr(module, "calculate_dynamic_exam_availability", None)
    if calculator is None:
        test_case.fail(
            "Expected admilab.exams.availability."
            "calculate_dynamic_exam_availability for 004d T008"
        )
    result = _to_json_ready(calculator(request, db_path=db_path))
    if not isinstance(result, dict):
        test_case.fail(f"Expected JSON-ready availability report, got: {result!r}")
    return result


def _load_availability_module(test_case: unittest.TestCase) -> Any:
    try:
        return importlib.import_module("admilab.exams.availability")
    except ModuleNotFoundError as exc:
        if exc.name == "admilab.exams.availability":
            test_case.fail("Expected admilab.exams.availability for 004d T008")
        raise


def _assert_report_contract(
    test_case: unittest.TestCase,
    report: dict[str, Any],
) -> None:
    for key in [
        "can_generate",
        "total_required",
        "total_available",
        "courses",
        "errors",
        "warnings",
    ]:
        test_case.assertIn(key, report)
    test_case.assertIsInstance(report["can_generate"], bool)
    test_case.assertIsInstance(report["total_required"], int)
    test_case.assertIsInstance(report["total_available"], int)
    test_case.assertIsInstance(report["courses"], list)
    test_case.assertIsInstance(report["errors"], list)
    test_case.assertIsInstance(report["warnings"], list)
    _assert_no_bank_rows(test_case, report)


def _assert_no_bank_rows(test_case: unittest.TestCase, report: dict[str, Any]) -> None:
    serialized = json.dumps(report, ensure_ascii=True, sort_keys=True).lower()
    for forbidden in [
        "bank_question_id",
        "external_id",
        "bank_image_path",
        "source_path",
    ]:
        test_case.assertNotIn(forbidden, serialized)


def _course(report: dict[str, Any], course_id: str) -> dict[str, Any]:
    for course in report.get("courses", []):
        if isinstance(course, dict) and course.get("course") == course_id:
            return course
    raise AssertionError(f"Expected course {course_id} in report: {report}")


def _topics(course: dict[str, Any]) -> list[dict[str, Any]]:
    topics = course.get("topics")
    if not isinstance(topics, list):
        raise AssertionError(f"Expected topics list in course: {course}")
    for topic in topics:
        if not isinstance(topic, dict):
            raise AssertionError(f"Expected topic mapping, got: {topic!r}")
        for key in ["topic", "available"]:
            if key not in topic:
                raise AssertionError(f"Expected topic {key}: {topic}")
    return topics


def _request(
    course_quotas: list[dict[str, Any]],
    topic_selections: list[dict[str, Any]],
) -> dict[str, Any]:
    total_quota = sum(int(course["quota"]) for course in course_quotas)
    topic_quotas = {
        course["course"]: course["topics"]
        for course in course_quotas
        if course.get("topics")
    }
    return {
        "university": "uni",
        "exam_type": "matematica",
        "profile_mode": "fixed_quotas",
        "course_quotas": course_quotas,
        "topic_quotas": topic_quotas,
        "topic_selections": topic_selections,
        "total_quota": total_quota,
        "total_questions": total_quota,
        "include_answer_key": False,
        "random_seed": None,
        "alias": None,
        "watermark_text": None,
    }


def _course_quota(
    course: str,
    quota: int,
    *,
    allocation: str | None = None,
    topics: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "course": course,
        "quota": quota,
    }
    if allocation is not None:
        payload["allocation"] = allocation
    if topics:
        payload["topics"] = topics
    return payload


def _selection(
    course: str,
    quota: int,
    topics: list[str],
    *,
    mode: str = "all_topics",
    from_topic: str | None = None,
    to_topic: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "course": course,
        "mode": mode,
        "quota": quota,
        "selected_topics": [
            {
                "id": topic,
                "topic": topic,
                "order": index * 10,
            }
            for index, topic in enumerate(topics, start=1)
        ],
    }
    if from_topic is not None:
        payload["from_topic"] = from_topic
    if to_topic is not None:
        payload["to_topic"] = to_topic
    return payload


def _seed_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    rows.extend(_rows("aritmetica", "numeros_reales", 2))
    rows.extend(_rows("aritmetica", "fracciones", 1))
    rows.extend(_rows("algebra", "factorizacion", 1))
    rows.extend(_rows("algebra", "ecuaciones", 2))
    rows.extend(_rows("algebra", "inecuaciones", 2))
    rows.extend(_rows("humanidades", "comunicacion_y_lengua", 2))
    rows.extend(_rows("humanidades", "literatura", 2))
    rows.extend(_rows("trigonometria", "identidades", 1))
    rows.append(_row("aritmetica", "numeros_reales", bank_status="inactive"))
    rows.append(_row("aritmetica", "numeros_reales", review_status="pending"))
    rows.append(_row("aritmetica", "numeros_reales", license_status="restricted"))
    return rows


def _rows(course: str, topic: str, count: int) -> list[dict[str, Any]]:
    return [_row(course, topic) for _index in range(count)]


def _row(course: str, topic: str, **overrides: Any) -> dict[str, Any]:
    sequence = next(_ROW_SEQUENCE)
    external_id = f"q{sequence:03d}"
    data = sqlite_question_row(
        bank_question_id=f"test-import:candidate-{external_id}",
        candidate_id=f"candidate-{external_id}",
        external_id=external_id,
        university="uni",
        institution="UNI",
        question_number=str(sequence),
        course=course,
        topic=topic,
        subtopic=None,
        difficulty="intermedio",
        license_status="needs_review",
        bank_image_path=f"data/approved/images/{external_id}.png",
        image_sha256=f"sha-{external_id}",
    )
    data.update(overrides)
    return data


def _create_questions_table(connection: sqlite3.Connection) -> None:
    columns = [
        "id INTEGER PRIMARY KEY AUTOINCREMENT",
        *[
            f"{column} {_column_type(column)}"
            for column in sqlite_question_row()
        ],
    ]
    connection.execute(f"CREATE TABLE questions ({', '.join(columns)})")


def _column_type(column: str) -> str:
    if column in {"question_year", "has_correct_answer"}:
        return "INTEGER"
    return "TEXT"


def _insert_question(connection: sqlite3.Connection, row: dict[str, Any]) -> None:
    columns = list(row)
    placeholders = ", ".join("?" for _column in columns)
    column_sql = ", ".join(columns)
    values = [row[column] for column in columns]
    connection.execute(
        f"INSERT INTO questions ({column_sql}) VALUES ({placeholders})",
        values,
    )


def _to_json_ready(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _to_json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_json_ready(item) for item in value]
    if hasattr(value, "to_dict"):
        return _to_json_ready(value.to_dict())
    if dataclasses.is_dataclass(value):
        return _to_json_ready(dataclasses.asdict(value))
    return value


def _counter() -> Any:
    number = 1
    while True:
        yield number
        number += 1


_ROW_SEQUENCE = _counter()


if __name__ == "__main__":
    unittest.main()
