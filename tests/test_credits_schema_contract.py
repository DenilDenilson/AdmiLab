from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import object_to_dict


class CreditsSchemaContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = self.tmp_path / "data" / "public" / "admilab_public.sqlite"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_initialize_public_database_creates_parent_sqlite_and_tables(self) -> None:
        from admilab.credits import initialize_public_database

        result = object_to_dict(initialize_public_database(self.db_path))

        self.assertTrue(result["ok"], result)
        self.assertEqual(str(self.db_path), result["db_path"])
        self.assertTrue(self.db_path.is_file())
        with closing(sqlite3.connect(self.db_path)) as connection:
            self.assertEqual(
                {"public_users", "credit_ledger"},
                _table_names(connection).intersection(
                    {"public_users", "credit_ledger"}
                ),
            )

    def test_initialize_public_database_creates_expected_user_columns(self) -> None:
        from admilab.credits import initialize_public_database

        initialize_public_database(self.db_path)

        with closing(sqlite3.connect(self.db_path)) as connection:
            columns = _column_names(connection, "public_users")

        self.assertEqual(
            {
                "id",
                "provider",
                "provider_user_id",
                "display_name",
                "initial_grant_applied",
                "created_at",
                "updated_at",
            },
            columns,
        )

    def test_initialize_public_database_creates_expected_ledger_columns(self) -> None:
        from admilab.credits import initialize_public_database

        initialize_public_database(self.db_path)

        with closing(sqlite3.connect(self.db_path)) as connection:
            columns = _column_names(connection, "credit_ledger")

        self.assertEqual(
            {
                "id",
                "user_id",
                "event_type",
                "amount",
                "balance_after",
                "generation_id",
                "reservation_id",
                "notes",
                "created_at",
            },
            columns,
        )

    def test_initialize_public_database_creates_indexes(self) -> None:
        from admilab.credits import initialize_public_database

        initialize_public_database(self.db_path)

        with closing(sqlite3.connect(self.db_path)) as connection:
            user_indexes = _index_names(connection, "public_users")
            ledger_indexes = _index_names(connection, "credit_ledger")

        self.assertIn("idx_public_users_provider", user_indexes)
        self.assertIn("idx_credit_ledger_user", ledger_indexes)
        self.assertIn("idx_credit_ledger_generation", ledger_indexes)

    def test_initialize_public_database_is_idempotent(self) -> None:
        from admilab.credits import initialize_public_database

        first = object_to_dict(initialize_public_database(self.db_path))
        second = object_to_dict(initialize_public_database(self.db_path))

        self.assertTrue(first["ok"], first)
        self.assertTrue(second["ok"], second)
        with closing(sqlite3.connect(self.db_path)) as connection:
            self.assertEqual(0, _row_count(connection, "public_users"))
            self.assertEqual(0, _row_count(connection, "credit_ledger"))


def _table_names(connection: sqlite3.Connection) -> set[str]:
    rows = connection.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall()
    return {str(row[0]) for row in rows}


def _column_names(connection: sqlite3.Connection, table_name: str) -> set[str]:
    return {
        str(row[1])
        for row in connection.execute(f"PRAGMA table_info({table_name})").fetchall()
    }


def _index_names(connection: sqlite3.Connection, table_name: str) -> set[str]:
    rows = connection.execute(f"PRAGMA index_list({table_name})").fetchall()
    return {str(row[1]) for row in rows}


def _row_count(connection: sqlite3.Connection, table_name: str) -> int:
    row = connection.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()
    value: Any = row[0]
    if not isinstance(value, int):
        raise AssertionError(f"Expected row count int, got {value!r}")
    return value
