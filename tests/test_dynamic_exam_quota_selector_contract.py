from __future__ import annotations

import dataclasses
import importlib
import sqlite3
import tempfile
import unittest
from collections import Counter
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import (
    all_bank_text,
    bank_db_path,
    sqlite_question_row,
)


UNI_MATEMATICA_QUOTAS = {
    "aritmetica": 10,
    "algebra": 10,
    "geometria": 10,
    "trigonometria": 10,
}
UNI_CIENCIAS_QUOTAS = {
    "fisica": 20,
    "quimica": 20,
}


class DynamicExamQuotaSelectorContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = bank_db_path(self.tmp_path)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_selects_uni_matematica_exact_10_10_10_10_quotas(self) -> None:
        rows: list[dict[str, Any]] = []
        for course, topic in [
            ("aritmetica", "numeros_reales"),
            ("algebra", "factorizacion"),
            ("geometria", "triangulos"),
            ("trigonometria", "identidades"),
        ]:
            rows.extend(_rows(course, topic, 10))
        self._initialize_bank(rows)

        result = _select_dynamic_exam_questions(
            self,
            _request(
                _quota_entries(UNI_MATEMATICA_QUOTAS),
                _selections_for_topics(
                    {
                        "aritmetica": ["numeros_reales"],
                        "algebra": ["factorizacion"],
                        "geometria": ["triangulos"],
                        "trigonometria": ["identidades"],
                    },
                    UNI_MATEMATICA_QUOTAS,
                ),
                exam_type="matematica",
                random_seed=404,
            ),
            self.db_path,
        )

        selected = _assert_success(self, result, expected_count=40)
        self.assertEqual(UNI_MATEMATICA_QUOTAS, _course_counts(selected))
        self.assertEqual(list(range(1, 41)), [item["position"] for item in selected])

    def test_selects_uni_ciencias_exact_20_20_quotas(self) -> None:
        rows = []
        rows.extend(_rows("fisica", "cinematica", 20))
        rows.extend(_rows("quimica", "estequiometria", 20))
        self._initialize_bank(rows)

        result = _select_dynamic_exam_questions(
            self,
            _request(
                _quota_entries(UNI_CIENCIAS_QUOTAS),
                _selections_for_topics(
                    {
                        "fisica": ["cinematica"],
                        "quimica": ["estequiometria"],
                    },
                    UNI_CIENCIAS_QUOTAS,
                ),
                exam_type="ciencias",
                random_seed=404,
            ),
            self.db_path,
        )

        selected = _assert_success(self, result, expected_count=40)
        self.assertEqual(UNI_CIENCIAS_QUOTAS, _course_counts(selected))

    def test_selector_never_returns_duplicate_bank_question_ids(self) -> None:
        duplicate_id = "test-import:duplicate-aritmetica"
        rows = [
            _row("aritmetica", "numeros_reales", bank_question_id=duplicate_id),
            _row("aritmetica", "numeros_reales", bank_question_id=duplicate_id),
            _row("aritmetica", "numeros_reales"),
            _row("aritmetica", "numeros_reales"),
            _row("aritmetica", "numeros_reales"),
        ]
        self._initialize_bank(rows)

        result = _select_dynamic_exam_questions(
            self,
            _single_course_request("aritmetica", 3, ["numeros_reales"], random_seed=9),
            self.db_path,
        )

        selected = _assert_success(self, result, expected_count=3)
        bank_question_ids = [item["bank_question_id"] for item in selected]
        self.assertEqual(len(set(bank_question_ids)), len(bank_question_ids))

    def test_same_random_seed_reproduces_the_same_selection_order(self) -> None:
        self._initialize_bank(_rows("algebra", "factorizacion", 14))
        request = _single_course_request(
            "algebra",
            10,
            ["factorizacion"],
            random_seed=12345,
        )

        first = _select_dynamic_exam_questions(self, request, self.db_path)
        second = _select_dynamic_exam_questions(self, request, self.db_path)

        first_selected = _assert_success(self, first, expected_count=10)
        second_selected = _assert_success(self, second, expected_count=10)
        self.assertEqual(
            [item["bank_question_id"] for item in first_selected],
            [item["bank_question_id"] for item in second_selected],
        )

    def test_fails_when_a_course_cannot_cover_its_quota(self) -> None:
        self._initialize_bank(_rows("aritmetica", "numeros_reales", 9))

        result = _select_dynamic_exam_questions(
            self,
            _single_course_request("aritmetica", 10, ["numeros_reales"]),
            self.db_path,
        )

        _assert_failure(self, result)
        error_text = all_bank_text(result["errors"])
        self.assertIn("aritmetica", error_text)
        self.assertIn("quota", error_text)
        self.assertIn("insufficient", error_text)

    def test_does_not_compensate_missing_course_quota_with_another_course(self) -> None:
        rows = []
        rows.extend(_rows("aritmetica", "numeros_reales", 9))
        rows.extend(_rows("algebra", "factorizacion", 11))
        self._initialize_bank(rows)

        result = _select_dynamic_exam_questions(
            self,
            _request(
                [
                    _course_quota("aritmetica", 10),
                    _course_quota("algebra", 10),
                ],
                [
                    _selection("aritmetica", 10, ["numeros_reales"]),
                    _selection("algebra", 10, ["factorizacion"]),
                ],
                exam_type="matematica",
            ),
            self.db_path,
        )

        _assert_failure(self, result)
        self.assertIn("aritmetica", all_bank_text(result["errors"]))
        self.assertEqual([], _selected_questions(result))

    def test_does_not_select_questions_outside_selected_topic_range(self) -> None:
        rows = []
        rows.extend(_rows("algebra", "inecuaciones", 10))
        rows.extend(_rows("algebra", "factorizacion", 5))
        rows.extend(_rows("algebra", "ecuaciones", 5))
        self._initialize_bank(rows)

        result = _select_dynamic_exam_questions(
            self,
            _single_course_request(
                "algebra",
                10,
                ["factorizacion", "ecuaciones"],
                mode="topic_range",
                from_topic="factorizacion",
                to_topic="ecuaciones",
                random_seed=17,
            ),
            self.db_path,
        )

        selected = _assert_success(self, result, expected_count=10)
        self.assertEqual(
            {"factorizacion", "ecuaciones"},
            set(_topic_counts(selected)),
        )
        self.assertNotIn("inecuaciones", _topic_counts(selected))

    def test_does_not_compensate_insufficient_topic_quota_inside_same_course(self) -> None:
        rows = []
        rows.extend(_rows("humanidades", "comunicacion_y_lengua", 1))
        rows.extend(_rows("humanidades", "literatura", 3))
        self._initialize_bank(rows)

        result = _select_dynamic_exam_questions(
            self,
            _request(
                [
                    _course_quota(
                        "humanidades",
                        4,
                        allocation="topic_quotas",
                        topics=[
                            {"topic": "comunicacion_y_lengua", "quota": 2},
                            {"topic": "literatura", "quota": 2},
                        ],
                    )
                ],
                [
                    _selection(
                        "humanidades",
                        4,
                        ["comunicacion_y_lengua", "literatura"],
                    )
                ],
                exam_type="aptitud_academica",
            ),
            self.db_path,
        )

        _assert_failure(self, result)
        error_text = all_bank_text(result["errors"])
        self.assertIn("comunicacion_y_lengua", error_text)
        self.assertIn("topic", error_text)
        self.assertIn("insufficient", error_text)

    def test_excludes_restricted_inactive_and_pending_questions(self) -> None:
        rows = []
        rows.extend(_rows("aritmetica", "numeros_reales", 7))
        rows.append(
            _row(
                "aritmetica",
                "numeros_reales",
                bank_question_id="test-import:restricted-question",
                license_status="restricted",
            )
        )
        rows.append(
            _row(
                "aritmetica",
                "numeros_reales",
                bank_question_id="test-import:inactive-question",
                bank_status="inactive",
            )
        )
        rows.append(
            _row(
                "aritmetica",
                "numeros_reales",
                bank_question_id="test-import:pending-question",
                review_status="pending",
            )
        )
        self._initialize_bank(rows)

        result = _select_dynamic_exam_questions(
            self,
            _single_course_request("aritmetica", 10, ["numeros_reales"]),
            self.db_path,
        )

        _assert_failure(self, result)
        self.assertEqual([], _selected_questions(result))
        self.assertIn("aritmetica", all_bank_text(result["errors"]))

    def _initialize_bank(self, rows: list[dict[str, Any]]) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.db_path)) as connection:
            _create_questions_table(connection)
            for row in rows:
                _insert_question(connection, row)
            connection.commit()


def _select_dynamic_exam_questions(
    test_case: unittest.TestCase,
    request: dict[str, Any],
    db_path: Path,
) -> dict[str, Any]:
    module = _load_quota_selector_module(test_case)
    selector = getattr(module, "select_dynamic_exam_questions", None)
    if selector is None:
        test_case.fail(
            "Expected admilab.exams.quota_selector.select_dynamic_exam_questions"
        )
    result = _to_json_ready(selector(request, db_path=db_path))
    if not isinstance(result, dict):
        test_case.fail(f"Expected JSON-ready selector result, got: {result!r}")
    _assert_result_contract(test_case, result)
    return result


def _load_quota_selector_module(test_case: unittest.TestCase) -> Any:
    try:
        return importlib.import_module("admilab.exams.quota_selector")
    except ModuleNotFoundError as exc:
        if exc.name == "admilab.exams.quota_selector":
            test_case.fail("Expected admilab.exams.quota_selector for 004d T010")
        raise


def _assert_result_contract(
    test_case: unittest.TestCase,
    result: dict[str, Any],
) -> None:
    for key in ["ok", "selected_questions", "errors", "warnings"]:
        test_case.assertIn(key, result)
    test_case.assertIsInstance(result["ok"], bool)
    test_case.assertIsInstance(result["selected_questions"], list)
    test_case.assertIsInstance(result["errors"], list)
    test_case.assertIsInstance(result["warnings"], list)


def _assert_success(
    test_case: unittest.TestCase,
    result: dict[str, Any],
    *,
    expected_count: int,
) -> list[dict[str, Any]]:
    test_case.assertTrue(result["ok"], result)
    test_case.assertEqual([], result["errors"])
    selected = _selected_questions(result)
    test_case.assertEqual(expected_count, len(selected), result)
    for expected_position, question in enumerate(selected, start=1):
        _assert_selected_question_contract(test_case, question)
        test_case.assertEqual(expected_position, question["position"])
    return selected


def _assert_failure(test_case: unittest.TestCase, result: dict[str, Any]) -> None:
    test_case.assertFalse(result["ok"], result)
    test_case.assertNotEqual([], result["errors"], result)
    test_case.assertEqual([], _selected_questions(result), result)


def _assert_selected_question_contract(
    test_case: unittest.TestCase,
    question: dict[str, Any],
) -> None:
    for key in [
        "position",
        "bank_question_id",
        "source_name",
        "university",
        "course",
        "topic",
        "subtopic",
        "difficulty",
        "question_year",
        "exam_period",
        "has_correct_answer",
        "correct_answer",
        "bank_image_path",
        "image_sha256",
    ]:
        test_case.assertIn(key, question)


def _selected_questions(result: dict[str, Any]) -> list[dict[str, Any]]:
    return [_object_to_dict(question) for question in result["selected_questions"]]


def _course_counts(selected_questions: list[dict[str, Any]]) -> dict[str, int]:
    return dict(Counter(str(question["course"]) for question in selected_questions))


def _topic_counts(selected_questions: list[dict[str, Any]]) -> dict[str, int]:
    return dict(Counter(str(question["topic"]) for question in selected_questions))


def _single_course_request(
    course: str,
    quota: int,
    topics: list[str],
    *,
    mode: str = "all_topics",
    from_topic: str | None = None,
    to_topic: str | None = None,
    random_seed: int | None = 404,
) -> dict[str, Any]:
    return _request(
        [_course_quota(course, quota)],
        [
            _selection(
                course,
                quota,
                topics,
                mode=mode,
                from_topic=from_topic,
                to_topic=to_topic,
            )
        ],
        random_seed=random_seed,
    )


def _request(
    course_quotas: list[dict[str, Any]],
    topic_selections: list[dict[str, Any]],
    *,
    exam_type: str = "matematica",
    random_seed: int | None = 404,
) -> dict[str, Any]:
    total_quota = sum(int(course["quota"]) for course in course_quotas)
    return {
        "university": "uni",
        "exam_type": exam_type,
        "profile_mode": "fixed_quotas",
        "course_quotas": course_quotas,
        "topic_quotas": {
            quota["course"]: quota["topics"]
            for quota in course_quotas
            if quota.get("topics")
        },
        "topic_selections": topic_selections,
        "total_quota": total_quota,
        "total_questions": total_quota,
        "include_answer_key": False,
        "random_seed": random_seed,
        "alias": None,
        "watermark_text": None,
    }


def _quota_entries(quotas: dict[str, int]) -> list[dict[str, Any]]:
    return [_course_quota(course, quota) for course, quota in quotas.items()]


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
    if topics is not None:
        payload["topics"] = topics
    return payload


def _selections_for_topics(
    topics_by_course: dict[str, list[str]],
    quotas: dict[str, int],
) -> list[dict[str, Any]]:
    return [
        _selection(course, quotas[course], topics)
        for course, topics in topics_by_course.items()
    ]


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
            {"id": topic, "topic": topic, "order": index * 10}
            for index, topic in enumerate(topics, start=1)
        ],
    }
    if from_topic is not None:
        payload["from_topic"] = from_topic
    if to_topic is not None:
        payload["to_topic"] = to_topic
    return payload


def _rows(course: str, topic: str, count: int, **overrides: Any) -> list[dict[str, Any]]:
    return [_row(course, topic, **overrides) for _index in range(count)]


def _row(course: str, topic: str, **overrides: Any) -> dict[str, Any]:
    sequence = next(_ROW_SEQUENCE)
    external_id = f"quota-q{sequence:04d}"
    data = sqlite_question_row(
        bank_question_id=f"test-import:{external_id}",
        candidate_id=f"candidate-{external_id}",
        external_id=external_id,
        source_name="UNI quota selector sample",
        university="uni",
        institution="UNI",
        question_number=str(sequence),
        question_year=2024,
        exam_period="2024-I",
        course=course,
        topic=topic,
        subtopic=None,
        difficulty="intermedio",
        license_status="needs_review",
        review_status="approved",
        bank_status="active",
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


def _object_to_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return {str(key): _to_json_ready(item) for key, item in value.items()}
    if hasattr(value, "to_dict"):
        return _object_to_dict(value.to_dict())
    if dataclasses.is_dataclass(value):
        return _object_to_dict(dataclasses.asdict(value))
    raise AssertionError(f"Expected selected question mapping, got: {value!r}")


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
