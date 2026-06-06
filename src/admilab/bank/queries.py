"""Read queries for active approved bank questions."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

from .models import BankQuestionFilters
from .repository import DEFAULT_BANK_DB_PATH


QueryFilters = BankQuestionFilters | dict[str, Any] | None
_FILTER_COLUMNS = {
    "university": "university",
    "course": "course",
    "topic": "topic",
    "subtopic": "subtopic",
    "difficulty": "difficulty",
    "source_name": "source_name",
    "source_type": "source_type",
    "question_year": "question_year",
    "exam_period": "exam_period",
    "has_correct_answer": "has_correct_answer",
    "license_status": "license_status",
}


def list_bank_questions(
    filters: QueryFilters = None,
    *,
    db_path: str | Path = DEFAULT_BANK_DB_PATH,
) -> list[dict[str, Any]]:
    """List active approved bank questions matching optional filters."""

    filter_values = _filters_to_dict(filters)
    where_sql, params = _where_clause(filter_values)
    limit_sql, limit_params = _limit_clause(filter_values)
    query = (
        "SELECT * FROM questions "
        f"{where_sql} "
        "ORDER BY id ASC "
        f"{limit_sql}"
    ).strip()

    with closing(sqlite3.connect(Path(db_path))) as connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.execute(query, params + limit_params)
        return [dict(row) for row in cursor.fetchall()]


def count_bank_questions(
    filters: QueryFilters = None,
    *,
    db_path: str | Path = DEFAULT_BANK_DB_PATH,
) -> int:
    """Count active approved bank questions matching optional filters."""

    filter_values = _filters_to_dict(filters)
    where_sql, params = _where_clause(filter_values)
    query = f"SELECT COUNT(*) FROM questions {where_sql}"

    with closing(sqlite3.connect(Path(db_path))) as connection:
        cursor = connection.execute(query, params)
        return int(cursor.fetchone()[0])


def get_bank_filter_options(
    filters: QueryFilters = None,
    *,
    db_path: str | Path = DEFAULT_BANK_DB_PATH,
) -> dict[str, list[Any]]:
    """Return available filter values from active approved questions."""

    filter_values = _filters_to_dict(filters)
    option_fields = ("university", "course", "topic", "subtopic", "difficulty")

    with closing(sqlite3.connect(Path(db_path))) as connection:
        return {
            field_name: _distinct_values(
                connection,
                column_name=_FILTER_COLUMNS[field_name],
                filters=filter_values,
            )
            for field_name in option_fields
        }


def _filters_to_dict(
    filters: QueryFilters,
) -> dict[str, Any]:
    if filters is None:
        return BankQuestionFilters().to_dict()

    if hasattr(filters, "to_dict"):
        data = filters.to_dict()
    elif isinstance(filters, dict):
        data = dict(filters)
    else:
        data = {}

    return {
        "university": _none_if_blank(data.get("university")),
        "course": _none_if_blank(data.get("course")),
        "topic": _none_if_blank(data.get("topic")),
        "subtopic": _none_if_blank(data.get("subtopic")),
        "difficulty": _none_if_blank(data.get("difficulty")),
        "source_name": _none_if_blank(data.get("source_name")),
        "source_type": _none_if_blank(data.get("source_type")),
        "question_year": _none_if_blank(data.get("question_year")),
        "exam_period": _none_if_blank(data.get("exam_period")),
        "has_correct_answer": data.get("has_correct_answer"),
        "license_status": _none_if_blank(data.get("license_status")),
        "limit": data.get("limit"),
        "offset": data.get("offset"),
    }


def _where_clause(filters: dict[str, Any]) -> tuple[str, list[Any]]:
    clauses = [
        "bank_status = ?",
        "review_status = ?",
    ]
    params: list[Any] = [
        "active",
        "approved",
    ]

    for filter_name, column_name in _FILTER_COLUMNS.items():
        value = filters.get(filter_name)
        if value is None:
            continue
        if isinstance(value, list):
            if not value:
                continue
            placeholders = ", ".join("?" for _ in value)
            clauses.append(f"{column_name} IN ({placeholders})")
            params.extend(_sql_filter_value(filter_name, item) for item in value)
            continue
        clauses.append(f"{column_name} = ?")
        params.append(_sql_filter_value(filter_name, value))

    return "WHERE " + " AND ".join(clauses), params


def _distinct_values(
    connection: sqlite3.Connection,
    *,
    column_name: str,
    filters: dict[str, Any],
) -> list[Any]:
    where_sql, params = _where_clause(filters)
    query = (
        f"SELECT DISTINCT {column_name} FROM questions "
        f"{where_sql} "
        f"AND {column_name} IS NOT NULL "
        f"AND {column_name} != '' "
        f"ORDER BY {column_name} ASC"
    )
    cursor = connection.execute(query, params)
    return [row[0] for row in cursor.fetchall()]


def _limit_clause(filters: dict[str, Any]) -> tuple[str, list[Any]]:
    limit = _non_negative_int(filters.get("limit"))
    offset = _non_negative_int(filters.get("offset"))

    if limit is None and offset is None:
        return "", []
    if limit is None:
        return "LIMIT -1 OFFSET ?", [offset]
    if offset is None:
        return "LIMIT ?", [limit]
    return "LIMIT ? OFFSET ?", [limit, offset]


def _sql_filter_value(filter_name: str, value: Any) -> Any:
    if filter_name == "has_correct_answer":
        return _bool_to_sql(value)
    return value


def _non_negative_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    if number < 0:
        return None
    return number


def _none_if_blank(value: Any) -> Any:
    if isinstance(value, str) and not value.strip():
        return None
    if isinstance(value, (list, tuple, set)):
        values: list[str] = []
        seen: set[str] = set()
        for item in value:
            if not isinstance(item, str):
                continue
            text = item.strip()
            if not text or text in seen:
                continue
            seen.add(text)
            values.append(text)
        return values or None
    return value


def _bool_to_sql(value: Any) -> int:
    if isinstance(value, str):
        return 1 if value.strip().lower() in {"1", "true", "yes", "si"} else 0
    return 1 if bool(value) else 0


__all__ = [
    "count_bank_questions",
    "get_bank_filter_options",
    "list_bank_questions",
]
