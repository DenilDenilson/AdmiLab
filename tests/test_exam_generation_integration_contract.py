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


class ExamGenerationIntegrationContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = bank_db_path(self.tmp_path)
        self.output_dir = self.tmp_path / "data" / "generated"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_generation_uses_only_active_approved_non_restricted_questions(self) -> None:
        image_a = write_bank_image(
            self.tmp_path,
            "data/approved/images/q001.png",
            contents=TINY_PNG_BYTES,
        )
        image_b = write_bank_image(
            self.tmp_path,
            "data/approved/images/q002.png",
            contents=TINY_PNG_BYTES,
        )
        self._initialize_bank(
            [
                _question_row("q001", bank_image_path=image_a, correct_answer="A"),
                _question_row("q002", bank_image_path=image_b, correct_answer=None),
                _question_row(
                    "q003",
                    bank_image_path=image_a,
                    bank_status="inactive",
                    correct_answer="C",
                ),
                _question_row(
                    "q004",
                    bank_image_path=image_b,
                    license_status="restricted",
                    correct_answer="D",
                ),
            ]
        )
        before_snapshot = _database_snapshot(self.db_path)

        report = _generate_exam_pdf(
            self,
            request=_request(self.output_dir, question_count=2),
            db_path=self.db_path,
        )

        self.assertEqual("success", report["status"], report)
        self.assertEqual(2, report["question_count_available"])
        self.assertEqual(2, report["question_count_selected"])
        self.assertEqual([], report["errors"])

        pdf_path = Path(str(report["output_pdf_path"]))
        manifest_path = Path(str(report["manifest_path"]))
        self.assertTrue(pdf_path.is_file(), report)
        self.assertGreaterEqual(_pdf_page_count(pdf_path), 2)
        self.assertTrue(manifest_path.is_file(), report)

        manifest = _read_json(manifest_path)
        answer_key_pdf_path = Path(str(manifest["answer_key_pdf_path"]))
        self.assertEqual(str(pdf_path), manifest["main_pdf_path"])
        self.assertTrue(answer_key_pdf_path.is_file(), manifest)
        self.assertNotEqual(pdf_path, answer_key_pdf_path)

        selected_ids = {
            question["bank_question_id"]
            for question in manifest["selected_questions"]
        }
        self.assertEqual("success", manifest["status"])
        self.assertEqual(report["generation_id"], manifest["generation_id"])
        self.assertEqual(str(pdf_path), manifest["output_pdf_path"])
        self.assertEqual(2, manifest["question_count_available"])
        self.assertEqual(2, manifest["question_count_selected"])
        self.assertEqual("UNI", manifest["filters"]["university"])
        self.assertEqual("matematica", manifest["filters"]["course"])
        self.assertEqual("algebra", manifest["filters"]["topic"])
        self.assertEqual(
            {"test-import:candidate-q001", "test-import:candidate-q002"},
            selected_ids,
        )
        self.assertNotIn("test-import:candidate-q003", selected_ids)
        self.assertNotIn("test-import:candidate-q004", selected_ids)

        self.assertEqual(before_snapshot, _database_snapshot(self.db_path))

    def test_generation_reports_insufficient_availability_without_partial_pdf(self) -> None:
        image_path = write_bank_image(
            self.tmp_path,
            "data/approved/images/q001.png",
            contents=TINY_PNG_BYTES,
        )
        self._initialize_bank(
            [_question_row("q001", bank_image_path=image_path, correct_answer="A")]
        )
        before_snapshot = _database_snapshot(self.db_path)

        report = _generate_exam_pdf(
            self,
            request=_request(self.output_dir, question_count=2),
            db_path=self.db_path,
        )

        self.assertEqual("failed", report["status"], report)
        self.assertEqual(1, report["question_count_available"])
        self.assertEqual(0, report["question_count_selected"])
        error_text = all_bank_text(report["errors"])
        self.assertIn("insufficient", error_text)
        self.assertIn("question_count", error_text)
        self.assertEqual([], list(self.output_dir.rglob("exam.pdf")))

        manifest_path = Path(str(report["manifest_path"]))
        self.assertTrue(manifest_path.is_file(), report)
        manifest = _read_json(manifest_path)
        self.assertEqual("failed", manifest["status"])
        self.assertIn("insufficient", all_bank_text(manifest["errors"]))

        self.assertEqual(before_snapshot, _database_snapshot(self.db_path))

    def _initialize_bank(self, rows: list[dict[str, Any]]) -> None:
        from admilab.bank import initialize_question_bank

        result = object_to_dict(initialize_question_bank(self.db_path))
        self.assertTrue(result["ok"], result)
        with closing(sqlite3.connect(self.db_path)) as connection:
            for row in rows:
                _insert_question(connection, row)


def _generate_exam_pdf(
    test_case: unittest.TestCase,
    *,
    request: Any,
    db_path: Path,
) -> dict[str, Any]:
    import admilab.exams as exams

    generator = getattr(exams, "generate_exam_pdf", None)
    if generator is None:
        test_case.skipTest("Expected admilab.exams.generate_exam_pdf")
    return object_to_dict(generator(request=request, db_path=db_path))


def _request(output_dir: Path, *, question_count: int) -> Any:
    from admilab.exams import ExamGenerationRequest

    return ExamGenerationRequest(
        university="UNI",
        question_count=question_count,
        course="matematica",
        topic="algebra",
        subtopic="ecuaciones",
        difficulty="intermedio",
        include_answer_key=True,
        alias="Grupo T014",
        watermark_text="AdmiLab T014",
        random_seed=123,
        output_dir=str(output_dir),
    )


def _question_row(
    external_id: str,
    *,
    bank_image_path: Path,
    bank_status: str = "active",
    license_status: str = "authorized",
    correct_answer: str | None = "A",
) -> dict[str, Any]:
    candidate_id = f"candidate-{external_id}"
    return sqlite_question_row(
        bank_question_id=f"test-import:{candidate_id}",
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
        correct_answer=correct_answer,
        has_correct_answer=1 if correct_answer else 0,
        bank_image_path=str(bank_image_path),
        image_sha256=sha256_hex(TINY_PNG_BYTES),
        license_status=license_status,
        bank_status=bank_status,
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


def _pdf_page_count(pdf_path: Path) -> int:
    import fitz

    with fitz.open(pdf_path) as document:
        return document.page_count


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


if __name__ == "__main__":
    unittest.main()
