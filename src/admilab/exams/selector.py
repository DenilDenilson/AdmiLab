"""Question pool queries for exam generation."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from admilab.bank import BankQuestionFilters, DEFAULT_BANK_DB_PATH, list_bank_questions

from .models import ExamFilters, ExamGenerationRequest


EXAM_FILTER_FIELDS = (
    "university",
    "course",
    "topic",
    "subtopic",
    "difficulty",
    "source_name",
    "question_year",
    "exam_period",
    "has_correct_answer",
)
RESTRICTED_LICENSE_STATUS = "restricted"

ExamCandidateFilters = ExamFilters | ExamGenerationRequest | dict[str, Any] | None


def list_exam_candidate_questions(
    filters_or_request: ExamCandidateFilters = None,
    *,
    db_path: str | Path = DEFAULT_BANK_DB_PATH,
) -> list[dict[str, Any]]:
    """Return active approved bank questions available for an exam."""

    bank_filters = _bank_filters_from_exam_input(filters_or_request)
    rows = list_bank_questions(bank_filters, db_path=db_path)
    return [
        _normalize_candidate_row(row)
        for row in rows
        if _license_status(row) != RESTRICTED_LICENSE_STATUS
    ]


def _bank_filters_from_exam_input(
    filters_or_request: ExamCandidateFilters,
) -> BankQuestionFilters:
    data = _filter_dict_from_exam_input(filters_or_request)
    return BankQuestionFilters(
        university=_none_if_blank(data.get("university")),
        course=_none_if_blank(data.get("course")),
        topic=_none_if_blank(data.get("topic")),
        subtopic=_none_if_blank(data.get("subtopic")),
        difficulty=_none_if_blank(data.get("difficulty")),
        source_name=_none_if_blank(data.get("source_name")),
        question_year=_none_if_blank(data.get("question_year")),
        exam_period=_none_if_blank(data.get("exam_period")),
        has_correct_answer=_none_if_blank(data.get("has_correct_answer")),
    )


def _filter_dict_from_exam_input(filters_or_request: ExamCandidateFilters) -> dict[str, Any]:
    if filters_or_request is None:
        return {}
    if isinstance(filters_or_request, ExamGenerationRequest):
        return filters_or_request.to_filters().to_dict()
    if isinstance(filters_or_request, ExamFilters):
        return filters_or_request.to_dict()
    if isinstance(filters_or_request, dict):
        return dict(filters_or_request)
    return {}


def _normalize_candidate_row(row: dict[str, Any]) -> dict[str, Any]:
    candidate = dict(row)
    if candidate.get("has_correct_answer") is not None:
        candidate["has_correct_answer"] = bool(candidate["has_correct_answer"])
    return candidate


def _license_status(row: dict[str, Any]) -> str | None:
    value = row.get("license_status")
    if isinstance(value, str):
        return value.strip().lower() or None
    return None


def _none_if_blank(value: Any) -> Any:
    if isinstance(value, str) and not value.strip():
        return None
    return value


__all__ = [
    "EXAM_FILTER_FIELDS",
    "RESTRICTED_LICENSE_STATUS",
    "list_exam_candidate_questions",
]
