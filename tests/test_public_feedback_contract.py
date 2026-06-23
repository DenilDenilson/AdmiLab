from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


class PublicFeedbackContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = self.tmp_path / "public.sqlite"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_public_feedback_table_is_created(self) -> None:
        from admilab.credits import initialize_public_database

        initialize_public_database(self.db_path)

        with closing(sqlite3.connect(self.db_path)) as connection:
            columns = _column_names(connection, "public_feedback")

        self.assertEqual(
            {
                "id",
                "user_id",
                "generation_id",
                "public_code",
                "category",
                "message",
                "created_at",
            },
            columns,
        )

    def test_records_feedback_with_optional_generation_and_code(self) -> None:
        from admilab.public_feedback import record_public_feedback

        item = record_public_feedback(
            db_path=self.db_path,
            user_id=None,
            generation_id="exam_20260609T120000Z_feedback",
            public_code="AD-ABC-HJKM",
            category="bug",
            message="La pregunta 3 se ve borrosa.",
        )

        self.assertEqual("bug", item["category"])
        self.assertEqual("La pregunta 3 se ve borrosa.", item["message"])
        self.assertEqual("exam_20260609T120000Z_feedback", item["generation_id"])
        self.assertEqual("AD-ABC-HJKM", item["public_code"])

    def test_rejects_blank_message(self) -> None:
        from admilab.public_feedback import record_public_feedback

        with self.assertRaises(ValueError):
            record_public_feedback(db_path=self.db_path, message="   ")


def _column_names(connection: sqlite3.Connection, table_name: str) -> set[str]:
    return {
        str(row[1])
        for row in connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    }
