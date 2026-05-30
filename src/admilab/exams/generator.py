"""Orchestrator for local exam PDF generation."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from admilab.bank import DEFAULT_BANK_DB_PATH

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
from .pdf_builder import build_exam_pdf
from .request_validator import (
    DEFAULT_MAX_QUESTIONS_PER_EXAM,
    validate_exam_generation_request,
)
from .selector import list_exam_candidate_questions, select_exam_questions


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

    pdf_result = build_exam_pdf(
        output_pdf_path=str(report.output_pdf_path),
        generation_id=str(report.generation_id),
        selected_questions=selected_questions,
        generated_at=started_at,
        request=normalized_request,
        include_answer_key=normalized_request.include_answer_key,
        alias=normalized_request.alias,
        watermark_text=normalized_request.watermark_text,
    )
    report.warnings.extend(pdf_result.warnings)
    if not pdf_result.ok:
        report.errors.extend(pdf_result.errors)
        return _finish_and_write_manifest(report, normalized_request, selected_questions)

    report.status = "success"
    report.output_pdf_path = pdf_result.output_pdf_path
    report.question_count_selected = len(selected_questions)
    return _finish_and_write_manifest(report, normalized_request, selected_questions)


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
        manifest_path=report.manifest_path,
        selected_questions=selected_questions,
        warnings=list(report.warnings),
        errors=list(report.errors),
    )


def _resolve_output_dir(
    request: ExamGenerationRequest,
    output_dir: str | Path | None,
) -> str | Path:
    if request.output_dir:
        return request.output_dir
    if output_dir is not None:
        return output_dir
    return DEFAULT_EXAM_OUTPUT_DIR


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
    "generate_exam_pdf",
]
