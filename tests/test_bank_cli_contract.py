from __future__ import annotations

import io
import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import (
    TEST_IMPORT_ID,
    data_dir,
    reviewed_candidate,
    reviewed_candidates_file,
    write_bank_image,
    write_reviewed_candidates,
)


class BankCliContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.taxonomy_path = _write_cli_taxonomy(self.tmp_path)
        self.db_path = self.tmp_path / "custom-bank" / "question_bank.sqlite"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_bank_importer_exposes_testable_cli_main(self) -> None:
        from admilab.bank import bank_importer

        self.assertTrue(hasattr(bank_importer, "main"))
        self.assertTrue(callable(bank_importer.main))

    def test_cli_syncs_valid_review_and_prints_summary(self) -> None:
        image_path = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/q001.png",
        )
        write_reviewed_candidates(
            self.tmp_path,
            [
                reviewed_candidate(
                    "q001",
                    current_image_path=str(image_path),
                    image_path=str(image_path),
                    original_image_path=str(image_path),
                    course="cli_course",
                    topic="cli_topic",
                    subtopic="cli_subtopic",
                    difficulty="cli_level",
                    license_status="authorized",
                )
            ],
        )

        result = _run_cli(
            [
                TEST_IMPORT_ID,
                "--data-dir",
                str(data_dir(self.tmp_path)),
                "--taxonomy-path",
                str(self.taxonomy_path),
                "--db-path",
                str(self.db_path),
            ]
        )

        self.assertEqual(0, result.exit_code, result.output)
        output = result.output.lower()
        self.assertIn(TEST_IMPORT_ID, output)
        self.assertIn("status", output)
        self.assertIn("success", output)
        self.assertIn("imported", output)
        self.assertIn("1", output)
        self.assertTrue(self.db_path.is_file())
        self.assertEqual(["q001"], _question_external_ids(self.db_path))

    def test_cli_missing_review_returns_nonzero_without_traceback(self) -> None:
        result = _run_cli(
            [
                "missing-import",
                "--data-dir",
                str(data_dir(self.tmp_path)),
                "--taxonomy-path",
                str(self.taxonomy_path),
                "--db-path",
                str(self.db_path),
            ]
        )

        self.assertNotEqual(0, result.exit_code, result.output)
        self.assertIn("failed", result.output.lower())
        self.assertIn("reviewed_candidates_missing", result.output)
        self.assertNotIn("traceback", result.output.lower())

    def test_cli_invalid_review_json_returns_nonzero_without_traceback(self) -> None:
        reviewed_path = reviewed_candidates_file(self.tmp_path)
        reviewed_path.parent.mkdir(parents=True, exist_ok=True)
        reviewed_path.write_text("{ invalid json", encoding="utf-8")

        result = _run_cli(
            [
                TEST_IMPORT_ID,
                "--data-dir",
                str(data_dir(self.tmp_path)),
                "--taxonomy-path",
                str(self.taxonomy_path),
                "--db-path",
                str(self.db_path),
            ]
        )

        self.assertNotEqual(0, result.exit_code, result.output)
        self.assertIn("failed", result.output.lower())
        self.assertIn("reviewed_candidates_invalid_json", result.output)
        self.assertIn("not valid JSON", result.output)
        self.assertNotIn("traceback", result.output.lower())


class CliRunResult:
    def __init__(self, exit_code: int, stdout: str, stderr: str) -> None:
        self.exit_code = exit_code
        self.stdout = stdout
        self.stderr = stderr
        self.output = f"{stdout}\n{stderr}"


def _run_cli(argv: list[str]) -> CliRunResult:
    from admilab.bank import bank_importer

    main = getattr(bank_importer, "main", None)
    if main is None:
        raise AssertionError("Expected admilab.bank.bank_importer.main(argv)")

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


def _question_external_ids(db_path: Path) -> list[str]:
    with closing(sqlite3.connect(db_path)) as connection:
        rows = connection.execute(
            "SELECT external_id FROM questions ORDER BY external_id"
        ).fetchall()
        return [str(row[0]) for row in rows]


def _write_cli_taxonomy(tmp_path: Path) -> Path:
    taxonomy_path = tmp_path / "custom-taxonomy" / "uni.yaml"
    taxonomy_path.parent.mkdir(parents=True, exist_ok=True)
    taxonomy_path.write_text(
        "\n".join(
            [
                "schema_version: 1",
                "university:",
                "  id: uni",
                "  name: Universidad Nacional de Ingenieria",
                "difficulty_levels:",
                "  - id: cli_level",
                "    name: CLI Level",
                "courses:",
                "  cli_course:",
                "    name: CLI Course",
                "    topics:",
                "      cli_topic:",
                "        name: CLI Topic",
                "        subtopics:",
                "          cli_subtopic:",
                "            name: CLI Subtopic",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return taxonomy_path


if __name__ == "__main__":
    unittest.main()
