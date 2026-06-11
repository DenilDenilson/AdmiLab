from __future__ import annotations

import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from admilab.credits import DEFAULT_PUBLIC_DB_PATH, initialize_public_database


def record_public_feedback(
    *,
    message: str,
    db_path: str | Path = DEFAULT_PUBLIC_DB_PATH,
    user_id: int | None = None,
    generation_id: str | None = None,
    public_code: str | None = None,
    category: str | None = None,
) -> dict[str, Any]:
    message_text = _required_text(message, "message")
    initialize_public_database(db_path)
    created_at = datetime.now(timezone.utc).isoformat()
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.execute(
            """
            INSERT INTO public_feedback (
                user_id,
                generation_id,
                public_code,
                category,
                message,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                _optional_text(generation_id),
                _optional_text(public_code),
                _optional_text(category),
                message_text,
                created_at,
            ),
        )
        connection.commit()
        row = connection.execute(
            "SELECT * FROM public_feedback WHERE id = ?",
            (int(cursor.lastrowid),),
        ).fetchone()
    return _feedback_from_row(row)


def _feedback_from_row(row: sqlite3.Row | None) -> dict[str, Any]:
    if row is None:
        raise ValueError("feedback row does not exist")
    return {
        "id": int(row["id"]),
        "user_id": row["user_id"],
        "generation_id": row["generation_id"],
        "public_code": row["public_code"],
        "category": row["category"],
        "message": str(row["message"]),
        "created_at": str(row["created_at"]),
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
