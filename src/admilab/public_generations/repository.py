from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from admilab.credits import DEFAULT_PUBLIC_DB_PATH, initialize_public_database


def record_public_generation(
    *,
    db_path: str | Path = DEFAULT_PUBLIC_DB_PATH,
    user_id: int,
    generation_id: str,
    public_code: str,
    decoded_selection: dict[str, Any],
    status: str,
    main_pdf_url: str | None = None,
    answer_key_pdf_url: str | None = None,
    credit_ledger_id: int | None = None,
) -> dict[str, Any]:
    if status not in {"success", "failed"}:
        raise ValueError("public generation status must be success or failed")
    initialize_public_database(db_path)
    now = datetime.now(timezone.utc).isoformat()
    decoded_json = json.dumps(
        decoded_selection,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    )

    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.execute(
            """
            INSERT INTO public_generations (
                generation_id,
                user_id,
                public_code,
                decoded_selection_json,
                status,
                main_pdf_url,
                answer_key_pdf_url,
                credit_ledger_id,
                created_at,
                finished_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                generation_id,
                user_id,
                public_code,
                decoded_json,
                status,
                main_pdf_url,
                answer_key_pdf_url,
                credit_ledger_id,
                now,
                now,
            ),
        )
        connection.commit()
        row = connection.execute(
            "SELECT * FROM public_generations WHERE id = ?",
            (int(cursor.lastrowid),),
        ).fetchone()
    return _generation_from_row(row)


def get_public_generation(
    generation_id: str,
    *,
    db_path: str | Path = DEFAULT_PUBLIC_DB_PATH,
) -> dict[str, Any] | None:
    initialize_public_database(db_path)
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        row = connection.execute(
            "SELECT * FROM public_generations WHERE generation_id = ?",
            (generation_id,),
        ).fetchone()
    if row is None:
        return None
    return _generation_from_row(row)


def _generation_from_row(row: sqlite3.Row | None) -> dict[str, Any]:
    if row is None:
        raise ValueError("public generation row does not exist")
    return {
        "id": int(row["id"]),
        "generation_id": str(row["generation_id"]),
        "user_id": int(row["user_id"]),
        "public_code": str(row["public_code"]),
        "decoded_selection": json.loads(str(row["decoded_selection_json"])),
        "status": str(row["status"]),
        "main_pdf_url": row["main_pdf_url"],
        "answer_key_pdf_url": row["answer_key_pdf_url"],
        "credit_ledger_id": row["credit_ledger_id"],
        "created_at": str(row["created_at"]),
        "finished_at": str(row["finished_at"]),
    }
