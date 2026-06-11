from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


class CreditsGrantContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = self.tmp_path / "public.sqlite"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_new_user_receives_initial_seven_credit_grant(self) -> None:
        from admilab.credits import create_or_get_user, get_credit_balance

        user = create_or_get_user(
            provider="telegram",
            provider_user_id="tg-100",
            display_name="Daniel",
            db_path=self.db_path,
        )
        balance = get_credit_balance(user["id"], db_path=self.db_path)

        self.assertTrue(user["created"], user)
        self.assertEqual(7, user["credits"])
        self.assertEqual(7, balance["balance"])
        self.assertTrue(user["initial_grant_applied"])
        self.assertEqual(1, _ledger_count(self.db_path, "grant"))

    def test_existing_user_does_not_receive_duplicate_grant(self) -> None:
        from admilab.credits import create_or_get_user, get_credit_balance

        first = create_or_get_user(
            provider="telegram",
            provider_user_id="tg-100",
            display_name="Daniel",
            db_path=self.db_path,
        )
        second = create_or_get_user(
            provider="telegram",
            provider_user_id="tg-100",
            display_name="Dnl",
            db_path=self.db_path,
        )
        balance = get_credit_balance(second["id"], db_path=self.db_path)

        self.assertEqual(first["id"], second["id"])
        self.assertFalse(second["created"], second)
        self.assertEqual("Dnl", second["display_name"])
        self.assertEqual(7, balance["balance"])
        self.assertEqual(1, _ledger_count(self.db_path, "grant"))


def _ledger_count(db_path: Path, event_type: str) -> int:
    with closing(sqlite3.connect(db_path)) as connection:
        row = connection.execute(
            "SELECT COUNT(*) FROM credit_ledger WHERE event_type = ?",
            (event_type,),
        ).fetchone()
    return int(row[0])
