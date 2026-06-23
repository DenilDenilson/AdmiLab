"""Initial sync from reviewed candidates into the approved question bank."""

from __future__ import annotations

import argparse
import json
import re
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .bank_validator import validate_reviewed_candidate_for_bank
from .image_store import store_approved_candidate_image
from .models import (
    BankImportReport,
    BankImportSummary,
    BankMessage,
    BankQuestionResult,
)
from .repository import DEFAULT_BANK_DB_PATH, initialize_question_bank
from .reviewed_loader import (
    REVIEWED_CANDIDATES_FILENAME,
    load_reviewed_candidates_for_bank,
)


def main(argv: list[str] | None = None) -> int:
    """Run the local question-bank sync CLI."""

    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    report = sync_reviewed_import_to_bank(
        import_id=args.import_id,
        data_dir=args.data_dir,
        taxonomy_path=args.taxonomy_path,
        db_path=args.db_path,
    )
    _print_cli_summary(report, data_dir=args.data_dir)
    return 0 if report.status in {"success", "partial"} else 1


def sync_reviewed_import_to_bank(
    import_id: str,
    data_dir: str | Path = "data",
    taxonomy_path: str | Path = "taxonomy/uni.yaml",
    db_path: str | Path = DEFAULT_BANK_DB_PATH,
) -> BankImportReport:
    """Import approved reviewed candidates into the initial SQLite bank."""

    started_at = _now_utc()
    resolved_db_path = _resolve_db_path(data_dir, db_path)
    report = BankImportReport(
        bank_import_id=_bank_import_id(import_id, started_at),
        import_id=import_id,
        started_at=started_at,
        status="failed",
        reviewed_candidates_path=str(
            Path(data_dir)
            / "reviewed"
            / str(import_id)
            / REVIEWED_CANDIDATES_FILENAME
        ),
        db_path=str(resolved_db_path),
    )

    schema_result = initialize_question_bank(resolved_db_path)
    report.errors.extend(schema_result.errors)
    report.warnings.extend(schema_result.warnings)
    if not schema_result.ok:
        return _finish_report(report)

    load_result = load_reviewed_candidates_for_bank(data_dir, import_id)
    report.errors.extend(load_result.errors)
    report.warnings.extend(load_result.warnings)
    if not load_result.ok:
        return _finish_and_persist_report(
            report,
            data_dir=data_dir,
            db_path=resolved_db_path,
        )

    report.import_id = load_result.import_id
    report.summary.questions_seen = len(load_result.reviewed_candidates)
    current_approved_ids = _current_approved_bank_question_ids(
        load_result.reviewed_candidates,
        load_result.import_id,
    )
    with closing(sqlite3.connect(resolved_db_path)) as connection:
        for candidate in load_result.reviewed_candidates:
            question_result = _process_candidate(
                connection=connection,
                candidate=candidate,
                import_id=load_result.import_id,
                data_dir=data_dir,
                taxonomy_path=taxonomy_path,
            )
            report.question_results.append(question_result)
        report.question_results.extend(
            _deactivate_questions_not_approved(
                connection=connection,
                import_id=load_result.import_id,
                current_approved_bank_question_ids=current_approved_ids,
            )
        )
        connection.commit()

    return _finish_and_persist_report(
        report,
        data_dir=data_dir,
        db_path=resolved_db_path,
    )


def _process_candidate(
    *,
    connection: sqlite3.Connection,
    candidate: dict[str, Any],
    import_id: str,
    data_dir: str | Path,
    taxonomy_path: str | Path,
) -> BankQuestionResult:
    validation_result = validate_reviewed_candidate_for_bank(
        candidate,
        taxonomy_path=taxonomy_path,
    )
    if validation_result.result != "imported":
        _add_taxonomy_context(validation_result)
        return validation_result

    image_result = store_approved_candidate_image(candidate, data_dir=data_dir)
    validation_result.warnings.extend(image_result.warnings)
    if not image_result.ok:
        validation_result.result = "invalid"
        validation_result.errors.extend(image_result.errors)
        return validation_result

    bank_question_id = _bank_question_id(import_id, candidate.get("candidate_id"))
    validation_result.bank_question_id = bank_question_id
    try:
        row = _question_row(
            candidate=candidate,
            import_id=import_id,
            bank_question_id=bank_question_id,
            bank_image_path=image_result.bank_image_path,
            original_image_path=image_result.original_image_path,
            review_current_image_path=image_result.review_current_image_path,
            image_sha256=image_result.image_sha256,
        )
        existing_created_at = _existing_question_created_at(
            connection,
            bank_question_id,
        )
        if existing_created_at is None:
            _insert_question(connection, row)
        else:
            row["created_at"] = existing_created_at
            _update_question(connection, row)
            validation_result.result = "updated"
    except (sqlite3.Error, ValueError) as exc:
        validation_result.result = "invalid"
        validation_result.errors.append(
            _error(
                "question_save_failed",
                f"approved question could not be saved: {exc}",
                "questions",
            )
        )

    return validation_result


def _add_taxonomy_context(result: BankQuestionResult) -> None:
    taxonomy_fields = {"course", "topic", "subtopic", "difficulty", "taxonomy"}
    has_taxonomy_error = any(
        error.field in taxonomy_fields or "taxonomy" in error.code
        for error in result.errors
    )
    if not has_taxonomy_error:
        return

    if any(error.code == "taxonomy_invalid" for error in result.errors):
        return

    result.errors.append(
        _error(
            "taxonomy_invalid",
            "taxonomy validation failed for approved bank import",
            "taxonomy",
        )
    )


def _current_approved_bank_question_ids(
    candidates: list[dict[str, Any]],
    import_id: str,
) -> set[str]:
    ids: set[str] = set()
    for candidate in candidates:
        if candidate.get("review_status") != "approved":
            continue

        candidate_id = _optional_text(candidate.get("candidate_id"))
        if _is_blank(candidate_id):
            continue
        ids.add(_bank_question_id(import_id, candidate_id))

    return ids


def _deactivate_questions_not_approved(
    *,
    connection: sqlite3.Connection,
    import_id: str,
    current_approved_bank_question_ids: set[str],
) -> list[BankQuestionResult]:
    active_rows = connection.execute(
        """
        SELECT bank_question_id, candidate_id, external_id, review_status
        FROM questions
        WHERE import_id = ? AND bank_status = 'active'
        ORDER BY external_id, candidate_id
        """,
        [import_id],
    ).fetchall()

    deactivated_results: list[BankQuestionResult] = []
    for bank_question_id, candidate_id, external_id, review_status in active_rows:
        if bank_question_id in current_approved_bank_question_ids:
            continue

        now = _now_utc()
        connection.execute(
            """
            UPDATE questions
            SET bank_status = 'inactive',
                updated_at = ?,
                synced_at = ?
            WHERE bank_question_id = ? AND bank_status = 'active'
            """,
            [now, now, bank_question_id],
        )
        deactivated_results.append(
            BankQuestionResult(
                candidate_id=candidate_id,
                external_id=external_id,
                review_status=review_status,
                bank_question_id=bank_question_id,
                result="deactivated",
            )
        )

    return deactivated_results


def _insert_question(
    connection: sqlite3.Connection,
    row: dict[str, Any],
) -> None:
    columns = list(row.keys())
    placeholders = ", ".join("?" for _column in columns)
    column_names = ", ".join(columns)
    connection.execute(
        f"INSERT INTO questions ({column_names}) VALUES ({placeholders})",
        [row[column] for column in columns],
    )


def _update_question(
    connection: sqlite3.Connection,
    row: dict[str, Any],
) -> None:
    update_columns = [
        column
        for column in row
        if column not in {"bank_question_id", "created_at"}
    ]
    assignments = ", ".join(f"{column} = ?" for column in update_columns)
    values = [row[column] for column in update_columns]
    values.append(row["bank_question_id"])
    connection.execute(
        f"UPDATE questions SET {assignments} WHERE bank_question_id = ?",
        values,
    )


def _existing_question_created_at(
    connection: sqlite3.Connection,
    bank_question_id: str,
) -> str | None:
    row = connection.execute(
        "SELECT created_at FROM questions WHERE bank_question_id = ?",
        [bank_question_id],
    ).fetchone()
    if row is None:
        return None
    return str(row[0])


def _question_row(
    *,
    candidate: dict[str, Any],
    import_id: str,
    bank_question_id: str,
    bank_image_path: str | None,
    original_image_path: str | None,
    review_current_image_path: str | None,
    image_sha256: str | None,
) -> dict[str, Any]:
    now = _now_utc()
    correct_answer = _optional_text(candidate.get("correct_answer"))
    if _is_blank(correct_answer):
        correct_answer = None

    return {
        "bank_question_id": bank_question_id,
        "import_id": import_id,
        "candidate_id": _required_text(candidate.get("candidate_id")),
        "external_id": _required_text(candidate.get("external_id")),
        "source_name": _optional_text(candidate.get("source_name")),
        "source_type": _optional_text(candidate.get("source_type")),
        "source_path": _optional_text(candidate.get("source_path")),
        "source_url": _optional_text(candidate.get("source_url")),
        "institution": _optional_text(candidate.get("institution")),
        "university": _required_text(candidate.get("university")),
        "question_number": _optional_text(candidate.get("question_number")),
        "question_year": _optional_int(candidate.get("question_year")),
        "exam_period": _optional_text(candidate.get("exam_period")),
        "course": _required_text(candidate.get("course")),
        "topic": _required_text(candidate.get("topic")),
        "subtopic": _none_if_blank(candidate.get("subtopic")),
        "difficulty": _required_text(candidate.get("difficulty")),
        "correct_answer": correct_answer,
        "has_correct_answer": 0 if correct_answer is None else 1,
        "bank_image_path": _required_text(bank_image_path),
        "original_image_path": _optional_text(original_image_path),
        "review_current_image_path": _optional_text(review_current_image_path),
        "image_sha256": _required_text(image_sha256),
        "statement": _optional_text(candidate.get("statement")),
        "alternatives_json": _json_dumps_or_none(candidate.get("alternatives")),
        "solution": _optional_text(candidate.get("solution")),
        "review_status": "approved",
        "bank_status": "active",
        "reviewed_at": _required_text(candidate.get("reviewed_at")),
        "reviewed_by": _required_text(candidate.get("reviewed_by")),
        "license_status": _optional_text(candidate.get("license_status")),
        "legal_notes": _optional_text(candidate.get("legal_notes")),
        "source_payload_json": _json_dumps(candidate),
        "created_at": now,
        "updated_at": now,
        "synced_at": now,
    }


def _finish_report(report: BankImportReport) -> BankImportReport:
    report.finished_at = _now_utc()
    _update_summary(report)

    if report.errors:
        report.status = "failed"
    elif report.summary.questions_invalid:
        report.status = "partial"
    else:
        report.status = "success"

    return report


def _finish_and_persist_report(
    report: BankImportReport,
    *,
    data_dir: str | Path,
    db_path: str | Path,
) -> BankImportReport:
    report = _finish_report(report)
    persistence_errors = _persist_import_report(
        report,
        data_dir=data_dir,
        db_path=db_path,
    )
    if persistence_errors:
        report.errors.extend(persistence_errors)
        report = _finish_report(report)
        _rewrite_import_report_if_possible(
            report,
            data_dir=data_dir,
        )
    return report


def _update_summary(report: BankImportReport) -> None:
    summary = BankImportSummary(questions_seen=report.summary.questions_seen)
    for result in report.question_results:
        if result.result == "imported":
            summary.questions_imported += 1
        elif result.result == "updated":
            summary.questions_updated += 1
        elif result.result == "skipped":
            summary.questions_skipped += 1
        elif result.result == "invalid":
            summary.questions_invalid += 1
        elif result.result == "deactivated":
            summary.questions_deactivated += 1

    summary.errors_total = len(report.errors) + sum(
        len(result.errors) for result in report.question_results
    )
    summary.warnings_total = len(report.warnings) + sum(
        len(result.warnings) for result in report.question_results
    )
    report.summary = summary


def _persist_import_report(
    report: BankImportReport,
    *,
    data_dir: str | Path,
    db_path: str | Path,
) -> list[BankMessage]:
    errors: list[BankMessage] = []
    report_path = _report_path(data_dir, report)

    try:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        _write_json(report_path, report.to_dict())
    except OSError as exc:
        errors.append(
            _error(
                "bank_import_report_write_failed",
                f"bank import report could not be written: {exc}",
                "report_path",
            )
        )
        return errors

    try:
        with closing(sqlite3.connect(Path(db_path))) as connection:
            _insert_bank_import(connection, report, report_path)
            connection.commit()
    except sqlite3.Error as exc:
        errors.append(
            _error(
                "bank_import_record_failed",
                f"bank import row could not be recorded: {exc}",
                "bank_imports",
            )
        )

    return errors


def _rewrite_import_report_if_possible(
    report: BankImportReport,
    *,
    data_dir: str | Path,
) -> None:
    try:
        _write_json(_report_path(data_dir, report), report.to_dict())
    except OSError:
        return


def _insert_bank_import(
    connection: sqlite3.Connection,
    report: BankImportReport,
    report_path: Path,
) -> None:
    summary = report.summary
    connection.execute(
        """
        INSERT INTO bank_imports (
            bank_import_id,
            import_id,
            reviewed_candidates_path,
            started_at,
            finished_at,
            status,
            questions_seen,
            questions_imported,
            questions_updated,
            questions_skipped,
            questions_invalid,
            questions_deactivated,
            errors_total,
            warnings_total,
            report_path
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            _required_text(report.bank_import_id),
            _required_text(report.import_id),
            _required_text(report.reviewed_candidates_path),
            _required_text(report.started_at),
            _optional_text(report.finished_at),
            _required_text(report.status),
            summary.questions_seen,
            summary.questions_imported,
            summary.questions_updated,
            summary.questions_skipped,
            summary.questions_invalid,
            summary.questions_deactivated,
            summary.errors_total,
            summary.warnings_total,
            str(report_path),
        ],
    )


def _write_json(path: Path, payload: Any) -> None:
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=True, indent=2, sort_keys=True)
        handle.write("\n")


def _report_path(data_dir: str | Path, report: BankImportReport) -> Path:
    return (
        Path(data_dir)
        / "approved"
        / "imports"
        / f"{_safe_filename(report.bank_import_id)}.json"
    )


def _safe_filename(value: Any) -> str:
    name = _optional_text(value) or "bank_import_report"
    name = Path(name).name.strip().lstrip(".")
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    name = name.strip("._-")
    return name or "bank_import_report"


def _resolve_db_path(data_dir: str | Path, db_path: str | Path) -> Path:
    if str(db_path) == DEFAULT_BANK_DB_PATH:
        return Path(data_dir) / "approved" / "question_bank.sqlite"
    return Path(db_path)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m admilab.bank.bank_importer",
        description="Sync one reviewed import into the approved question bank.",
    )
    parser.add_argument("import_id")
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--taxonomy-path", default="taxonomy/uni.yaml")
    parser.add_argument("--db-path", default=DEFAULT_BANK_DB_PATH)
    return parser


def _print_cli_summary(
    report: BankImportReport,
    *,
    data_dir: str | Path,
) -> None:
    summary = report.summary
    print(f"status: {report.status}")
    print(f"bank_import_id: {report.bank_import_id}")
    print(f"db_path: {report.db_path}")
    print(f"report_path: {_report_path(data_dir, report)}")
    print(f"seen: {summary.questions_seen}")
    print(f"imported: {summary.questions_imported}")
    print(f"updated: {summary.questions_updated}")
    print(f"skipped: {summary.questions_skipped}")
    print(f"invalid: {summary.questions_invalid}")
    print(f"deactivated: {summary.questions_deactivated}")
    print(f"errors: {summary.errors_total}")
    print(f"warnings: {summary.warnings_total}")
    for error in report.errors:
        print(f"error[{error.code}]: {error.message}")
    for warning in report.warnings:
        print(f"warning[{warning.code}]: {warning.message}")
    for result in report.question_results:
        for error in result.errors:
            print(
                "question_error"
                f"[{result.external_id}]"
                f"[{error.code}]: {error.message}"
            )
        for warning in result.warnings:
            print(
                "question_warning"
                f"[{result.external_id}]"
                f"[{warning.code}]: {warning.message}"
            )


def _bank_import_id(import_id: str, started_at: str) -> str:
    compact = (
        started_at.replace("+00:00", "Z")
        .replace("-", "")
        .replace(":", "")
        .replace(".", "")
    )
    return f"{import_id}_{compact}"


def _bank_question_id(import_id: str, candidate_id: Any) -> str:
    return f"{import_id}:{_required_text(candidate_id)}"


def _json_dumps(value: Any) -> str:
    return json.dumps(value, ensure_ascii=True, sort_keys=True)


def _json_dumps_or_none(value: Any) -> str | None:
    if value is None:
        return None
    return _json_dumps(value)


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def _none_if_blank(value: Any) -> str | None:
    text = _optional_text(value)
    if _is_blank(text):
        return None
    return str(text)


def _required_text(value: Any) -> str:
    text = _optional_text(value)
    if _is_blank(text):
        raise ValueError("required text value is missing")
    return str(text)


def _optional_int(value: Any) -> int | None:
    if value is None or _is_blank(value):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _error(code: str, message: str, field: str) -> BankMessage:
    return BankMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "main",
    "sync_reviewed_import_to_bank",
]


if __name__ == "__main__":
    raise SystemExit(main())
