"""Question pool queries for exam generation."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from admilab.bank import BankQuestionFilters, DEFAULT_BANK_DB_PATH, list_bank_questions

from .models import ExamFilters, ExamGenerationRequest, ExamMessage, SelectedQuestion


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


@dataclass
class ExamQuestionSelectionResult:
    """JSON-ready result for selecting exam questions."""

    question_count_requested: int = 0
    question_count_available: int = 0
    selected_questions: list[SelectedQuestion] = field(default_factory=list)
    errors: list[ExamMessage] = field(default_factory=list)
    warnings: list[ExamMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "question_count_requested": self.question_count_requested,
            "question_count_available": self.question_count_available,
            "selected_questions": [
                question.to_dict() for question in self.selected_questions
            ],
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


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


def select_exam_questions(
    candidate_questions: list[dict[str, Any]],
    question_count: int,
    *,
    random_seed: int | str | None = None,
) -> ExamQuestionSelectionResult:
    """Select unique exam questions from a candidate pool."""

    unique_candidates = _unique_candidates_by_bank_question_id(candidate_questions)
    result = ExamQuestionSelectionResult(
        question_count_requested=question_count,
        question_count_available=len(unique_candidates),
    )

    if not _valid_question_count(question_count):
        result.errors.append(
            _error(
                "question_count_invalid",
                "question_count must be a positive integer",
                "question_count",
            )
        )
        return result

    if len(unique_candidates) < question_count:
        result.errors.append(
            _error(
                "insufficient_questions",
                "not enough unique candidate questions are available",
                "question_count",
            )
        )
        return result

    shuffled_candidates = list(unique_candidates)
    random.Random(random_seed).shuffle(shuffled_candidates)
    result.selected_questions = [
        _selected_question_from_row(position, row)
        for position, row in enumerate(shuffled_candidates[:question_count], start=1)
    ]
    return result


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


def _unique_candidates_by_bank_question_id(
    candidate_questions: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    seen: set[str] = set()
    unique_candidates: list[dict[str, Any]] = []

    for row in candidate_questions:
        bank_question_id = _optional_text(row.get("bank_question_id"))
        if bank_question_id is None or bank_question_id in seen:
            continue
        seen.add(bank_question_id)
        unique_candidates.append(row)

    return unique_candidates


def _selected_question_from_row(position: int, row: dict[str, Any]) -> SelectedQuestion:
    return SelectedQuestion(
        position=position,
        bank_question_id=str(row.get("bank_question_id")),
        source_name=_optional_text(row.get("source_name")),
        university=_optional_text(row.get("university")),
        course=_optional_text(row.get("course")),
        topic=_optional_text(row.get("topic")),
        subtopic=_optional_text(row.get("subtopic")),
        difficulty=_optional_text(row.get("difficulty")),
        question_year=_none_if_blank(row.get("question_year")),
        question_number=_none_if_blank(row.get("question_number")),
        exam_period=_optional_text(row.get("exam_period")),
        has_correct_answer=_optional_bool(row.get("has_correct_answer")),
        correct_answer=_optional_text(row.get("correct_answer")),
        bank_image_path=_optional_text(row.get("bank_image_path")),
        image_sha256=_optional_text(row.get("image_sha256")),
    )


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


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _optional_bool(value: Any) -> bool | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {"1", "true", "yes", "si"}:
            return True
        if text in {"0", "false", "no"}:
            return False
    return bool(value)


def _valid_question_count(question_count: Any) -> bool:
    return (
        isinstance(question_count, int)
        and not isinstance(question_count, bool)
        and question_count > 0
    )


def _error(code: str, message: str, field_name: str) -> ExamMessage:
    return ExamMessage(
        severity="error",
        code=code,
        message=message,
        field=field_name,
    )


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


__all__ = [
    "EXAM_FILTER_FIELDS",
    "RESTRICTED_LICENSE_STATUS",
    "ExamQuestionSelectionResult",
    "list_exam_candidate_questions",
    "select_exam_questions",
]
