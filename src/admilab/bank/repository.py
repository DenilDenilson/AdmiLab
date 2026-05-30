"""SQLite schema initialization for the approved question bank."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import BankMessage


DEFAULT_BANK_DB_PATH = "data/approved/question_bank.sqlite"
QUESTION_BANK_SCHEMA_VERSION = 1


@dataclass
class QuestionBankSchemaResult:
    """JSON-ready result for question-bank schema initialization."""

    ok: bool
    db_path: str
    schema_version: int = QUESTION_BANK_SCHEMA_VERSION
    errors: list[BankMessage] = field(default_factory=list)
    warnings: list[BankMessage] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "db_path": self.db_path,
            "schema_version": self.schema_version,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def initialize_question_bank(
    db_path: str | Path = DEFAULT_BANK_DB_PATH,
) -> QuestionBankSchemaResult:
    """Create the approved question-bank SQLite schema if needed."""

    db_file = Path(db_path)
    result = QuestionBankSchemaResult(ok=False, db_path=str(db_file))

    try:
        db_file.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(db_file)) as connection:
            _initialize_schema(connection)
            connection.commit()
    except (OSError, sqlite3.Error) as exc:
        result.errors.append(
            _error(
                "question_bank_schema_init_failed",
                f"question bank schema could not be initialized: {exc}",
                "db_path",
            )
        )
        return result

    result.ok = True
    return result


def _initialize_schema(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bank_question_id TEXT NOT NULL UNIQUE,
            import_id TEXT NOT NULL,
            candidate_id TEXT NOT NULL,
            external_id TEXT NOT NULL,
            source_name TEXT,
            source_type TEXT,
            source_path TEXT,
            source_url TEXT,
            institution TEXT,
            university TEXT NOT NULL,
            question_number TEXT,
            question_year INTEGER,
            exam_period TEXT,
            course TEXT NOT NULL,
            topic TEXT NOT NULL,
            subtopic TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            correct_answer TEXT,
            has_correct_answer INTEGER NOT NULL,
            bank_image_path TEXT NOT NULL,
            original_image_path TEXT,
            review_current_image_path TEXT,
            image_sha256 TEXT NOT NULL,
            statement TEXT,
            alternatives_json TEXT,
            solution TEXT,
            review_status TEXT NOT NULL CHECK (review_status = 'approved'),
            bank_status TEXT NOT NULL CHECK (
                bank_status IN ('active', 'inactive')
            ),
            reviewed_at TEXT NOT NULL,
            reviewed_by TEXT NOT NULL,
            license_status TEXT,
            legal_notes TEXT,
            source_payload_json TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            synced_at TEXT NOT NULL,
            CHECK (has_correct_answer IN (0, 1)),
            UNIQUE(import_id, candidate_id)
        );

        CREATE TABLE IF NOT EXISTS bank_imports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bank_import_id TEXT NOT NULL UNIQUE,
            import_id TEXT NOT NULL,
            reviewed_candidates_path TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            status TEXT NOT NULL,
            questions_seen INTEGER NOT NULL,
            questions_imported INTEGER NOT NULL,
            questions_updated INTEGER NOT NULL,
            questions_skipped INTEGER NOT NULL,
            questions_invalid INTEGER NOT NULL,
            questions_deactivated INTEGER NOT NULL,
            errors_total INTEGER NOT NULL,
            warnings_total INTEGER NOT NULL,
            report_path TEXT
        );

        CREATE INDEX IF NOT EXISTS idx_questions_filters
            ON questions (
                bank_status,
                university,
                course,
                topic,
                subtopic,
                difficulty
            );

        CREATE INDEX IF NOT EXISTS idx_questions_source
            ON questions (
                bank_status,
                source_name,
                question_year,
                exam_period
            );

        CREATE INDEX IF NOT EXISTS idx_questions_answer
            ON questions (bank_status, has_correct_answer);

        CREATE INDEX IF NOT EXISTS idx_questions_import
            ON questions (import_id, candidate_id);
        """
    )
    connection.execute(f"PRAGMA user_version = {QUESTION_BANK_SCHEMA_VERSION}")


def _error(code: str, message: str, field: str) -> BankMessage:
    return BankMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "DEFAULT_BANK_DB_PATH",
    "QUESTION_BANK_SCHEMA_VERSION",
    "QuestionBankSchemaResult",
    "initialize_question_bank",
]
