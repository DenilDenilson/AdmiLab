from __future__ import annotations

import io
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import (
    TINY_PNG_BYTES,
    bank_db_path,
    object_to_dict,
    sha256_hex,
    sqlite_question_row,
    write_bank_image,
)


class ExamCliContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = bank_db_path(self.tmp_path)
        self.output_dir = self.tmp_path / "data" / "generated"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_exam_generator_exposes_testable_cli_main(self) -> None:
        from admilab.exams import generator

        self.assertTrue(hasattr(generator, "main"))
        self.assertTrue(callable(generator.main))

    def test_cli_generates_pdf_prints_summary_and_respects_core_arguments(self) -> None:
        image_path = write_bank_image(
            self.tmp_path,
            "data/approved/images/q001.png",
            contents=TINY_PNG_BYTES,
        )
        self._initialize_bank(
            [
                _question_row(
                    "q001",
                    bank_image_path=image_path,
                    correct_answer="A",
                    has_correct_answer=1,
                )
            ]
        )
        streamlit_was_loaded = "streamlit" in sys.modules

        result = _run_cli(
            self,
            [
                "--db-path",
                str(self.db_path),
                "--output-dir",
                str(self.output_dir),
                "--university",
                "UNI",
                "--count",
                "1",
                "--include-answer-key",
                "--alias",
                "Grupo CLI",
                "--seed",
                "321",
            ],
        )

        self.assertEqual(0, result.exit_code, result.output)
        output = result.output.lower()
        self.assertIn("success", output)
        self.assertIn("admilab_uni", output)
        self.assertIn(".pdf", output)
        self.assertNotIn("traceback", output)
        self.assertNotIn("streamlit", output)
        if not streamlit_was_loaded:
            self.assertNotIn("streamlit", sys.modules)

        pdf_paths = list(self.output_dir.rglob("*.pdf"))
        manifest_paths = list(self.output_dir.rglob("manifest.json"))
        self.assertEqual(2, len(pdf_paths), result.output)
        self.assertEqual(1, len(manifest_paths), result.output)

        manifest = _read_json(manifest_paths[0])
        main_pdf_path = Path(str(manifest["main_pdf_path"]))
        answer_key_pdf_path = Path(str(manifest["answer_key_pdf_path"]))
        self.assertTrue(main_pdf_path.is_file())
        self.assertTrue(answer_key_pdf_path.is_file())
        self.assertIn(main_pdf_path, pdf_paths)
        self.assertIn(answer_key_pdf_path, pdf_paths)
        self.assertIn("Clave", answer_key_pdf_path.name)

        self.assertEqual("success", manifest["status"])
        self.assertEqual("UNI", manifest["request"]["university"])
        self.assertEqual(1, manifest["request"]["question_count"])
        self.assertTrue(manifest["request"]["include_answer_key"])
        self.assertEqual("Grupo CLI", manifest["request"]["alias"])
        self.assertEqual(321, manifest["request"]["random_seed"])
        self.assertEqual(str(main_pdf_path), manifest["output_pdf_path"])

    def test_cli_returns_nonzero_without_traceback_when_questions_are_insufficient(self) -> None:
        image_path = write_bank_image(
            self.tmp_path,
            "data/approved/images/q001.png",
            contents=TINY_PNG_BYTES,
        )
        self._initialize_bank(
            [
                _question_row(
                    "q001",
                    bank_image_path=image_path,
                    correct_answer="A",
                    has_correct_answer=1,
                )
            ]
        )

        result = _run_cli(
            self,
            [
                "--db-path",
                str(self.db_path),
                "--output-dir",
                str(self.output_dir),
                "--university",
                "UNI",
                "--count",
                "2",
                "--seed",
                "321",
            ],
        )

        self.assertNotEqual(0, result.exit_code, result.output)
        output = result.output.lower()
        self.assertIn("failed", output)
        self.assertIn("insufficient", output)
        self.assertNotIn("traceback", output)
        self.assertEqual([], list(self.output_dir.rglob("exam.pdf")))

    def test_generator_module_help_runs_with_warnings_as_errors(self) -> None:
        from admilab.exams import generator

        if not hasattr(generator, "main"):
            self.skipTest("Expected admilab.exams.generator.main")

        repo_root = Path(__file__).resolve().parents[1]
        env = os.environ.copy()
        env["PYTHONPATH"] = str(repo_root / "src")
        result = subprocess.run(
            [
                sys.executable,
                "-W",
                "error",
                "-m",
                "admilab.exams.generator",
                "--help",
            ],
            cwd=repo_root,
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

        output = f"{result.stdout}\n{result.stderr}"
        self.assertEqual(0, result.returncode, output)
        self.assertIn("usage", result.stdout.lower())
        self.assertIn("--db-path", result.stdout)
        self.assertIn("--output-dir", result.stdout)
        self.assertIn("--include-answer-key", result.stdout)
        self.assertNotIn("warning", output.lower())
        self.assertNotIn("traceback", output.lower())

    def _initialize_bank(self, rows: list[dict[str, Any]]) -> None:
        from admilab.bank import initialize_question_bank

        result = object_to_dict(initialize_question_bank(self.db_path))
        self.assertTrue(result["ok"], result)
        with closing(sqlite3.connect(self.db_path)) as connection:
            for row in rows:
                _insert_question(connection, row)


class CliRunResult:
    def __init__(self, exit_code: int, stdout: str, stderr: str) -> None:
        self.exit_code = exit_code
        self.stdout = stdout
        self.stderr = stderr
        self.output = f"{stdout}\n{stderr}"


def _run_cli(test_case: unittest.TestCase, argv: list[str]) -> CliRunResult:
    from admilab.exams import generator

    main = getattr(generator, "main", None)
    if main is None:
        test_case.skipTest("Expected admilab.exams.generator.main")

    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        try:
            result = main(argv)
        except SystemExit as exc:
            result = exc.code

    return CliRunResult(
        exit_code=_normalize_exit_code(result),
        stdout=stdout.getvalue(),
        stderr=stderr.getvalue(),
    )


def _normalize_exit_code(value: Any) -> int:
    if value is None:
        return 0
    if isinstance(value, int):
        return value
    return 1


def _question_row(
    external_id: str,
    *,
    bank_image_path: Path,
    correct_answer: str | None = "A",
    has_correct_answer: int = 1,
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
        has_correct_answer=has_correct_answer,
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


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


if __name__ == "__main__":
    unittest.main()
