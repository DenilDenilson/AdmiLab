from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path


class CreditsReservationContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = self.tmp_path / "public.sqlite"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_reserve_credit_debits_balance_and_records_generation(self) -> None:
        from admilab.credits import create_or_get_user, get_credit_balance, reserve_credit

        user = create_or_get_user(
            provider="telegram",
            provider_user_id="tg-300",
            db_path=self.db_path,
        )

        reservation = reserve_credit(
            user["id"],
            generation_id="gen-001",
            db_path=self.db_path,
        )
        balance = get_credit_balance(user["id"], db_path=self.db_path)

        self.assertEqual("gen-001", reservation["generation_id"])
        self.assertEqual(6, reservation["balance_after"])
        self.assertEqual(6, balance["balance"])
        self.assertEqual(1, _ledger_count(self.db_path, "reserve"))

    def test_finalize_reservation_is_idempotent_and_keeps_debited_balance(self) -> None:
        from admilab.credits import (
            create_or_get_user,
            finalize_credit_reservation,
            get_credit_balance,
            reserve_credit,
        )

        user = create_or_get_user(
            provider="telegram",
            provider_user_id="tg-301",
            db_path=self.db_path,
        )
        reservation = reserve_credit(
            user["id"],
            generation_id="gen-002",
            db_path=self.db_path,
        )

        first = finalize_credit_reservation(
            reservation["reservation_id"],
            db_path=self.db_path,
        )
        second = finalize_credit_reservation(
            reservation["reservation_id"],
            db_path=self.db_path,
        )
        balance = get_credit_balance(user["id"], db_path=self.db_path)

        self.assertEqual("consume", first["event_type"])
        self.assertEqual(first["ledger_id"], second["ledger_id"])
        self.assertEqual(6, balance["balance"])
        self.assertEqual(1, _ledger_count(self.db_path, "consume"))

    def test_refund_reservation_restores_balance_once(self) -> None:
        from admilab.credits import (
            create_or_get_user,
            get_credit_balance,
            refund_credit_reservation,
            reserve_credit,
        )

        user = create_or_get_user(
            provider="telegram",
            provider_user_id="tg-302",
            db_path=self.db_path,
        )
        reservation = reserve_credit(
            user["id"],
            generation_id="gen-003",
            db_path=self.db_path,
        )

        first = refund_credit_reservation(
            reservation["reservation_id"],
            db_path=self.db_path,
        )
        second = refund_credit_reservation(
            reservation["reservation_id"],
            db_path=self.db_path,
        )
        balance = get_credit_balance(user["id"], db_path=self.db_path)

        self.assertEqual("refund", first["event_type"])
        self.assertEqual(first["ledger_id"], second["ledger_id"])
        self.assertEqual(7, balance["balance"])
        self.assertEqual(1, _ledger_count(self.db_path, "refund"))

    def test_reserve_rejects_insufficient_balance_without_negative_ledger(
        self,
    ) -> None:
        from admilab.credits import CreditError, create_or_get_user, reserve_credit

        user = create_or_get_user(
            provider="telegram",
            provider_user_id="tg-303",
            db_path=self.db_path,
        )

        with self.assertRaises(CreditError) as raised:
            reserve_credit(
                user["id"],
                generation_id="gen-004",
                amount=8,
                db_path=self.db_path,
            )

        self.assertEqual("insufficient_credits", raised.exception.code)
        self.assertEqual(0, _ledger_count(self.db_path, "reserve"))


def _ledger_count(db_path: Path, event_type: str) -> int:
    with closing(sqlite3.connect(db_path)) as connection:
        row = connection.execute(
            "SELECT COUNT(*) FROM credit_ledger WHERE event_type = ?",
            (event_type,),
        ).fetchone()
    return int(row[0])
