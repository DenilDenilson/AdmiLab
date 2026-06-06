from __future__ import annotations

import dataclasses
import json
import sqlite3
import tempfile
import unittest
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


FORBIDDEN_EXACT_SELECTOR_FIELDS = (
    "bank_question_id",
    "bank_question_ids",
    "question_ids",
    "selected_questions",
)


class DynamicExamAntiExtractionContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = bank_db_path(self.tmp_path)
        self.output_dir = self.tmp_path / "data" / "generated"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_wizard_has_no_exact_question_selector_contract(self) -> None:
        from admilab.workbench import actions

        self.assertTrue(hasattr(actions, "DYNAMIC_EXAM_WIZARD_FIELDS"))
        self.assertTrue(hasattr(actions, "DYNAMIC_TOPIC_SELECTION_FIELDS"))
        self.assertTrue(
            set(FORBIDDEN_EXACT_SELECTOR_FIELDS).isdisjoint(
                set(actions.DYNAMIC_EXAM_WIZARD_FIELDS)
            )
        )
        self.assertTrue(
            set(FORBIDDEN_EXACT_SELECTOR_FIELDS).isdisjoint(
                set(actions.DYNAMIC_TOPIC_SELECTION_FIELDS)
            )
        )

        result = _to_json_ready(
            actions.build_dynamic_exam_request_from_wizard(
                _wizard_state(
                    bank_question_id="secret-bank-id-top-level",
                    bank_question_ids=["secret-bank-id-list"],
                    question_ids=["secret-question-id"],
                    selected_questions=["secret-selected-question"],
                    topic_selections={
                        "algebra": {
                            "mode": "topic_range",
                            "from_topic": "factorizacion",
                            "to_topic": "ecuaciones",
                            "bank_question_id": "secret-bank-id-nested",
                            "selected_questions": ["secret-selected-nested"],
                        },
                        "geometria": {"mode": "all_topics"},
                    },
                ),
                _minimal_uni_profiles(),
                _minimal_uni_taxonomy(),
            )
        )

        self.assertTrue(result["ok"], result)
        serialized = _json_text(result)
        for field_name in FORBIDDEN_EXACT_SELECTOR_FIELDS:
            self.assertNotIn(field_name, serialized)
        self.assertNotIn("secret-bank-id", serialized)
        self.assertNotIn("secret-question-id", serialized)
        self.assertNotIn("secret-selected", serialized)

    def test_dynamic_request_rejects_exact_question_selector_fields(self) -> None:
        from admilab.exams.dynamic_request import validate_dynamic_exam_request

        forbidden_payloads = {
            "bank_question_id": "secret-bank-id-001",
            "bank_question_ids": ["secret-bank-id-001"],
            "question_ids": ["secret-question-id-001"],
            "selected_questions": ["secret-bank-id-001"],
        }

        for field_name, value in forbidden_payloads.items():
            with self.subTest(field_name=field_name):
                result = _to_json_ready(
                    validate_dynamic_exam_request(
                        _wizard_state(**{field_name: value}),
                        _minimal_uni_profiles(),
                        _minimal_uni_taxonomy(),
                    )
                )

                self.assertFalse(result["ok"], result)
                self.assertIsNone(result["request"])
                error_text = all_bank_text(result["errors"])
                self.assertIn(field_name, error_text)
                self.assertIn("not allowed", error_text)

    def test_availability_exposes_aggregate_counts_not_bank_rows(self) -> None:
        self._initialize_bank(_bank_rows(self.tmp_path))

        report = _calculate_availability(
            self,
            _dynamic_request(),
            db_path=self.db_path,
        )

        self.assertTrue(report["can_generate"], report)
        self.assertEqual(2, report["total_required"])
        self.assertEqual(2, report["total_available"])
        self.assertEqual(
            {"algebra": 1, "geometria": 1},
            {
                course["course"]: course["available"]
                for course in report["courses"]
            },
        )

        serialized = _json_text(report)
        for forbidden in [
            *FORBIDDEN_EXACT_SELECTOR_FIELDS,
            "candidate_id",
            "external_id",
            "bank_image_path",
            "source_path",
            "original_image_path",
            "review_current_image_path",
            "secret-bank-id",
            "secret-external",
            "data/approved/images",
            str(self.tmp_path).lower(),
        ]:
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, serialized)

    def test_dynamic_pdf_hides_internal_details_while_manifest_records_generation(
        self,
    ) -> None:
        rows = _bank_rows(self.tmp_path)
        self._initialize_bank(rows)
        generation_id = "exam_20260606T120000Z_T019A"

        report = _generate_dynamic_exam_pdf(
            self,
            request=_dynamic_request(),
            db_path=self.db_path,
            output_dir=self.output_dir,
            generation_id=generation_id,
        )

        self.assertEqual("success", report["status"], report)
        self.assertEqual(generation_id, report["generation_id"])
        self.assertEqual(2, report["question_count_selected"], report)

        pdf_path = Path(str(report["output_pdf_path"]))
        manifest_path = Path(str(report["manifest_path"]))
        self.assertTrue(pdf_path.is_file(), report)
        self.assertTrue(manifest_path.is_file(), report)

        pdf_text = _pdf_text(pdf_path)
        normalized_pdf_text = pdf_text.lower()
        self.assertIn(generation_id, pdf_text)
        self.assertIn("algebra", normalized_pdf_text)
        self.assertIn("geometria", normalized_pdf_text)

        for forbidden in [
            *FORBIDDEN_EXACT_SELECTOR_FIELDS,
            "candidate_id",
            "external_id",
            "bank_image_path",
            "source_path",
            "original_image_path",
            "review_current_image_path",
            "image_sha256",
            "secret-bank-id-algebra",
            "secret-bank-id-geometria",
            "secret-external-algebra",
            "secret-external-geometria",
            "data/raw/secret-source.pdf",
            "data/approved/images",
            str(self.tmp_path).lower(),
        ]:
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, normalized_pdf_text)

        manifest = _read_json(manifest_path)
        self.assertEqual("success", manifest["status"])
        self.assertEqual(generation_id, manifest["generation_id"])
        self.assertEqual(str(pdf_path), manifest["output_pdf_path"])
        self.assertEqual(str(manifest_path), manifest["manifest_path"])
        self.assertEqual(2, manifest["question_count_selected"])
        self.assertEqual(2, manifest["question_count_requested"])
        self.assertEqual("matematica", manifest["exam_type"])
        self.assertEqual("fixed_quotas", manifest["profile_mode"])
        self.assertIn("availability_snapshot", manifest)

        selected_questions = manifest.get("selected_questions")
        self.assertIsInstance(selected_questions, list, manifest)
        self.assertEqual(2, len(selected_questions), manifest)
        self.assertEqual(
            {"secret-bank-id-algebra", "secret-bank-id-geometria"},
            {
                str(question["bank_question_id"])
                for question in selected_questions
            },
        )
        self.assertEqual(
            {str(row["bank_image_path"]) for row in rows},
            {
                str(question["bank_image_path"])
                for question in selected_questions
            },
        )

    def _initialize_bank(self, rows: list[dict[str, Any]]) -> None:
        from admilab.bank import initialize_question_bank

        result = object_to_dict(initialize_question_bank(self.db_path))
        self.assertTrue(result["ok"], result)
        with closing(sqlite3.connect(self.db_path)) as connection:
            for row in rows:
                _insert_question(connection, row)
            connection.commit()


def _calculate_availability(
    test_case: unittest.TestCase,
    request: dict[str, Any],
    *,
    db_path: Path,
) -> dict[str, Any]:
    import admilab.exams as exams

    calculator = getattr(exams, "calculate_dynamic_exam_availability", None)
    if calculator is None:
        test_case.fail("Expected admilab.exams.calculate_dynamic_exam_availability")
    result = _to_json_ready(calculator(request, db_path=db_path))
    if not isinstance(result, dict):
        test_case.fail(f"Expected availability report mapping, got: {result!r}")
    return result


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
        test_case.fail("Expected admilab.exams.generate_dynamic_exam_pdf")
    result = _to_json_ready(
        generator(
            request=request,
            db_path=db_path,
            output_dir=output_dir,
            generation_id=generation_id,
        )
    )
    if not isinstance(result, dict):
        test_case.fail(f"Expected generation report mapping, got: {result!r}")
    return result


def _wizard_state(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "university": "uni",
        "exam_type": "matematica",
        "topic_selections": {
            "algebra": {
                "mode": "topic_range",
                "from_topic": "factorizacion",
                "to_topic": "ecuaciones",
            },
            "geometria": {"mode": "all_topics"},
        },
        "include_answer_key": True,
        "alias": "Grupo T019",
        "watermark_text": "AdmiLab T019",
        "random_seed": 19019,
    }
    payload.update(overrides)
    return payload


def _dynamic_request() -> dict[str, Any]:
    return {
        "university": "uni",
        "exam_type": "matematica",
        "exam_kind": "ordinario",
        "profile_mode": "fixed_quotas",
        "course_quotas": [
            {"course": "algebra", "quota": 1},
            {"course": "geometria", "quota": 1},
        ],
        "topic_quotas": {},
        "topic_selections": [
            _selection("algebra", "factorizacion"),
            _selection("geometria", "triangulos"),
        ],
        "total_quota": 2,
        "total_questions": 2,
        "include_answer_key": True,
        "alias": "Grupo T019",
        "watermark_text": "AdmiLab T019",
        "random_seed": 19019,
    }


def _selection(course: str, topic: str) -> dict[str, Any]:
    return {
        "course": course,
        "mode": "topic_range",
        "from_topic": topic,
        "to_topic": topic,
        "quota": 1,
        "selected_topics": [
            {
                "id": topic,
                "topic": topic,
                "order": 10,
            }
        ],
    }


def _bank_rows(tmp_path: Path) -> list[dict[str, Any]]:
    return [
        _bank_row(
            tmp_path,
            bank_question_id="secret-bank-id-algebra",
            candidate_id="secret-candidate-algebra",
            external_id="secret-external-algebra",
            course="algebra",
            topic="factorizacion",
            question_number="17",
            correct_answer="A",
        ),
        _bank_row(
            tmp_path,
            bank_question_id="secret-bank-id-geometria",
            candidate_id="secret-candidate-geometria",
            external_id="secret-external-geometria",
            course="geometria",
            topic="triangulos",
            question_number="42",
            correct_answer="B",
        ),
    ]


def _bank_row(
    tmp_path: Path,
    *,
    bank_question_id: str,
    candidate_id: str,
    external_id: str,
    course: str,
    topic: str,
    question_number: str,
    correct_answer: str,
) -> dict[str, Any]:
    image_path = write_bank_image(
        tmp_path,
        f"data/approved/images/{external_id}.png",
        contents=TINY_PNG_BYTES,
    )
    return sqlite_question_row(
        bank_question_id=bank_question_id,
        import_id="secret-import",
        candidate_id=candidate_id,
        external_id=external_id,
        source_name="UNI 2024-I",
        source_type="exam",
        source_path="data/raw/secret-source.pdf",
        institution="UNI",
        university="uni",
        question_number=question_number,
        question_year=2024,
        exam_period="2024-I",
        course=course,
        topic=topic,
        subtopic=f"{topic}_subtema",
        difficulty="intermedio",
        correct_answer=correct_answer,
        has_correct_answer=1,
        bank_image_path=str(image_path),
        original_image_path=f"data/candidates/secret-import/images/{external_id}.png",
        review_current_image_path=(
            f"data/reviewed/secret-import/images/{external_id}.png"
        ),
        image_sha256=sha256_hex(TINY_PNG_BYTES),
        review_status="approved",
        bank_status="active",
        license_status="authorized",
    )


def _insert_question(connection: sqlite3.Connection, row: dict[str, Any]) -> None:
    columns = list(row)
    placeholders = ", ".join("?" for _column in columns)
    column_sql = ", ".join(columns)
    values = [row[column] for column in columns]
    connection.execute(
        f"INSERT INTO questions ({column_sql}) VALUES ({placeholders})",
        values,
    )


def _minimal_uni_profiles() -> dict[str, Any]:
    return {
        "version": 1,
        "universities": {
            "uni": {
                "label": "UNI",
                "exams": {
                    "matematica": {
                        "label": "Matematica",
                        "exam_kind": "ordinario",
                        "mode": "fixed_quotas",
                        "courses": [
                            {"course": "algebra", "quota": 1},
                            {"course": "geometria", "quota": 1},
                        ],
                    },
                },
            }
        },
    }


def _minimal_uni_taxonomy() -> dict[str, Any]:
    return {
        "university": {
            "id": "uni",
            "name": "Universidad Nacional de Ingenieria",
        },
        "courses": {
            "algebra": _course("Algebra", "factorizacion", "ecuaciones"),
            "geometria": _course("Geometria", "triangulos"),
        },
    }


def _course(name: str, *topics: str) -> dict[str, Any]:
    return {
        "name": name,
        "topics": {
            topic: {"name": topic.replace("_", " "), "order": order * 10}
            for order, topic in enumerate(topics, start=1)
        },
    }


def _json_text(value: Any) -> str:
    return json.dumps(_to_json_ready(value), ensure_ascii=True, sort_keys=True).lower()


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


def _pdf_text(pdf_path: Path) -> str:
    import fitz

    with fitz.open(pdf_path) as document:
        return "\n".join(page.get_text() for page in document)


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


if __name__ == "__main__":
    unittest.main()
