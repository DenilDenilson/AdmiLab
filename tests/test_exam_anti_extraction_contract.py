from __future__ import annotations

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


class ExamAntiExtractionContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = bank_db_path(self.tmp_path)
        self.output_dir = self.tmp_path / "data" / "generated"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_request_rejects_exact_question_selectors_and_above_local_limit(self) -> None:
        forbidden_selectors = {
            "bank_question_id": "test-import:candidate-q001",
            "bank_question_ids": ["test-import:candidate-q001"],
            "question_ids": ["q001"],
            "selected_questions": ["test-import:candidate-q001"],
        }

        for selector_name, selector_value in forbidden_selectors.items():
            with self.subTest(selector_name=selector_name):
                result = _validate_request(
                    self,
                    _request_payload(**{selector_name: selector_value}),
                )

                self.assertFalse(result["ok"], result)
                error_text = all_bank_text(result["errors"])
                self.assertIn(selector_name, error_text)
                self.assertIn("forbidden", error_text)

        max_questions = _default_max_questions_per_exam(self)
        result = _validate_request(
            self,
            _request_payload(question_count=max_questions + 1),
        )

        self.assertFalse(result["ok"], result)
        error_text = all_bank_text(result["errors"])
        self.assertIn("question_count", error_text)
        self.assertIn("max", error_text)

    def test_pdf_hides_internal_question_ids_and_paths_but_manifest_keeps_them(self) -> None:
        image_path = write_bank_image(
            self.tmp_path,
            "data/approved/images/q001.png",
            contents=TINY_PNG_BYTES,
        )
        bank_question_id = "test-import:candidate-q001"
        self._initialize_bank(
            [
                _question_row(
                    "q001",
                    bank_question_id=bank_question_id,
                    bank_image_path=image_path,
                )
            ]
        )

        report = _generate_exam_pdf(
            self,
            request=_request_payload(
                question_count=1,
                output_dir=str(self.output_dir),
            ),
            db_path=self.db_path,
        )

        self.assertEqual("success", report["status"], report)
        pdf_path = Path(str(report["output_pdf_path"]))
        manifest_path = Path(str(report["manifest_path"]))
        self.assertTrue(pdf_path.is_file(), report)
        self.assertTrue(manifest_path.is_file(), report)

        pdf_text = _pdf_text(pdf_path)
        self.assertIn(str(report["generation_id"]), pdf_text)
        self.assertNotIn(bank_question_id, pdf_text)
        self.assertNotIn("bank_question_id", pdf_text)
        self.assertNotIn(str(image_path), pdf_text)
        self.assertNotIn("data/approved/images", pdf_text)

        manifest = _read_json(manifest_path)
        self.assertEqual(str(report["generation_id"]), manifest["generation_id"])
        self.assertEqual("success", manifest["status"])
        self.assertEqual(1, len(manifest["selected_questions"]))
        self.assertEqual(
            bank_question_id,
            manifest["selected_questions"][0]["bank_question_id"],
        )
        self.assertEqual(
            str(image_path),
            manifest["selected_questions"][0]["bank_image_path"],
        )

    def _initialize_bank(self, rows: list[dict[str, Any]]) -> None:
        from admilab.bank import initialize_question_bank

        result = object_to_dict(initialize_question_bank(self.db_path))
        self.assertTrue(result["ok"], result)
        with closing(sqlite3.connect(self.db_path)) as connection:
            for row in rows:
                _insert_question(connection, row)


def _validate_request(
    test_case: unittest.TestCase,
    payload: dict[str, Any],
) -> dict[str, Any]:
    import admilab.exams as exams

    validator = getattr(exams, "validate_exam_generation_request", None)
    if validator is None:
        test_case.skipTest(
            "Expected admilab.exams.validate_exam_generation_request"
        )
    return object_to_dict(validator(payload))


def _default_max_questions_per_exam(test_case: unittest.TestCase) -> int:
    import admilab.exams as exams

    value = getattr(exams, "DEFAULT_MAX_QUESTIONS_PER_EXAM", None)
    if not isinstance(value, int):
        test_case.skipTest(
            "Expected admilab.exams.DEFAULT_MAX_QUESTIONS_PER_EXAM as int"
        )
    return value


def _generate_exam_pdf(
    test_case: unittest.TestCase,
    *,
    request: dict[str, Any],
    db_path: Path,
) -> dict[str, Any]:
    import admilab.exams as exams

    generator = getattr(exams, "generate_exam_pdf", None)
    if generator is None:
        test_case.skipTest("Expected admilab.exams.generate_exam_pdf")
    return object_to_dict(generator(request=request, db_path=db_path))


def _request_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "university": "UNI",
        "question_count": 1,
        "course": "matematica",
        "topic": "algebra",
        "subtopic": "ecuaciones",
        "difficulty": "intermedio",
        "source_name": "UNI 2024-I",
        "question_year": 2024,
        "exam_period": "2024-I",
        "include_answer_key": True,
        "alias": "Grupo Anti Extraction",
        "watermark_text": "AdmiLab",
        "random_seed": 123,
    }
    payload.update(overrides)
    return payload


def _question_row(
    external_id: str,
    *,
    bank_question_id: str,
    bank_image_path: Path,
) -> dict[str, Any]:
    candidate_id = f"candidate-{external_id}"
    return sqlite_question_row(
        bank_question_id=bank_question_id,
        candidate_id=candidate_id,
        external_id=external_id,
        source_name="UNI 2024-I",
        source_type="exam",
        university="UNI",
        question_number=external_id.removeprefix("q"),
        question_year=2024,
        exam_period="2024-I",
        course="matematica",
        topic="algebra",
        subtopic="ecuaciones",
        difficulty="intermedio",
        correct_answer="A",
        has_correct_answer=1,
        bank_image_path=str(bank_image_path),
        image_sha256=sha256_hex(TINY_PNG_BYTES),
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
    connection.commit()


def _pdf_text(pdf_path: Path) -> str:
    import fitz

    with fitz.open(pdf_path) as document:
        return "\n".join(page.get_text() for page in document)


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


if __name__ == "__main__":
    unittest.main()
