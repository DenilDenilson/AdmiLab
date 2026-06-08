"""Orchestrator for local exam PDF generation."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from admilab.bank import DEFAULT_BANK_DB_PATH

from .answer_key_pdf import build_public_answer_key_pdf
from .availability import calculate_dynamic_exam_availability
from .image_validator import validate_selected_question_images
from .manifest import write_exam_manifest
from .models import (
    ExamGenerationReport,
    ExamGenerationRequest,
    ExamManifest,
    ExamMessage,
    SelectedQuestion,
)
from .output import DEFAULT_EXAM_OUTPUT_DIR, prepare_exam_output
from .pdf_content import (
    DEFAULT_PDF_CONTENT_DIR,
    PDF_COVER_MESSAGE_FILENAME,
    PDF_MOTIVATIONAL_PHRASES_FILENAME,
    load_pdf_cover_message,
    load_pdf_motivational_phrases,
    select_motivational_phrase,
)
from .pdf_filenames import build_public_pdf_filenames
from .pdf_layout import LAYOUT_VERSION
from .public_pdf_builder import build_public_exam_pdf
from .quota_selector import select_dynamic_exam_questions
from .request_validator import (
    DEFAULT_MAX_QUESTIONS_PER_EXAM,
    validate_exam_generation_request,
)
from .selector import list_exam_candidate_questions, select_exam_questions


_PUBLIC_REQUEST_EXTRA_FIELDS = (
    "content_dir",
    "exam_type",
    "exam_label",
    "topic_summary",
    "courses",
    "topics",
    "course_quotas",
    "topic_selections",
    "total_quota",
    "total_questions",
    "profile_mode",
    "exam_profile_version",
    "version",
)


def main(argv: list[str] | None = None) -> int:
    """Run the local exam PDF generation CLI."""

    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    report = generate_exam_pdf(
        _request_from_args(args),
        db_path=args.db_path,
        output_dir=args.output_dir,
    )
    _print_cli_summary(report)
    return 0 if report.status == "success" else 1


def generate_exam_pdf(
    request: ExamGenerationRequest | dict[str, Any],
    *,
    db_path: str | Path = DEFAULT_BANK_DB_PATH,
    output_dir: str | Path | None = None,
    generation_id: str | None = None,
    max_questions_per_exam: int = DEFAULT_MAX_QUESTIONS_PER_EXAM,
) -> ExamGenerationReport:
    """Generate one local exam PDF and its internal manifest."""

    started_at = _utc_now()
    report = ExamGenerationReport(started_at=started_at, status="failed")
    raw_request_payload = _raw_request_payload(request)

    validation = validate_exam_generation_request(
        request,
        max_questions_per_exam=max_questions_per_exam,
    )
    report.warnings.extend(validation.warnings)
    if not validation.ok or validation.request is None:
        report.errors.extend(validation.errors)
        report.finished_at = _utc_now()
        return report

    normalized_request = validation.request
    report.request = normalized_request
    public_request_payload = _public_request_payload(
        raw_request_payload=raw_request_payload,
        normalized_request=normalized_request,
    )

    output = prepare_exam_output(
        output_dir=_resolve_output_dir(normalized_request, output_dir),
        generation_id=generation_id,
    )
    report.warnings.extend(output.warnings)
    report.errors.extend(output.errors)
    report.generation_id = output.generation_id
    report.output_pdf_path = output.output_pdf_path
    report.manifest_path = output.manifest_path
    if not output.ok:
        report.finished_at = _utc_now()
        return report

    selected_questions: list[SelectedQuestion] = []

    if not Path(db_path).is_file():
        report.errors.append(
            _error(
                "question_bank_not_found",
                f"question bank database does not exist: {db_path}",
                "db_path",
            )
        )
        return _finish_and_write_manifest(report, normalized_request, selected_questions)

    try:
        candidate_questions = list_exam_candidate_questions(
            normalized_request,
            db_path=db_path,
        )
    except Exception as exc:
        report.errors.append(
            _error(
                "question_bank_query_failed",
                f"question bank could not be queried: {exc}",
                "db_path",
            )
        )
        return _finish_and_write_manifest(report, normalized_request, selected_questions)

    selection = select_exam_questions(
        candidate_questions,
        normalized_request.question_count,
        random_seed=normalized_request.random_seed,
    )
    report.warnings.extend(selection.warnings)
    report.question_count_available = selection.question_count_available
    if not selection.ok:
        report.errors.extend(selection.errors)
        return _finish_and_write_manifest(
            report,
            normalized_request,
            selection.selected_questions,
        )

    selected_questions = selection.selected_questions
    report.question_count_selected = len(selected_questions)

    image_validation = validate_selected_question_images(selected_questions)
    report.warnings.extend(image_validation.warnings)
    if not image_validation.ok:
        report.errors.extend(image_validation.errors)
        return _finish_and_write_manifest(report, normalized_request, selected_questions)

    public_pdf_metadata = _public_pdf_metadata(
        request=public_request_payload,
        generation_id=str(report.generation_id),
        generated_at=started_at,
        generation_dir=_generation_dir_from_output(output),
        random_seed=normalized_request.random_seed,
    )
    _apply_public_pdf_metadata(report, public_pdf_metadata)
    _extend_unique_messages(report.warnings, public_pdf_metadata["warnings"])

    pdf_result = build_public_exam_pdf(
        output_pdf_path=str(public_pdf_metadata["main_pdf_path"]),
        generation_id=str(report.generation_id),
        selected_questions=selected_questions,
        generated_at=started_at,
        request=public_request_payload,
        content_dir=public_pdf_metadata["content_dir"],
    )
    _extend_unique_messages(report.warnings, pdf_result.warnings)
    if not pdf_result.ok:
        report.errors.extend(pdf_result.errors)
        return _finish_and_write_manifest(
            report,
            normalized_request,
            selected_questions,
        )

    answer_key_result = build_public_answer_key_pdf(
        output_pdf_path=str(public_pdf_metadata["answer_key_pdf_path"]),
        generation_id=str(report.generation_id),
        selected_questions=selected_questions,
        generated_at=started_at,
        request=public_request_payload,
    )
    _extend_unique_messages(report.warnings, answer_key_result.warnings)
    if not answer_key_result.ok:
        report.errors.extend(answer_key_result.errors)
        return _finish_and_write_manifest(
            report,
            normalized_request,
            selected_questions,
        )

    report.status = "success"
    report.output_pdf_path = pdf_result.output_pdf_path
    report.main_pdf_path = pdf_result.output_pdf_path
    report.answer_key_pdf_path = answer_key_result.output_pdf_path
    report.question_count_selected = len(selected_questions)
    return _finish_and_write_manifest(report, normalized_request, selected_questions)


def generate_dynamic_exam_pdf(
    request: Any,
    *,
    db_path: str | Path = DEFAULT_BANK_DB_PATH,
    output_dir: str | Path | None = None,
    generation_id: str | None = None,
) -> ExamGenerationReport:
    """Generate one dynamic exam PDF and its internal manifest."""

    started_at = _utc_now()
    report = ExamGenerationReport(started_at=started_at, status="failed")

    request_payload, request_errors = _dynamic_request_payload(request)
    normalized_request = request_payload or {}
    report.request = normalized_request
    report.errors.extend(request_errors)

    output = prepare_exam_output(
        output_dir=_resolve_dynamic_output_dir(normalized_request, output_dir),
        generation_id=generation_id,
    )
    report.warnings.extend(output.warnings)
    report.errors.extend(output.errors)
    report.generation_id = output.generation_id
    report.output_pdf_path = output.output_pdf_path
    report.manifest_path = output.manifest_path
    if not output.ok:
        report.finished_at = _utc_now()
        return report

    availability_snapshot = _availability_failure_snapshot(report.errors)
    if request_errors:
        return _finish_and_write_dynamic_manifest(
            report,
            normalized_request,
            [],
            availability_snapshot,
        )

    if not Path(db_path).is_file():
        db_error = _error(
            "question_bank_not_found",
            f"question bank database does not exist: {db_path}",
            "db_path",
        )
        report.errors.append(db_error)
        availability_snapshot = _availability_failure_snapshot([db_error])
        return _finish_and_write_dynamic_manifest(
            report,
            normalized_request,
            [],
            availability_snapshot,
        )

    try:
        availability_snapshot = _json_ready(
            calculate_dynamic_exam_availability(
                normalized_request,
                db_path=db_path,
            )
        )
    except Exception as exc:
        availability_error = _error(
            "dynamic_availability_failed",
            f"dynamic exam availability could not be calculated: {exc}",
            "availability",
        )
        report.errors.append(availability_error)
        availability_snapshot = _availability_failure_snapshot([availability_error])
        return _finish_and_write_dynamic_manifest(
            report,
            _enrich_dynamic_request(normalized_request, availability_snapshot),
            [],
            availability_snapshot,
        )

    if not isinstance(availability_snapshot, dict):
        availability_error = _error(
            "dynamic_availability_invalid",
            "dynamic exam availability must return a mapping",
            "availability",
        )
        report.errors.append(availability_error)
        availability_snapshot = _availability_failure_snapshot([availability_error])
        return _finish_and_write_dynamic_manifest(
            report,
            _enrich_dynamic_request(normalized_request, availability_snapshot),
            [],
            availability_snapshot,
        )

    report.question_count_available = _int_value(
        availability_snapshot.get("total_available")
    )
    report.warnings.extend(
        _messages_from_payload(availability_snapshot.get("warnings"), "warning")
    )
    availability_errors = _messages_from_payload(
        availability_snapshot.get("errors"),
        "error",
    )
    report.errors.extend(availability_errors)

    enriched_request = _enrich_dynamic_request(
        normalized_request,
        availability_snapshot,
    )
    report.request = enriched_request

    if availability_errors or not bool(availability_snapshot.get("can_generate")):
        if not availability_errors:
            report.errors.append(
                _error(
                    "dynamic_availability_unavailable",
                    "dynamic exam availability indicates the exam cannot be generated",
                    "availability.can_generate",
                )
            )
        report.question_count_selected = 0
        return _finish_and_write_dynamic_manifest(
            report,
            enriched_request,
            [],
            availability_snapshot,
        )

    selection = select_dynamic_exam_questions(
        enriched_request,
        db_path=db_path,
    )
    report.warnings.extend(selection.warnings)
    if not selection.ok:
        report.errors.extend(selection.errors)
        report.question_count_selected = 0
        return _finish_and_write_dynamic_manifest(
            report,
            enriched_request,
            selection.selected_questions,
            availability_snapshot,
        )

    selected_questions = selection.selected_questions
    report.question_count_selected = len(selected_questions)

    image_validation = validate_selected_question_images(selected_questions)
    report.warnings.extend(image_validation.warnings)
    if not image_validation.ok:
        report.errors.extend(image_validation.errors)
        return _finish_and_write_dynamic_manifest(
            report,
            enriched_request,
            selected_questions,
            availability_snapshot,
        )

    public_pdf_metadata = _public_pdf_metadata(
        request=enriched_request,
        generation_id=str(report.generation_id),
        generated_at=started_at,
        generation_dir=_generation_dir_from_output(output),
        random_seed=_optional_int(enriched_request.get("random_seed")),
    )
    _apply_public_pdf_metadata(report, public_pdf_metadata)
    _extend_unique_messages(report.warnings, public_pdf_metadata["warnings"])

    pdf_result = build_public_exam_pdf(
        output_pdf_path=str(public_pdf_metadata["main_pdf_path"]),
        generation_id=str(report.generation_id),
        selected_questions=selected_questions,
        generated_at=started_at,
        request=enriched_request,
        content_dir=public_pdf_metadata["content_dir"],
    )
    _extend_unique_messages(report.warnings, pdf_result.warnings)
    if not pdf_result.ok:
        report.errors.extend(pdf_result.errors)
        return _finish_and_write_dynamic_manifest(
            report,
            enriched_request,
            selected_questions,
            availability_snapshot,
        )

    answer_key_result = build_public_answer_key_pdf(
        output_pdf_path=str(public_pdf_metadata["answer_key_pdf_path"]),
        generation_id=str(report.generation_id),
        selected_questions=selected_questions,
        generated_at=started_at,
        request=enriched_request,
    )
    _extend_unique_messages(report.warnings, answer_key_result.warnings)
    if not answer_key_result.ok:
        report.errors.extend(answer_key_result.errors)
        return _finish_and_write_dynamic_manifest(
            report,
            enriched_request,
            selected_questions,
            availability_snapshot,
        )

    report.status = "success"
    report.output_pdf_path = pdf_result.output_pdf_path
    report.main_pdf_path = pdf_result.output_pdf_path
    report.answer_key_pdf_path = answer_key_result.output_pdf_path
    report.question_count_selected = len(selected_questions)
    return _finish_and_write_dynamic_manifest(
        report,
        enriched_request,
        selected_questions,
        availability_snapshot,
    )


def _finish_and_write_manifest(
    report: ExamGenerationReport,
    request: ExamGenerationRequest,
    selected_questions: list[SelectedQuestion],
) -> ExamGenerationReport:
    if report.status != "success":
        report.status = "failed"
    report.finished_at = _utc_now()

    if report.manifest_path is None:
        return report

    manifest = _manifest_from_report(report, request, selected_questions)
    manifest_result = write_exam_manifest(manifest, manifest_path=report.manifest_path)
    report.warnings.extend(manifest_result.warnings)
    if not manifest_result.ok:
        report.errors.extend(manifest_result.errors)
        report.status = "failed"
    return report


def _finish_and_write_dynamic_manifest(
    report: ExamGenerationReport,
    request: dict[str, Any],
    selected_questions: list[SelectedQuestion],
    availability_snapshot: dict[str, Any],
) -> ExamGenerationReport:
    if report.status != "success":
        report.status = "failed"
    report.finished_at = _utc_now()

    if report.manifest_path is None:
        return report

    manifest = _dynamic_manifest_from_report(
        report,
        request,
        selected_questions,
        availability_snapshot,
    )
    manifest_result = write_exam_manifest(manifest, manifest_path=report.manifest_path)
    report.warnings.extend(manifest_result.warnings)
    if not manifest_result.ok:
        report.errors.extend(manifest_result.errors)
        report.status = "failed"
    return report


def _manifest_from_report(
    report: ExamGenerationReport,
    request: ExamGenerationRequest,
    selected_questions: list[SelectedQuestion],
) -> ExamManifest:
    return ExamManifest(
        generation_id=str(report.generation_id),
        created_at=report.started_at,
        started_at=report.started_at,
        finished_at=report.finished_at,
        status=report.status or "failed",
        request=request,
        filters=request.to_filters(),
        random_seed=request.random_seed,
        question_count_requested=request.question_count,
        question_count_available=report.question_count_available,
        question_count_selected=report.question_count_selected,
        include_answer_key=request.include_answer_key,
        watermark_text=request.watermark_text,
        alias=request.alias,
        output_pdf_path=report.output_pdf_path,
        main_pdf_path=report.main_pdf_path,
        answer_key_pdf_path=report.answer_key_pdf_path,
        main_pdf_public_filename=report.main_pdf_public_filename,
        answer_key_pdf_public_filename=report.answer_key_pdf_public_filename,
        cover_message_source=report.cover_message_source,
        motivational_phrase_source=report.motivational_phrase_source,
        motivational_phrase_selected=report.motivational_phrase_selected,
        layout_version=report.layout_version,
        manifest_path=report.manifest_path,
        selected_questions=selected_questions,
        warnings=list(report.warnings),
        errors=list(report.errors),
    )


def _dynamic_manifest_from_report(
    report: ExamGenerationReport,
    request: dict[str, Any],
    selected_questions: list[SelectedQuestion],
    availability_snapshot: dict[str, Any],
) -> ExamManifest:
    return ExamManifest(
        generation_id=str(report.generation_id),
        created_at=report.started_at,
        started_at=report.started_at,
        finished_at=report.finished_at,
        status=report.status or "failed",
        request=request,
        filters=None,
        random_seed=request.get("random_seed"),
        question_count_requested=_requested_question_count(request),
        question_count_available=report.question_count_available,
        question_count_selected=report.question_count_selected,
        include_answer_key=_bool_value(request.get("include_answer_key")),
        watermark_text=_optional_text(request.get("watermark_text")),
        alias=_optional_text(request.get("alias")),
        output_pdf_path=report.output_pdf_path,
        main_pdf_path=report.main_pdf_path,
        answer_key_pdf_path=report.answer_key_pdf_path,
        main_pdf_public_filename=report.main_pdf_public_filename,
        answer_key_pdf_public_filename=report.answer_key_pdf_public_filename,
        cover_message_source=report.cover_message_source,
        motivational_phrase_source=report.motivational_phrase_source,
        motivational_phrase_selected=report.motivational_phrase_selected,
        layout_version=report.layout_version,
        manifest_path=report.manifest_path,
        exam_profile_version=request.get(
            "exam_profile_version",
            request.get("version"),
        ),
        exam_type=_optional_text(request.get("exam_type")),
        profile_mode=_optional_text(request.get("profile_mode")),
        course_quotas=request.get("course_quotas"),
        topic_selections=request.get("topic_selections"),
        availability_snapshot=availability_snapshot,
        selected_questions=selected_questions,
        warnings=list(report.warnings),
        errors=list(report.errors),
    )


def _raw_request_payload(request: Any) -> dict[str, Any]:
    if isinstance(request, dict):
        return _json_ready({str(key): value for key, value in request.items()})
    if hasattr(request, "to_dict"):
        payload = request.to_dict()
        if isinstance(payload, dict):
            return _json_ready({str(key): value for key, value in payload.items()})
    return {}


def _public_request_payload(
    *,
    raw_request_payload: dict[str, Any],
    normalized_request: ExamGenerationRequest,
) -> dict[str, Any]:
    payload = normalized_request.to_dict()
    for field_name in _PUBLIC_REQUEST_EXTRA_FIELDS:
        if field_name in raw_request_payload:
            payload[field_name] = _json_ready(raw_request_payload[field_name])
    return payload


def _public_pdf_metadata(
    *,
    request: dict[str, Any],
    generation_id: str,
    generated_at: str,
    generation_dir: Path,
    random_seed: int | None,
) -> dict[str, Any]:
    content_dir = _public_content_dir(request)
    filenames = build_public_pdf_filenames(
        university_label=_public_university_label(request.get("university")),
        exam_label=_public_exam_label(request),
        generated_at=generated_at,
        generation_id=generation_id,
    )
    main_pdf_filename = str(filenames["main_pdf_filename"])
    answer_key_pdf_filename = str(filenames["answer_key_pdf_filename"])
    content_path = Path(content_dir)
    cover_message_path = content_path / PDF_COVER_MESSAGE_FILENAME
    motivational_phrases_path = content_path / PDF_MOTIVATIONAL_PHRASES_FILENAME

    warnings: list[ExamMessage] = []
    cover_message = load_pdf_cover_message(content_dir=content_dir)
    warnings.extend(cover_message.warnings)
    motivational_phrases = load_pdf_motivational_phrases(content_dir=content_dir)
    warnings.extend(motivational_phrases.warnings)
    selected_phrase = select_motivational_phrase(
        motivational_phrases.phrases,
        generation_id=generation_id,
        random_seed=random_seed,
    )

    return {
        "main_pdf_path": generation_dir / main_pdf_filename,
        "answer_key_pdf_path": generation_dir / answer_key_pdf_filename,
        "main_pdf_public_filename": main_pdf_filename,
        "answer_key_pdf_public_filename": answer_key_pdf_filename,
        "cover_message_source": str(cover_message_path),
        "motivational_phrase_source": str(motivational_phrases_path),
        "motivational_phrase_selected": selected_phrase.phrase,
        "layout_version": LAYOUT_VERSION,
        "content_dir": content_dir,
        "warnings": warnings,
    }


def _apply_public_pdf_metadata(
    report: ExamGenerationReport,
    metadata: dict[str, Any],
) -> None:
    main_pdf_path = str(metadata["main_pdf_path"])
    report.output_pdf_path = main_pdf_path
    report.main_pdf_path = main_pdf_path
    report.answer_key_pdf_path = str(metadata["answer_key_pdf_path"])
    report.main_pdf_public_filename = str(metadata["main_pdf_public_filename"])
    report.answer_key_pdf_public_filename = str(
        metadata["answer_key_pdf_public_filename"]
    )
    report.cover_message_source = str(metadata["cover_message_source"])
    report.motivational_phrase_source = str(metadata["motivational_phrase_source"])
    report.motivational_phrase_selected = _optional_text(
        metadata.get("motivational_phrase_selected")
    )
    report.layout_version = str(metadata["layout_version"])


def _generation_dir_from_output(output: Any) -> Path:
    generation_dir = _optional_text(getattr(output, "generation_dir", None))
    if generation_dir is not None:
        return Path(generation_dir)

    output_pdf_path = _optional_text(getattr(output, "output_pdf_path", None))
    if output_pdf_path is not None:
        return Path(output_pdf_path).parent

    manifest_path = _optional_text(getattr(output, "manifest_path", None))
    if manifest_path is not None:
        return Path(manifest_path).parent

    generation_id = _optional_text(getattr(output, "generation_id", None)) or "exam"
    return Path(DEFAULT_EXAM_OUTPUT_DIR) / generation_id


def _public_content_dir(request: dict[str, Any]) -> str | Path:
    return _optional_text(request.get("content_dir")) or DEFAULT_PDF_CONTENT_DIR


def _public_university_label(value: Any) -> str:
    text = _joined_text(value)
    if text is None:
        return "Universidad"
    if text.isalpha() and len(text) <= 5:
        return text.upper()
    return _human_filename_label(text) or "Universidad"


def _public_exam_label(request: dict[str, Any]) -> str:
    for field_name in ("exam_type", "exam_label", "course", "topic"):
        text = _joined_text(request.get(field_name))
        if text is not None:
            return _human_filename_label(text) or "Simulacro"
    return "Simulacro"


def _joined_text(value: Any) -> str | None:
    if isinstance(value, (list, tuple, set)):
        values = [
            text
            for item in value
            if (text := _optional_text(item)) is not None
        ]
        return " ".join(values) if values else None
    if isinstance(value, dict):
        return None
    return _optional_text(value)


def _human_filename_label(value: str) -> str | None:
    text = _optional_text(value)
    if text is None:
        return None
    normalized = text.replace("_", " ").replace("-", " ")
    normalized = " ".join(normalized.split())
    if not normalized:
        return None
    if normalized.islower() or normalized != text:
        return normalized.title()
    return normalized


def _extend_unique_messages(
    messages: list[ExamMessage],
    additions: list[ExamMessage],
) -> None:
    seen = {_message_key(message) for message in messages}
    for message in additions:
        key = _message_key(message)
        if key in seen:
            continue
        messages.append(message)
        seen.add(key)


def _message_key(message: ExamMessage) -> tuple[str, str, str, str | None]:
    return (message.severity, message.code, message.message, message.field)


def _resolve_output_dir(
    request: ExamGenerationRequest,
    output_dir: str | Path | None,
) -> str | Path:
    if request.output_dir:
        return request.output_dir
    if output_dir is not None:
        return output_dir
    return DEFAULT_EXAM_OUTPUT_DIR


def _resolve_dynamic_output_dir(
    request: dict[str, Any],
    output_dir: str | Path | None,
) -> str | Path:
    request_output_dir = request.get("output_dir")
    if request_output_dir:
        return str(request_output_dir)
    if output_dir is not None:
        return output_dir
    return DEFAULT_EXAM_OUTPUT_DIR


def _dynamic_request_payload(
    request: Any,
) -> tuple[dict[str, Any] | None, list[ExamMessage]]:
    if hasattr(request, "to_dict"):
        request = request.to_dict()
    if not isinstance(request, dict):
        return None, [
            _error(
                "dynamic_request_invalid",
                "dynamic exam request must be a mapping or expose to_dict()",
                "request",
            )
        ]
    return _json_ready({str(key): value for key, value in request.items()}), []


def _enrich_dynamic_request(
    request: dict[str, Any],
    availability_snapshot: dict[str, Any],
) -> dict[str, Any]:
    enriched = _json_ready(request)
    enriched["availability_snapshot"] = _json_ready(availability_snapshot)
    return enriched


def _availability_failure_snapshot(
    errors: list[ExamMessage],
    warnings: list[ExamMessage] | None = None,
) -> dict[str, Any]:
    return {
        "can_generate": False,
        "total_required": 0,
        "total_available": 0,
        "courses": [],
        "errors": [error.to_dict() for error in errors],
        "warnings": [warning.to_dict() for warning in warnings or []],
    }


def _messages_from_payload(
    value: Any,
    default_severity: str,
) -> list[ExamMessage]:
    if not isinstance(value, list):
        return []

    messages: list[ExamMessage] = []
    for item in value:
        if isinstance(item, ExamMessage):
            messages.append(item)
            continue
        if not isinstance(item, dict):
            continue

        severity = str(item.get("severity") or default_severity)
        if severity not in {"error", "warning"}:
            severity = default_severity
        code = _optional_text(item.get("code")) or "dynamic_exam_message"
        message = _optional_text(item.get("message")) or code
        field = _optional_text(item.get("field"))
        messages.append(
            ExamMessage(
                severity=severity,  # type: ignore[arg-type]
                code=code,
                message=message,
                field=field,
            )
        )
    return messages


def _requested_question_count(request: dict[str, Any]) -> int:
    for field_name in ("total_questions", "total_quota", "question_count"):
        value = _positive_int(request.get(field_name))
        if value is not None:
            return value

    total = 0
    course_quotas = request.get("course_quotas")
    if isinstance(course_quotas, dict):
        for quota in course_quotas.values():
            value = _positive_int(quota)
            if value is not None:
                total += value
    elif isinstance(course_quotas, list):
        for entry in course_quotas:
            if not isinstance(entry, dict):
                continue
            value = _positive_int(entry.get("quota"))
            if value is not None:
                total += value
    return total


def _json_ready(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return _json_ready(value.to_dict())
    if isinstance(value, dict):
        return {str(key): _json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_json_ready(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    return value


def _int_value(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _optional_int(value: Any) -> int | None:
    if value is None or value == "" or isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _positive_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    if number <= 0:
        return None
    return number


def _bool_value(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y", "si", "s"}
    return bool(value)


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m admilab.exams.generator",
        description="Generate one local AdmiLab exam PDF.",
    )
    parser.add_argument("--university", required=True)
    parser.add_argument("--count", required=True, type=int, dest="question_count")
    parser.add_argument("--course")
    parser.add_argument("--topic")
    parser.add_argument("--subtopic")
    parser.add_argument("--difficulty")
    parser.add_argument("--source-name")
    parser.add_argument("--question-year", type=int)
    parser.add_argument("--exam-period")
    parser.add_argument(
        "--has-correct-answer",
        nargs="?",
        const=True,
        default=None,
        type=_parse_bool_argument,
    )
    parser.add_argument("--include-answer-key", action="store_true")
    parser.add_argument("--alias")
    parser.add_argument("--seed", type=int, dest="random_seed")
    parser.add_argument("--db-path", default=DEFAULT_BANK_DB_PATH)
    parser.add_argument("--output-dir")
    return parser


def _request_from_args(args: argparse.Namespace) -> dict[str, Any]:
    return {
        "university": args.university,
        "question_count": args.question_count,
        "course": args.course,
        "topic": args.topic,
        "subtopic": args.subtopic,
        "difficulty": args.difficulty,
        "source_name": args.source_name,
        "question_year": args.question_year,
        "exam_period": args.exam_period,
        "has_correct_answer": args.has_correct_answer,
        "include_answer_key": args.include_answer_key,
        "alias": args.alias,
        "random_seed": args.random_seed,
    }


def _parse_bool_argument(value: str | bool) -> bool:
    if isinstance(value, bool):
        return value
    text = value.strip().lower()
    if text in {"1", "true", "yes", "y", "si", "s"}:
        return True
    if text in {"0", "false", "no", "n"}:
        return False
    raise argparse.ArgumentTypeError(
        "expected one of: true, false, yes, no, 1, 0"
    )


def _print_cli_summary(report: ExamGenerationReport) -> None:
    print(f"status: {report.status}")
    print(f"generation_id: {report.generation_id}")
    print(f"pdf_path: {report.output_pdf_path}")
    print(f"manifest_path: {report.manifest_path}")
    print(f"available: {report.question_count_available}")
    print(f"selected: {report.question_count_selected}")
    print(f"errors: {len(report.errors)}")
    print(f"warnings: {len(report.warnings)}")
    for error in report.errors:
        print(f"error[{error.code}]: {error.message}")
    for warning in report.warnings:
        print(f"warning[{warning.code}]: {warning.message}")


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _error(code: str, message: str, field_name: str) -> ExamMessage:
    return ExamMessage(
        severity="error",
        code=code,
        message=message,
        field=field_name,
    )


__all__ = [
    "generate_dynamic_exam_pdf",
    "generate_exam_pdf",
    "main",
]


if __name__ == "__main__":
    raise SystemExit(main())
