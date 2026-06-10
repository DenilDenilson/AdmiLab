from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


DEFAULT_PUBLIC_DB_PATH = Path("data/public/admilab_public.sqlite")
PUBLIC_DB_SCHEMA_VERSION = 1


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
        """
    )
