"""Validation for local exam generation requests."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .models import ExamGenerationRequest, ExamMessage


DEFAULT_MAX_QUESTIONS_PER_EXAM = 50
MAX_SAFE_TEXT_LENGTH = 120
EXACT_SELECTOR_FIELDS = (
    "bank_question_id",
    "bank_question_ids",
    "question_ids",
    "selected_questions",
)


@dataclass
class ExamRequestValidationResult:
    """JSON-ready result for exam request validation."""

    request: ExamGenerationRequest | None = None
    errors: list[ExamMessage] = field(default_factory=list)
    warnings: list[ExamMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "request": self.request.to_dict() if self.request is not None else None,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def validate_exam_generation_request(
    request: ExamGenerationRequest | dict[str, Any],
    *,
    max_questions_per_exam: int = DEFAULT_MAX_QUESTIONS_PER_EXAM,
) -> ExamRequestValidationResult:
    """Validate and normalize a local exam generation request."""

    result = ExamRequestValidationResult()
    data = _request_to_dict(request)
    if data is None:
        result.errors.append(
            _error(
                "request_invalid",
                "request must be an ExamGenerationRequest or dict",
                "request",
            )
        )
        return result

    _validate_no_exact_selectors(data, result)
    normalized = _normalized_request_data(data, result)
    _validate_question_count(
        normalized,
        max_questions_per_exam=max_questions_per_exam,
        result=result,
    )

    if not result.errors:
        result.request = ExamGenerationRequest(**normalized)
    return result


def _request_to_dict(
    request: ExamGenerationRequest | dict[str, Any],
) -> dict[str, Any] | None:
    if isinstance(request, ExamGenerationRequest):
        return request.to_dict()
    if isinstance(request, dict):
        return dict(request)
    return None


def _validate_no_exact_selectors(
    data: dict[str, Any],
    result: ExamRequestValidationResult,
) -> None:
    for field_name in EXACT_SELECTOR_FIELDS:
        if field_name in data:
            result.errors.append(
                _error(
                    "exact_selector_forbidden",
                    f"{field_name} is not allowed in exam generation requests",
                    field_name,
                )
            )


def _normalized_request_data(
    data: dict[str, Any],
    result: ExamRequestValidationResult,
) -> dict[str, Any]:
    include_answer_key = data.get("include_answer_key", False)
    if not isinstance(include_answer_key, bool):
        result.errors.append(
            _error(
                "include_answer_key_invalid",
                "include_answer_key must be a boolean",
                "include_answer_key",
            )
        )
        include_answer_key = False

    return {
        "university": _optional_text_filter(data.get("university")),
        "question_count": _coerce_int(data.get("question_count")),
        "course": _optional_text_filter(data.get("course")),
        "topic": _optional_text_filter(data.get("topic")),
        "subtopic": _optional_text(data.get("subtopic")),
        "difficulty": _optional_text(data.get("difficulty")),
        "source_name": _optional_text(data.get("source_name")),
        "question_year": _optional_value(data.get("question_year")),
        "exam_period": _optional_text(data.get("exam_period")),
        "has_correct_answer": _optional_bool(data.get("has_correct_answer"), result),
        "include_answer_key": include_answer_key,
        "alias": _safe_optional_text(data.get("alias"), "alias", result),
        "watermark_text": _safe_optional_text(
            data.get("watermark_text"),
            "watermark_text",
            result,
        ),
        "random_seed": _coerce_optional_int(data.get("random_seed")),
        "output_dir": _optional_text(data.get("output_dir")),
    }


def _validate_question_count(
    data: dict[str, Any],
    *,
    max_questions_per_exam: int,
    result: ExamRequestValidationResult,
) -> None:
    question_count = data.get("question_count")
    if not isinstance(question_count, int):
        result.errors.append(
            _error(
                "question_count_invalid",
                "question_count must be an integer",
                "question_count",
            )
        )
        return

    if question_count <= 0:
        result.errors.append(
            _error(
                "question_count_invalid",
                "question_count must be greater than zero",
                "question_count",
            )
        )
    elif question_count > max_questions_per_exam:
        result.errors.append(
            _error(
                "question_count_too_large",
                f"question_count must be <= max {max_questions_per_exam}",
                "question_count",
            )
        )


def _safe_optional_text(
    value: Any,
    field_name: str,
    result: ExamRequestValidationResult,
) -> str | None:
    text = _optional_text(value)
    if text is None:
        return None

    cleaned = "".join(
        " " if character in "\n\r\t" else character
        for character in text
        if not _is_unsafe_control_character(character)
    )
    cleaned = " ".join(cleaned.split())
    if len(cleaned) > MAX_SAFE_TEXT_LENGTH:
        result.warnings.append(
            _warning(
                "text_truncated",
                f"{field_name} was truncated to {MAX_SAFE_TEXT_LENGTH} characters",
                field_name,
            )
        )
        cleaned = cleaned[:MAX_SAFE_TEXT_LENGTH].rstrip()
    return cleaned or None


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _optional_text_filter(value: Any) -> str | list[str] | None:
    if isinstance(value, (list, tuple, set)):
        values: list[str] = []
        seen: set[str] = set()
        for item in value:
            text = _optional_text(item)
            if text is None or text in seen:
                continue
            seen.add(text)
            values.append(text)
        return values or None
    return _optional_text(value)


def _optional_value(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip() or None
    return value


def _coerce_int(value: Any) -> int | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        return value
    return None


def _coerce_optional_int(value: Any) -> int | None:
    if _is_blank(value):
        return None
    return _coerce_int(value)


def _optional_bool(
    value: Any,
    result: ExamRequestValidationResult,
) -> bool | None:
    if _is_blank(value):
        return None
    if isinstance(value, bool):
        return value
    result.errors.append(
        _error(
            "has_correct_answer_invalid",
            "has_correct_answer must be a boolean when provided",
            "has_correct_answer",
        )
    )
    return None


def _is_blank(value: Any) -> bool:
    return (
        value is None
        or (isinstance(value, str) and not value.strip())
        or (isinstance(value, (list, tuple, set)) and not value)
    )


def _is_unsafe_control_character(character: str) -> bool:
    return ord(character) < 32 and character not in "\n\r\t"


def _error(code: str, message: str, field: str) -> ExamMessage:
    return ExamMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


def _warning(code: str, message: str, field: str) -> ExamMessage:
    return ExamMessage(
        severity="warning",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "DEFAULT_MAX_QUESTIONS_PER_EXAM",
    "EXACT_SELECTOR_FIELDS",
    "ExamRequestValidationResult",
    "validate_exam_generation_request",
]
