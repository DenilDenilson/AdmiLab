from __future__ import annotations

import dataclasses
import json
import sqlite3
import tempfile
import unittest
from collections import Counter
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import (
    TINY_PNG_BYTES,
    all_bank_text,
    bank_db_path,
    object_to_dict,
    sha256_hex,
    sqlite_question_row,
    write_bank_image,
)


UNI_MATEMATICA_QUOTAS = {
    "aritmetica": 10,
    "algebra": 10,
    "geometria": 10,
    "trigonometria": 10,
}

UNI_MATEMATICA_TOPIC_RANGES = {
    "aritmetica": ["numeros_reales", "fracciones"],
    "algebra": ["factorizacion", "ecuaciones"],
    "geometria": ["triangulos", "poligonos"],
    "trigonometria": ["identidades", "ecuaciones_trigonometricas"],
}

OUT_OF_RANGE_TOPICS = {
    "aritmetica": "porcentajes",
    "algebra": "inecuaciones",
    "geometria": "circunferencia",
    "trigonometria": "funciones_trigonometricas",
}


class DynamicExamGenerationEndToEndContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = bank_db_path(self.tmp_path)
        self.output_dir = self.tmp_path / "data" / "generated"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_generates_uni_matematica_pdf_manifest_and_respects_dynamic_ranges(
        self,
    ) -> None:
        self._initialize_bank(_sufficient_uni_matematica_rows(self.tmp_path))
        before_snapshot = _database_snapshot(self.db_path)

        request = _dynamic_uni_matematica_request()
        report = _generate_dynamic_exam_pdf(
            self,
            request=request,
            db_path=self.db_path,
            output_dir=self.output_dir,
            generation_id="exam_20260606T120000Z_dynamic_e2e",
        )

        _assert_generation_report_contract(self, report)
        self.assertEqual("success", report["status"], report)
        self.assertEqual("exam_20260606T120000Z_dynamic_e2e", report["generation_id"])
        self.assertEqual(48, report["question_count_available"], report)
        self.assertEqual(40, report["question_count_selected"], report)
        self.assertEqual([], report["errors"])

        pdf_path = Path(str(report["output_pdf_path"]))
        main_pdf_path = Path(str(report["main_pdf_path"]))
        answer_key_pdf_path = Path(str(report["answer_key_pdf_path"]))
        manifest_path = Path(str(report["manifest_path"]))
        self.assertEqual(main_pdf_path, pdf_path)
        self.assertTrue(pdf_path.is_file(), report)
        self.assertTrue(answer_key_pdf_path.is_file(), report)
        self.assertGreater(pdf_path.stat().st_size, 0)
        self.assertGreater(answer_key_pdf_path.stat().st_size, 0)
        page_count = _pdf_page_count(pdf_path)
        self.assertGreaterEqual(page_count, 2)
        self.assertLess(page_count, report["question_count_selected"] + 1)
        self.assertTrue(manifest_path.is_file(), report)

        manifest = _read_json(manifest_path)
        self.assertEqual("success", manifest["status"])
        self.assertEqual(report["generation_id"], manifest["generation_id"])
        self.assertEqual(str(pdf_path), manifest["output_pdf_path"])
        self.assertEqual(str(main_pdf_path), manifest["main_pdf_path"])
        self.assertEqual(str(answer_key_pdf_path), manifest["answer_key_pdf_path"])
        self.assertEqual(40, manifest["question_count_selected"])

        selected_questions = _manifest_selected_questions(manifest)
        self.assertEqual(40, len(selected_questions), manifest)
        self.assertEqual(UNI_MATEMATICA_QUOTAS, _course_counts(selected_questions))
        _assert_questions_within_selected_ranges(
            self,
            selected_questions,
            request,
        )
        _assert_manifest_keeps_dynamic_request_context(self, manifest, request)
        _assert_pdf_hides_internal_bank_details(
            self,
            pdf_path,
            selected_questions,
        )

        self.assertEqual(before_snapshot, _database_snapshot(self.db_path))

    def test_insufficient_uni_matematica_bank_fails_before_successful_pdf(
        self,
    ) -> None:
        self._initialize_bank(_insufficient_uni_matematica_rows(self.tmp_path))
        before_snapshot = _database_snapshot(self.db_path)

        report = _generate_dynamic_exam_pdf(
            self,
            request=_dynamic_uni_matematica_request(),
            db_path=self.db_path,
            output_dir=self.output_dir,
            generation_id="exam_20260606T120000Z_dynamic_insufficient",
        )

        _assert_generation_report_contract(self, report)
        self.assertEqual("failed", report["status"], report)
        self.assertLess(report["question_count_available"], 48, report)
        self.assertEqual(0, report["question_count_selected"], report)
        error_text = all_bank_text(report["errors"])
        self.assertIn("aritmetica", error_text)
        self.assertIn("insufficient", error_text)
        self.assertIn("quota", error_text)

        output_pdf_path = report.get("output_pdf_path")
        if output_pdf_path is not None:
            self.assertFalse(Path(str(output_pdf_path)).exists(), report)
        self.assertEqual([], list(self.output_dir.rglob("exam.pdf")))

        manifest_path = Path(str(report["manifest_path"]))
        self.assertTrue(manifest_path.is_file(), report)
        manifest = _read_json(manifest_path)
        self.assertEqual("failed", manifest["status"])
        self.assertEqual([], _manifest_selected_questions(manifest))
        self.assertIn("insufficient", all_bank_text(manifest["errors"]))

        self.assertEqual(before_snapshot, _database_snapshot(self.db_path))

    def _initialize_bank(self, rows: list[dict[str, Any]]) -> None:
        from admilab.bank import initialize_question_bank

        result = object_to_dict(initialize_question_bank(self.db_path))
        self.assertTrue(result["ok"], result)
        with closing(sqlite3.connect(self.db_path)) as connection:
            for row in rows:
                _insert_question(connection, row)
            connection.commit()


def _generate_dynamic_exam_pdf(
    test_case: unittest.TestCase,
    *,
    request: dict[str, Any],
    db_path: Path,
    output_dir: Path,
    generation_id: str,
) -> dict[str, Any]:
    import admilab.exams as exams

    generator = getattr(exams, "generate_dynamic_exam_pdf", None)
    if generator is None:
        test_case.fail(
            "Expected admilab.exams.generate_dynamic_exam_pdf("
            "request, db_path=..., output_dir=..., generation_id=...) for 004d T018"
        )

    result = _to_json_ready(
        generator(
            request=request,
            db_path=db_path,
            output_dir=output_dir,
            generation_id=generation_id,
        )
    )
    if not isinstance(result, dict):
        test_case.fail(f"Expected JSON-ready generation report, got: {result!r}")
    return result


def _dynamic_uni_matematica_request() -> dict[str, Any]:
    return {
        "university": "uni",
        "exam_type": "matematica",
        "exam_kind": "ordinario",
        "profile_mode": "fixed_quotas",
        "course_quotas": [
            {"course": course, "quota": quota}
            for course, quota in UNI_MATEMATICA_QUOTAS.items()
        ],
        "topic_quotas": {},
        "topic_selections": [
            _topic_range_selection(
                course,
                quota=UNI_MATEMATICA_QUOTAS[course],
                topics=topics,
            )
            for course, topics in UNI_MATEMATICA_TOPIC_RANGES.items()
        ],
        "total_quota": 40,
        "total_questions": 40,
        "include_answer_key": True,
        "alias": "Grupo T018",
        "watermark_text": "AdmiLab T018",
        "random_seed": 18018,
    }


def _topic_range_selection(
    course: str,
    *,
    quota: int,
    topics: list[str],
) -> dict[str, Any]:
    return {
        "course": course,
        "mode": "topic_range",
        "from_topic": topics[0],
        "to_topic": topics[-1],
        "quota": quota,
        "selected_topics": [
            {"id": topic, "topic": topic, "order": index * 10}
            for index, topic in enumerate(topics, start=1)
        ],
    }


def _sufficient_uni_matematica_rows(tmp_path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for course, selected_topics in UNI_MATEMATICA_TOPIC_RANGES.items():
        for topic in selected_topics:
            rows.extend(_rows(tmp_path, course, topic, 6))
        rows.extend(_rows(tmp_path, course, OUT_OF_RANGE_TOPICS[course], 3))
    return rows


def _insufficient_uni_matematica_rows(tmp_path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for course, selected_topics in UNI_MATEMATICA_TOPIC_RANGES.items():
        per_topic_count = 6
        if course == "aritmetica":
            per_topic_count = 4
        for topic in selected_topics:
            rows.extend(_rows(tmp_path, course, topic, per_topic_count))
    rows.append(
        _row(
            tmp_path,
            "aritmetica",
            UNI_MATEMATICA_TOPIC_RANGES["aritmetica"][0],
        )
    )
    return rows


def _rows(
    tmp_path: Path,
    course: str,
    topic: str,
    count: int,
    **overrides: Any,
) -> list[dict[str, Any]]:
    return [_row(tmp_path, course, topic, **overrides) for _index in range(count)]


def _row(
    tmp_path: Path,
    course: str,
    topic: str,
    **overrides: Any,
) -> dict[str, Any]:
    sequence = next(_ROW_SEQUENCE)
    external_id = f"dynamic-e2e-q{sequence:04d}"
    image_path = write_bank_image(
        tmp_path,
        f"data/approved/images/{external_id}.png",
        contents=TINY_PNG_BYTES,
    )
    correct_answer = ["A", "B", "C", "D", "E"][sequence % 5]
    data = sqlite_question_row(
        bank_question_id=f"test-import:{external_id}",
        candidate_id=f"candidate-{external_id}",
        external_id=external_id,
        source_name="UNI 2024-I",
        source_type="exam",
        source_path="data/raw/uni-2024-i.pdf",
        institution="UNI",
        university="uni",
        question_number=str(sequence),
        question_year=2024,
        exam_period="2024-I",
        course=course,
        topic=topic,
        subtopic=f"{topic}_subtema",
        difficulty="intermedio",
        correct_answer=correct_answer,
        has_correct_answer=1,
        bank_image_path=str(image_path),
        original_image_path=f"data/candidates/test-import/images/{external_id}.png",
        review_current_image_path=(
            f"data/reviewed/test-import/images/{external_id}.png"
        ),
        image_sha256=sha256_hex(TINY_PNG_BYTES),
        review_status="approved",
        bank_status="active",
        license_status="authorized",
    )
    data.update(overrides)
    return data


def _assert_generation_report_contract(
    test_case: unittest.TestCase,
    report: dict[str, Any],
) -> None:
    for key in [
        "status",
        "generation_id",
        "output_pdf_path",
        "manifest_path",
        "question_count_available",
        "question_count_selected",
        "errors",
        "warnings",
    ]:
        test_case.assertIn(key, report)
    test_case.assertIn(report["status"], {"success", "failed"})
    test_case.assertIsInstance(report["question_count_available"], int)
    test_case.assertIsInstance(report["question_count_selected"], int)
    test_case.assertIsInstance(report["errors"], list)
    test_case.assertIsInstance(report["warnings"], list)


def _manifest_selected_questions(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    selected_questions = manifest.get("selected_questions")
    if not isinstance(selected_questions, list):
        raise AssertionError(f"Expected selected_questions list: {manifest}")
    return [_mapping(question) for question in selected_questions]


def _assert_questions_within_selected_ranges(
    test_case: unittest.TestCase,
    selected_questions: list[dict[str, Any]],
    request: dict[str, Any],
) -> None:
    selected_topics_by_course = _selected_topics_by_course(request)
    for question in selected_questions:
        course = str(question.get("course"))
        topic = str(question.get("topic"))
        test_case.assertIn(course, selected_topics_by_course, question)
        test_case.assertIn(topic, selected_topics_by_course[course], question)
        test_case.assertNotEqual(OUT_OF_RANGE_TOPICS.get(course), topic, question)


def _assert_manifest_keeps_dynamic_request_context(
    test_case: unittest.TestCase,
    manifest: dict[str, Any],
    request: dict[str, Any],
) -> None:
    request_payload = _mapping(manifest.get("request") or {})
    test_case.assertEqual(
        request["exam_type"],
        manifest.get("exam_type") or request_payload.get("exam_type"),
    )
    test_case.assertEqual(
        UNI_MATEMATICA_QUOTAS,
        _course_quota_map(
            manifest.get("course_quotas") or request_payload.get("course_quotas")
        ),
    )
    test_case.assertEqual(
        _selected_topics_by_course(request),
        _selected_topics_by_course(
            {
                "topic_selections": (
                    manifest.get("topic_selections")
                    or request_payload.get("topic_selections")
                )
            }
        ),
    )

    availability_snapshot = manifest.get("availability_snapshot")
    if availability_snapshot is not None:
        availability = _mapping(availability_snapshot)
        test_case.assertEqual(40, availability.get("total_required"), availability)
        test_case.assertGreaterEqual(
            int(availability.get("total_available") or 0),
            40,
            availability,
        )


def _assert_pdf_hides_internal_bank_details(
    test_case: unittest.TestCase,
    pdf_path: Path,
    selected_questions: list[dict[str, Any]],
) -> None:
    pdf_text = _pdf_text(pdf_path)
    normalized_text = pdf_text.lower()
    test_case.assertNotIn("bank_question_id", normalized_text)
    test_case.assertNotIn("bank_image_path", normalized_text)
    for question in selected_questions[:5]:
        test_case.assertNotIn(str(question["bank_question_id"]), pdf_text)
        test_case.assertNotIn(str(question["bank_image_path"]), pdf_text)


def _course_counts(selected_questions: list[dict[str, Any]]) -> dict[str, int]:
    return dict(Counter(str(question["course"]) for question in selected_questions))


def _selected_topics_by_course(payload: dict[str, Any]) -> dict[str, set[str]]:
    selections = payload.get("topic_selections")
    if isinstance(selections, dict):
        selection_entries = [
            {"course": course, **selection}
            for course, selection in selections.items()
            if isinstance(selection, dict)
        ]
    elif isinstance(selections, list):
        selection_entries = selections
    else:
        selection_entries = []

    topics_by_course: dict[str, set[str]] = {}
    for selection in selection_entries:
        if not isinstance(selection, dict):
            continue
        course = selection.get("course")
        topics = selection.get("selected_topics")
        if not isinstance(course, str) or not isinstance(topics, list):
            continue
        topics_by_course[course] = {
            topic_id
            for topic in topics
            if (topic_id := _topic_id(topic)) is not None
        }
    return topics_by_course


def _topic_id(entry: Any) -> str | None:
    if isinstance(entry, str) and entry:
        return entry
    if not isinstance(entry, dict):
        return None
    for key in ["topic", "id", "topic_id", "slug"]:
        value = entry.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _course_quota_map(value: Any) -> dict[str, int]:
    if isinstance(value, dict):
        return {
            str(course): _quota_value(quota)
            for course, quota in value.items()
        }
    if isinstance(value, list):
        return {
            str(entry["course"]): _quota_value(entry)
            for entry in value
            if isinstance(entry, dict) and "course" in entry
        }
    raise AssertionError(f"Expected course_quotas mapping or list, got: {value!r}")


def _quota_value(value: Any) -> int:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    if isinstance(value, dict):
        quota = value.get("quota")
        if isinstance(quota, int) and not isinstance(quota, bool):
            return quota
    raise AssertionError(f"Expected positive quota, got: {value!r}")


def _database_snapshot(db_path: Path) -> dict[str, list[tuple[Any, ...]]]:
    with closing(sqlite3.connect(db_path)) as connection:
        return {
            "questions": _table_snapshot(
                connection,
                "questions",
                order_by="bank_question_id",
            ),
            "bank_imports": _table_snapshot(
                connection,
                "bank_imports",
                order_by="bank_import_id",
            ),
        }


def _table_snapshot(
    connection: sqlite3.Connection,
    table_name: str,
    *,
    order_by: str,
) -> list[tuple[Any, ...]]:
    columns = [
        str(row[1])
        for row in connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    ]
    column_sql = ", ".join(columns)
    return [
        tuple(row)
        for row in connection.execute(
            f"SELECT {column_sql} FROM {table_name} ORDER BY {order_by}"
        ).fetchall()
    ]


def _insert_question(connection: sqlite3.Connection, row: dict[str, Any]) -> None:
    columns = list(row)
    placeholders = ", ".join("?" for _column in columns)
    column_sql = ", ".join(columns)
    values = [row[column] for column in columns]
    connection.execute(
        f"INSERT INTO questions ({column_sql}) VALUES ({placeholders})",
        values,
    )


def _pdf_page_count(pdf_path: Path) -> int:
    import fitz

    with fitz.open(pdf_path) as document:
        return int(document.page_count)


def _pdf_text(pdf_path: Path) -> str:
    import fitz

    with fitz.open(pdf_path) as document:
        return "\n".join(page.get_text() for page in document)


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _mapping(value: Any) -> dict[str, Any]:
    item = _to_json_ready(value)
    if not isinstance(item, dict):
        raise AssertionError(f"Expected mapping, got: {value!r}")
    return item


def _to_json_ready(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return _to_json_ready(value.to_dict())
    if dataclasses.is_dataclass(value):
        return _to_json_ready(dataclasses.asdict(value))
    if isinstance(value, dict):
        return {str(key): _to_json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_json_ready(item) for item in value]
    if isinstance(value, tuple):
        return [_to_json_ready(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    return value


def _counter() -> Any:
    number = 1
    while True:
        yield number
        number += 1


_ROW_SEQUENCE = _counter()


if __name__ == "__main__":
    unittest.main()
