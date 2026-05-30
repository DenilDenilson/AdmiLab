from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import (
    bank_db_path,
    object_to_dict,
    sqlite_question_row,
)


class QuestionBankRepositorySchemaContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = bank_db_path(self.tmp_path)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_bank_exports_repository_schema_api(self) -> None:
        import admilab.bank as bank

        for name in [
            "DEFAULT_BANK_DB_PATH",
            "QUESTION_BANK_SCHEMA_VERSION",
            "QuestionBankSchemaResult",
            "initialize_question_bank",
        ]:
            self.assertTrue(hasattr(bank, name), name)

        self.assertTrue(str(bank.DEFAULT_BANK_DB_PATH).endswith("question_bank.sqlite"))
        self.assertIsInstance(bank.QUESTION_BANK_SCHEMA_VERSION, int)
        self.assertGreaterEqual(bank.QUESTION_BANK_SCHEMA_VERSION, 1)

    def test_initialize_question_bank_creates_parent_dir_sqlite_and_tables(self) -> None:
        from admilab.bank import QUESTION_BANK_SCHEMA_VERSION, initialize_question_bank

        result = object_to_dict(initialize_question_bank(self.db_path))

        self.assertTrue(result["ok"])
        self.assertEqual(str(self.db_path), result["db_path"])
        self.assertEqual(QUESTION_BANK_SCHEMA_VERSION, result["schema_version"])
        self.assertEqual([], result["errors"])
        self.assertTrue(self.db_path.parent.is_dir())
        self.assertTrue(self.db_path.is_file())

        with closing(sqlite3.connect(self.db_path)) as connection:
            self.assertEqual(
                {"questions", "bank_imports"},
                {"questions", "bank_imports"} & _table_names(connection),
            )

    def test_questions_table_contains_required_columns_and_indices(self) -> None:
        from admilab.bank import initialize_question_bank

        initialize_question_bank(self.db_path)

        with closing(sqlite3.connect(self.db_path)) as connection:
            columns = _column_names(connection, "questions")
            for column in [
                "id",
                "bank_question_id",
                "import_id",
                "candidate_id",
                "external_id",
                "university",
                "course",
                "topic",
                "subtopic",
                "difficulty",
                "source_name",
                "source_type",
                "question_year",
                "exam_period",
                "correct_answer",
                "has_correct_answer",
                "bank_image_path",
                "original_image_path",
                "review_current_image_path",
                "image_sha256",
                "review_status",
                "bank_status",
                "reviewed_at",
                "reviewed_by",
                "license_status",
                "legal_notes",
                "created_at",
                "updated_at",
                "synced_at",
            ]:
                self.assertIn(column, columns)

            index_names = _index_names(connection, "questions")
            for index_name in [
                "idx_questions_filters",
                "idx_questions_source",
                "idx_questions_answer",
                "idx_questions_import",
            ]:
                self.assertIn(index_name, index_names)

    def test_initialize_question_bank_is_idempotent(self) -> None:
        from admilab.bank import initialize_question_bank

        first = object_to_dict(initialize_question_bank(self.db_path))
        second = object_to_dict(initialize_question_bank(self.db_path))

        self.assertTrue(first["ok"])
        self.assertTrue(second["ok"])
        self.assertEqual(str(self.db_path), second["db_path"])
        with closing(sqlite3.connect(self.db_path)) as connection:
            self.assertIn("questions", _table_names(connection))
            self.assertIn("bank_imports", _table_names(connection))

    def test_questions_table_rejects_non_approved_review_status(self) -> None:
        self._initialize_schema()

        with closing(sqlite3.connect(self.db_path)) as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                _insert_question(connection, sqlite_question_row(review_status="pending"))

    def test_questions_table_rejects_invalid_bank_status(self) -> None:
        self._initialize_schema()

        with closing(sqlite3.connect(self.db_path)) as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                _insert_question(connection, sqlite_question_row(bank_status="archived"))

    def test_questions_table_rejects_invalid_has_correct_answer(self) -> None:
        self._initialize_schema()

        with closing(sqlite3.connect(self.db_path)) as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                _insert_question(connection, sqlite_question_row(has_correct_answer=2))

    def test_questions_table_rejects_duplicate_import_candidate_pair(self) -> None:
        self._initialize_schema()

        with closing(sqlite3.connect(self.db_path)) as connection:
            _insert_question(connection, sqlite_question_row())
            with self.assertRaises(sqlite3.IntegrityError):
                _insert_question(
                    connection,
                    sqlite_question_row(bank_question_id="test-import:candidate-q001-copy"),
                )

    def _initialize_schema(self) -> None:
        from admilab.bank import initialize_question_bank

        result = object_to_dict(initialize_question_bank(self.db_path))
        self.assertTrue(result["ok"], result)


def _table_names(connection: sqlite3.Connection) -> set[str]:
    cursor = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    )
    return {str(row[0]) for row in cursor.fetchall()}


def _column_names(connection: sqlite3.Connection, table_name: str) -> set[str]:
    cursor = connection.execute(f"PRAGMA table_info({table_name})")
    return {str(row[1]) for row in cursor.fetchall()}


def _index_names(connection: sqlite3.Connection, table_name: str) -> set[str]:
    cursor = connection.execute(f"PRAGMA index_list({table_name})")
    return {str(row[1]) for row in cursor.fetchall()}


def _insert_question(connection: sqlite3.Connection, row: dict[str, Any]) -> None:
    columns = [column for column in row if column in _column_names(connection, "questions")]
    placeholders = ", ".join("?" for _column in columns)
    quoted_columns = ", ".join(columns)
    values = [row[column] for column in columns]
    connection.execute(
        f"INSERT INTO questions ({quoted_columns}) VALUES ({placeholders})",
        values,
    )
    connection.commit()


if __name__ == "__main__":
    unittest.main()
