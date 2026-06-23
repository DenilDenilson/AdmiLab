"""Orchestrator for importing ChatGPT-prepared question packages."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4
import zipfile

from .image_validator import read_image_bytes_from_zip, validate_image_in_zip
from .questions_schema import (
    REQUIRED_ROOT_FIELDS,
    parse_questions_json,
    validate_document,
    validate_question_entry,
)
from .report import (
    CandidateRecord,
    ImportReport,
    ImportSummary,
    QuestionImportResult,
    ValidationMessage,
)
from .storage import (
    copy_extracted_root_files,
    copy_import_package,
    create_candidate_record,
    write_candidate_image,
    write_candidates_json,
    write_import_report,
)
from .taxonomy_validator import (
    load_taxonomy,
    validate_question_taxonomy,
)
from .zip_safety import list_safe_zip_entries


def import_chatgpt_package(
    zip_path: str | Path,
    *,
    data_dir: str | Path = "data",
    taxonomy_path: str | Path | None = "taxonomy/uni.yaml",
    import_id: str | None = None,
) -> ImportReport:
    """Import a ChatGPT package ZIP into pending candidate artifacts."""

    active_import_id = import_id or uuid4().hex
    zip_file = Path(zip_path)
    report = ImportReport(
        import_id=active_import_id,
        started_at=_utc_now(),
        package_filename=zip_file.name,
        package_sha256=_sha256_file(zip_file),
        status="failed",
    )

    candidates: list[CandidateRecord] = []
    package_is_readable = _validate_zip_package(zip_file, report)

    if package_is_readable:
        copy_import_package(zip_file, data_dir, active_import_id)

    if package_is_readable and not report.package_errors:
        _process_safe_package(
            zip_file,
            data_dir,
            active_import_id,
            taxonomy_path,
            report,
            candidates,
        )

    report.finished_at = _utc_now()
    _finalize_report(report)
    write_import_report(data_dir, active_import_id, report)
    return report


def _process_safe_package(
    zip_path: Path,
    data_dir: str | Path,
    import_id: str,
    taxonomy_path: str | Path | None,
    report: ImportReport,
    candidates: list[CandidateRecord],
) -> None:
    safe_entries = list_safe_zip_entries(zip_path)
    safe_file_names = set(safe_entries.file_names())
    if "questions.json" not in safe_file_names:
        report.package_errors.append(
            _package_error(
                "questions_json_missing",
                "questions.json is required at the ZIP root",
                "questions.json",
            )
        )
        return

    copy_extracted_root_files(zip_path, data_dir, import_id)
    questions_bytes = _read_zip_member(zip_path, "questions.json")
    parse_result = parse_questions_json(questions_bytes)
    if parse_result.payload is None:
        report.package_errors.extend(parse_result.errors)
        return

    payload = parse_result.payload
    base_errors = _validate_payload_base(payload)
    if base_errors:
        report.package_errors.extend(base_errors)
        return

    document = payload["document"]
    questions = payload["questions"]
    taxonomy_result = load_taxonomy(taxonomy_path)
    report.package_warnings.extend(taxonomy_result.warnings)

    seen_external_ids: set[str] = set()
    for index, question in enumerate(questions):
        question_result, candidate, image_bytes = _process_question(
            zip_path,
            data_dir,
            import_id,
            document,
            question,
            index,
            seen_external_ids,
            taxonomy_result.taxonomy,
        )
        report.question_results.append(question_result)
        if candidate is not None and image_bytes is not None:
            candidates.append(candidate)

    write_candidates_json(data_dir, import_id, candidates)


def _process_question(
    zip_path: Path,
    data_dir: str | Path,
    import_id: str,
    document: dict[str, Any],
    question: Any,
    index: int,
    seen_external_ids: set[str],
    taxonomy: dict[str, Any] | None,
) -> tuple[QuestionImportResult, CandidateRecord | None, bytes | None]:
    errors, warnings = validate_question_entry(question, index, seen_external_ids)
    external_id = question.get("external_id") if isinstance(question, dict) else None
    question_number = (
        question.get("question_number") if isinstance(question, dict) else None
    )
    image_filename = question.get("image_filename") if isinstance(question, dict) else None

    if not isinstance(question, dict):
        return (
            QuestionImportResult(
                external_id=None,
                question_number=None,
                image_filename=None,
                status="invalid",
                errors=errors,
                warnings=warnings,
            ),
            None,
            None,
        )

    if not errors:
        image_result = validate_image_in_zip(zip_path, image_filename)
        errors.extend(image_result.errors)
        warnings.extend(image_result.warnings)
    else:
        image_result = None

    image_bytes: bytes | None = None
    if not errors and image_result is not None:
        image_bytes, image_errors = read_image_bytes_from_zip(zip_path, image_filename)
        errors.extend(image_errors)

    taxonomy_result = validate_question_taxonomy(question, taxonomy)
    if taxonomy_result.warnings:
        warnings.extend(taxonomy_result.warnings)

    if errors:
        return (
            QuestionImportResult(
                external_id=external_id,
                question_number=question_number,
                image_filename=image_filename,
                status="invalid",
                errors=errors,
                warnings=warnings,
            ),
            None,
            None,
        )

    image_path = write_candidate_image(
        data_dir,
        import_id,
        image_result.image_sha256 or "",
        image_filename,
        image_bytes or b"",
    )
    candidate = create_candidate_record(
        import_id=import_id,
        document=document,
        question=question,
        image_path=image_path,
        image_sha256=image_result.image_sha256,
        validation_warnings=warnings,
        flags=taxonomy_result.flags,
        created_at=_utc_now(),
        updated_at=_utc_now(),
    )
    return (
        QuestionImportResult(
            external_id=external_id,
            question_number=question_number,
            image_filename=image_filename,
            status="imported",
            candidate_id=candidate.candidate_id,
            warnings=list(candidate.validation_warnings),
        ),
        candidate,
        image_bytes,
    )


def _validate_zip_package(zip_path: Path, report: ImportReport) -> bool:
    safe_entries = list_safe_zip_entries(zip_path)
    if safe_entries.errors:
        report.package_errors.extend(safe_entries.errors)
        return False
    return True


def _validate_payload_base(payload: Any) -> list[ValidationMessage]:
    if not isinstance(payload, dict):
        return [
            _package_error(
                "questions_json_not_object",
                "questions.json must contain a JSON object",
                "questions.json",
            )
        ]

    errors: list[ValidationMessage] = []
    for field_name in REQUIRED_ROOT_FIELDS:
        if field_name not in payload:
            errors.append(
                _package_error(
                    f"{field_name}_missing",
                    f"{field_name} is required",
                    field_name,
                )
            )

    errors.extend(validate_document(payload.get("document")))

    questions = payload.get("questions")
    if not isinstance(questions, list):
        errors.append(
            _package_error(
                "questions_not_list",
                "questions must be a non-empty list",
                "questions",
            )
        )
    elif not questions:
        errors.append(
            _package_error(
                "questions_empty",
                "questions must be a non-empty list",
                "questions",
            )
        )

    return errors


def _finalize_report(report: ImportReport) -> None:
    question_results = report.question_results
    questions_imported = sum(1 for result in question_results if result.status == "imported")
    questions_invalid = sum(1 for result in question_results if result.status == "invalid")
    questions_skipped = sum(1 for result in question_results if result.status == "skipped")
    question_errors = sum(len(result.errors) for result in question_results)
    question_warnings = sum(len(result.warnings) for result in question_results)

    report.summary = ImportSummary(
        questions_total=len(question_results),
        questions_imported=questions_imported,
        questions_invalid=questions_invalid,
        questions_skipped=questions_skipped,
        errors_total=len(report.package_errors) + question_errors,
        warnings_total=len(report.package_warnings) + question_warnings,
    )

    if report.package_errors or (questions_invalid and not questions_imported):
        report.status = "failed"
    elif questions_invalid or questions_skipped:
        report.status = "partial"
    else:
        report.status = "success"


def _read_zip_member(zip_path: Path, member_name: str) -> bytes:
    with zipfile.ZipFile(zip_path) as archive:
        return archive.read(member_name)


def _sha256_file(path: Path) -> str | None:
    try:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


def _package_error(code: str, message: str, field: str) -> ValidationMessage:
    return ValidationMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


__all__ = ["import_chatgpt_package"]
