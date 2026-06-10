from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


class PublicGenerationRecordContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = self.tmp_path / "public.sqlite"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_public_generations_table_is_created_with_expected_columns(self) -> None:
        from admilab.credits import initialize_public_database

        initialize_public_database(self.db_path)

        with closing(sqlite3.connect(self.db_path)) as connection:
            columns = _column_names(connection, "public_generations")

        self.assertEqual(
            {
                "id",
                "generation_id",
                "user_id",
                "public_code",
                "decoded_selection_json",
                "status",
                "main_pdf_url",
                "answer_key_pdf_url",
                "credit_ledger_id",
                "created_at",
                "finished_at",
            },
            columns,
        )

    def test_records_and_reads_public_generation_without_internal_paths(self) -> None:
        from admilab.credits import create_or_get_user
        from admilab.public_generations import (
            get_public_generation,
            record_public_generation,
        )

        user = create_or_get_user(
            provider="telegram",
            provider_user_id="tg-record",
            db_path=self.db_path,
        )

        recorded = record_public_generation(
            db_path=self.db_path,
            user_id=user["id"],
            generation_id="exam_20260609T120000Z_record",
            public_code="AD-ABC-HJKM",
            decoded_selection={"university": "uni", "exam_type": "matematica"},
            status="success",
            main_pdf_url="/api/generations/exam_20260609T120000Z_record/files/main",
            answer_key_pdf_url=(
                "/api/generations/exam_20260609T120000Z_record/files/answer-key"
            ),
            credit_ledger_id=None,
        )
        loaded = get_public_generation(
            "exam_20260609T120000Z_record",
            db_path=self.db_path,
        )

        self.assertEqual(recorded, loaded)
        self.assertEqual("success", loaded["status"])
        self.assertNotIn("path", str(loaded).lower())


def _column_names(connection: sqlite3.Connection, table_name: str) -> set[str]:
    return {
        str(row[1])
        for row in connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    }
