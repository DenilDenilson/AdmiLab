from __future__ import annotations

import sqlite3
import uuid
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


DEFAULT_PUBLIC_DB_PATH = Path("data/public/admilab_public.sqlite")
PUBLIC_DB_SCHEMA_VERSION = 1
INITIAL_CREDIT_GRANT = 7


class CreditError(ValueError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    def to_dict(self) -> dict[str, str]:
        return {
            "code": self.code,
            "message": self.message,
        }


@dataclass
class PublicDatabaseResult:
    ok: bool
    db_path: str
    schema_version: int
    errors: list[dict[str, str]] = field(default_factory=list)
    warnings: list[dict[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "db_path": self.db_path,
            "schema_version": self.schema_version,
            "errors": list(self.errors),
            "warnings": list(self.warnings),
        }


def initialize_public_database(
    db_path: str | Path = DEFAULT_PUBLIC_DB_PATH,
) -> PublicDatabaseResult:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with closing(sqlite3.connect(path)) as connection:
            connection.execute("PRAGMA foreign_keys = ON")
            _create_schema(connection)
            connection.commit()
    except sqlite3.Error as exc:
        return PublicDatabaseResult(
            ok=False,
            db_path=str(path),
            schema_version=PUBLIC_DB_SCHEMA_VERSION,
            errors=[
                {
                    "code": "public_db_initialize_failed",
                    "message": str(exc),
                    "field": "db_path",
                }
            ],
        )

    return PublicDatabaseResult(
        ok=True,
        db_path=str(path),
        schema_version=PUBLIC_DB_SCHEMA_VERSION,
    )


def create_or_get_user(
    *,
    provider: str,
    provider_user_id: str,
    display_name: str | None = None,
    db_path: str | Path = DEFAULT_PUBLIC_DB_PATH,
) -> dict[str, Any]:
    provider_text = _required_text(provider, "provider")
    provider_user_text = _required_text(provider_user_id, "provider_user_id")
    display_name_text = _optional_text(display_name)
    initialize_public_database(db_path)

    now = _utc_now()
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")
        row = _find_user_row(connection, provider_text, provider_user_text)
        created = False
        if row is None:
            cursor = connection.execute(
                """
                INSERT INTO public_users (
                    provider,
                    provider_user_id,
                    display_name,
                    initial_grant_applied,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, 1, ?, ?)
                """,
                (
                    provider_text,
                    provider_user_text,
                    display_name_text,
                    now,
                    now,
                ),
            )
            user_id = int(cursor.lastrowid)
            _insert_ledger_entry(
                connection,
                user_id=user_id,
                event_type="grant",
                amount=INITIAL_CREDIT_GRANT,
                balance_after=INITIAL_CREDIT_GRANT,
                notes="initial grant",
                created_at=now,
            )
            created = True
            row = _user_row_by_id(connection, user_id)
        elif display_name_text is not None and display_name_text != row["display_name"]:
            connection.execute(
                """
                UPDATE public_users
                SET display_name = ?, updated_at = ?
                WHERE id = ?
                """,
                (display_name_text, now, row["id"]),
            )
            row = _user_row_by_id(connection, int(row["id"]))

        connection.commit()

    user = _public_user_from_row(row)
    user["created"] = created
    user["credits"] = get_credit_balance(user["id"], db_path=db_path)["balance"]
    return user


def get_credit_balance(
    user_id: int,
    *,
    db_path: str | Path = DEFAULT_PUBLIC_DB_PATH,
) -> dict[str, Any]:
    initialize_public_database(db_path)
    user_id_value = _positive_int(user_id, "user_id")
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        user = _user_row_by_id(connection, user_id_value)
        if user is None:
            raise ValueError(f"user_id {user_id_value} does not exist")
        balance = _ledger_balance(connection, user_id_value)
    return {
        "user_id": user_id_value,
        "balance": balance,
    }


def reserve_credit(
    user_id: int,
    *,
    generation_id: str,
    amount: int = 1,
    db_path: str | Path = DEFAULT_PUBLIC_DB_PATH,
) -> dict[str, Any]:
    user_id_value = _positive_int(user_id, "user_id")
    amount_value = _positive_int(amount, "amount")
    generation_id_text = _required_text(generation_id, "generation_id")
    reservation_id = f"res_{uuid.uuid4().hex}"
    initialize_public_database(db_path)

    now = _utc_now()
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")
        if _user_row_by_id(connection, user_id_value) is None:
            raise CreditError("user_not_found", f"user_id {user_id_value} does not exist")
        balance = _ledger_balance(connection, user_id_value)
        if balance < amount_value:
            raise CreditError(
                "insufficient_credits",
                f"user_id {user_id_value} has {balance} credits available",
            )
        balance_after = balance - amount_value
        ledger_id = _insert_ledger_entry(
            connection,
            user_id=user_id_value,
            event_type="reserve",
            amount=-amount_value,
            balance_after=balance_after,
            generation_id=generation_id_text,
            reservation_id=reservation_id,
            notes="credit reserved for generation",
            created_at=now,
        )
        connection.commit()

    return {
        "reservation_id": reservation_id,
        "ledger_id": ledger_id,
        "user_id": user_id_value,
        "generation_id": generation_id_text,
        "amount": amount_value,
        "balance_after": balance_after,
    }


def finalize_credit_reservation(
    reservation_id: str,
    *,
    db_path: str | Path = DEFAULT_PUBLIC_DB_PATH,
) -> dict[str, Any]:
    reservation_id_text = _required_text(reservation_id, "reservation_id")
    initialize_public_database(db_path)

    now = _utc_now()
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")
        reserve = _reservation_row(connection, reservation_id_text)
        if reserve is None:
            raise CreditError(
                "reservation_not_found",
                f"reservation {reservation_id_text} does not exist",
            )
        terminal = _terminal_reservation_row(connection, reservation_id_text)
        if terminal is not None:
            if terminal["event_type"] == "consume":
                connection.commit()
                return _reservation_event_payload(terminal)
            raise CreditError(
                "reservation_refunded",
                f"reservation {reservation_id_text} was already refunded",
            )

        ledger_id = _insert_ledger_entry(
            connection,
            user_id=int(reserve["user_id"]),
            event_type="consume",
            amount=0,
            balance_after=int(reserve["balance_after"]),
            generation_id=reserve["generation_id"],
            reservation_id=reservation_id_text,
            notes="credit reservation consumed",
            created_at=now,
        )
        row = _ledger_row_by_id(connection, ledger_id)
        connection.commit()
    return _reservation_event_payload(row)


def refund_credit_reservation(
    reservation_id: str,
    *,
    db_path: str | Path = DEFAULT_PUBLIC_DB_PATH,
) -> dict[str, Any]:
    reservation_id_text = _required_text(reservation_id, "reservation_id")
    initialize_public_database(db_path)

    now = _utc_now()
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")
        reserve = _reservation_row(connection, reservation_id_text)
        if reserve is None:
            raise CreditError(
                "reservation_not_found",
                f"reservation {reservation_id_text} does not exist",
            )
        terminal = _terminal_reservation_row(connection, reservation_id_text)
        if terminal is not None:
            if terminal["event_type"] == "refund":
                connection.commit()
                return _reservation_event_payload(terminal)
            raise CreditError(
                "reservation_consumed",
                f"reservation {reservation_id_text} was already consumed",
            )

        balance_after = _ledger_balance(connection, int(reserve["user_id"])) + abs(
            int(reserve["amount"])
        )
        ledger_id = _insert_ledger_entry(
            connection,
            user_id=int(reserve["user_id"]),
            event_type="refund",
            amount=abs(int(reserve["amount"])),
            balance_after=balance_after,
            generation_id=reserve["generation_id"],
            reservation_id=reservation_id_text,
            notes="credit reservation refunded",
            created_at=now,
        )
        row = _ledger_row_by_id(connection, ledger_id)
        connection.commit()
    return _reservation_event_payload(row)


def _create_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS public_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            provider TEXT NOT NULL,
            provider_user_id TEXT NOT NULL,
            display_name TEXT,
            initial_grant_applied INTEGER NOT NULL DEFAULT 0
                CHECK (initial_grant_applied IN (0, 1)),
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            UNIQUE (provider, provider_user_id)
        );

        CREATE TABLE IF NOT EXISTS credit_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            event_type TEXT NOT NULL CHECK (
                event_type IN ('grant', 'reserve', 'consume', 'refund')
            ),
            amount INTEGER NOT NULL,
            balance_after INTEGER NOT NULL CHECK (balance_after >= 0),
            generation_id TEXT,
            reservation_id TEXT,
            notes TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES public_users(id)
        );

        CREATE INDEX IF NOT EXISTS idx_public_users_provider
            ON public_users (provider, provider_user_id);

        CREATE INDEX IF NOT EXISTS idx_credit_ledger_user
            ON credit_ledger (user_id, id);

        CREATE INDEX IF NOT EXISTS idx_credit_ledger_generation
            ON credit_ledger (generation_id);

        CREATE TABLE IF NOT EXISTS public_generations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            generation_id TEXT NOT NULL UNIQUE,
            user_id INTEGER NOT NULL,
            public_code TEXT NOT NULL,
            decoded_selection_json TEXT NOT NULL,
            status TEXT NOT NULL CHECK (status IN ('success', 'failed')),
            main_pdf_url TEXT,
            answer_key_pdf_url TEXT,
            credit_ledger_id INTEGER,
            created_at TEXT NOT NULL,
            finished_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES public_users(id),
            FOREIGN KEY (credit_ledger_id) REFERENCES credit_ledger(id)
        );

        CREATE INDEX IF NOT EXISTS idx_public_generations_user
            ON public_generations (user_id, id);

        CREATE INDEX IF NOT EXISTS idx_public_generations_generation_id
            ON public_generations (generation_id);

        CREATE TABLE IF NOT EXISTS public_feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            generation_id TEXT,
            public_code TEXT,
            category TEXT,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES public_users(id)
        );

        CREATE INDEX IF NOT EXISTS idx_public_feedback_generation
            ON public_feedback (generation_id);

        CREATE INDEX IF NOT EXISTS idx_public_feedback_user
            ON public_feedback (user_id, id);
        """
    )


def _find_user_row(
    connection: sqlite3.Connection,
    provider: str,
    provider_user_id: str,
) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT *
        FROM public_users
        WHERE provider = ? AND provider_user_id = ?
        """,
        (provider, provider_user_id),
    ).fetchone()


def _user_row_by_id(
    connection: sqlite3.Connection,
    user_id: int,
) -> sqlite3.Row | None:
    return connection.execute(
        "SELECT * FROM public_users WHERE id = ?",
        (user_id,),
    ).fetchone()


def _insert_ledger_entry(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    event_type: str,
    amount: int,
    balance_after: int,
    notes: str | None,
    created_at: str,
    generation_id: str | None = None,
    reservation_id: str | None = None,
) -> int:
    cursor = connection.execute(
        """
        INSERT INTO credit_ledger (
            user_id,
            event_type,
            amount,
            balance_after,
            generation_id,
            reservation_id,
            notes,
            created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            event_type,
            amount,
            balance_after,
            generation_id,
            reservation_id,
            notes,
            created_at,
        ),
    )
    return int(cursor.lastrowid)


def _ledger_balance(connection: sqlite3.Connection, user_id: int) -> int:
    row = connection.execute(
        """
        SELECT balance_after
        FROM credit_ledger
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (user_id,),
    ).fetchone()
    if row is None:
        return 0
    return int(row["balance_after"])


def _reservation_row(
    connection: sqlite3.Connection,
    reservation_id: str,
) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT *
        FROM credit_ledger
        WHERE reservation_id = ? AND event_type = 'reserve'
        ORDER BY id ASC
        LIMIT 1
        """,
        (reservation_id,),
    ).fetchone()


def _terminal_reservation_row(
    connection: sqlite3.Connection,
    reservation_id: str,
) -> sqlite3.Row | None:
    return connection.execute(
        """
        SELECT *
        FROM credit_ledger
        WHERE reservation_id = ? AND event_type IN ('consume', 'refund')
        ORDER BY id ASC
        LIMIT 1
        """,
        (reservation_id,),
    ).fetchone()


def _ledger_row_by_id(
    connection: sqlite3.Connection,
    ledger_id: int,
) -> sqlite3.Row:
    row = connection.execute(
        "SELECT * FROM credit_ledger WHERE id = ?",
        (ledger_id,),
    ).fetchone()
    if row is None:
        raise CreditError("ledger_not_found", f"ledger id {ledger_id} does not exist")
    return row


def _reservation_event_payload(row: sqlite3.Row | None) -> dict[str, Any]:
    if row is None:
        raise CreditError("ledger_not_found", "ledger event does not exist")
    return {
        "ledger_id": int(row["id"]),
        "user_id": int(row["user_id"]),
        "event_type": str(row["event_type"]),
        "amount": int(row["amount"]),
        "balance_after": int(row["balance_after"]),
        "generation_id": row["generation_id"],
        "reservation_id": row["reservation_id"],
    }


def _public_user_from_row(row: sqlite3.Row | None) -> dict[str, Any]:
    if row is None:
        raise ValueError("user row does not exist")
    return {
        "id": int(row["id"]),
        "provider": str(row["provider"]),
        "provider_user_id": str(row["provider_user_id"]),
        "display_name": row["display_name"],
        "initial_grant_applied": bool(row["initial_grant_applied"]),
        "created_at": str(row["created_at"]),
        "updated_at": str(row["updated_at"]),
    }


def _required_text(value: Any, field: str) -> str:
    text = _optional_text(value)
    if text is None:
        raise ValueError(f"{field} is required")
    return text


def _optional_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text or None


def _positive_int(value: Any, field: str) -> int:
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    raise ValueError(f"{field} must be a positive integer")


def _utc_now() -> str:
    from datetime import datetime, timezone

    return datetime.now(timezone.utc).isoformat()
