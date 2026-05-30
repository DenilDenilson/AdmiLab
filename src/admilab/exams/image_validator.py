"""Image validation for selected exam questions."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import ExamMessage, SelectedQuestion


@dataclass
class SelectedQuestionImageValidationResult:
    """JSON-ready result for selected question image validation."""

    questions_checked: int = 0
    errors: list[ExamMessage] = field(default_factory=list)
    warnings: list[ExamMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "questions_checked": self.questions_checked,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def validate_selected_question_images(
    selected_questions: list[SelectedQuestion | dict[str, Any]],
) -> SelectedQuestionImageValidationResult:
    """Validate that selected exam question images exist and can be loaded."""

    result = SelectedQuestionImageValidationResult(
        questions_checked=len(selected_questions)
    )

    for index, question in enumerate(selected_questions):
        data = _question_to_dict(question)
        field_name = f"selected_questions[{index}].bank_image_path"

        if data is None:
            result.errors.append(
                _error(
                    "selected_question_invalid",
                    "selected question must be a SelectedQuestion or dict",
                    f"selected_questions[{index}]",
                )
            )
            continue

        image_path_text = _optional_text(data.get("bank_image_path"))
        if image_path_text is None:
            result.errors.append(
                _error(
                    "selected_image_path_missing",
                    _message(data, "bank_image_path is required"),
                    field_name,
                )
            )
            continue

        image_path = Path(image_path_text)
        if not image_path.is_file():
            result.errors.append(
                _error(
                    "selected_image_not_found",
                    _message(data, f"image file does not exist: {image_path_text}"),
                    field_name,
                )
            )
            continue

        _validate_image_loadable(image_path, data, field_name, result)

    return result


def _question_to_dict(
    question: SelectedQuestion | dict[str, Any],
) -> dict[str, Any] | None:
    if isinstance(question, SelectedQuestion):
        return question.to_dict()
    if isinstance(question, dict):
        return dict(question)
    return None


def _validate_image_loadable(
    image_path: Path,
    question: dict[str, Any],
    field_name: str,
    result: SelectedQuestionImageValidationResult,
) -> None:
    try:
        from PIL import Image, UnidentifiedImageError
    except ModuleNotFoundError:
        result.errors.append(
            _error(
                "pillow_unavailable",
                "Pillow is required to validate selected question images",
                field_name,
            )
        )
        return

    try:
        with Image.open(image_path) as image:
            image.load()
    except (OSError, SyntaxError, UnidentifiedImageError, ValueError) as exc:
        result.errors.append(
            _error(
                "selected_image_invalid",
                _message(question, f"image file cannot be opened: {exc}"),
                field_name,
            )
        )


def _message(question: dict[str, Any], message: str) -> str:
    bank_question_id = _optional_text(question.get("bank_question_id"))
    position = question.get("position")
    if bank_question_id is not None:
        return f"{message} for bank_question_id {bank_question_id}"
    if position is not None:
        return f"{message} for selected question position {position}"
    return message


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _error(code: str, message: str, field_name: str) -> ExamMessage:
    return ExamMessage(
        severity="error",
        code=code,
        message=message,
        field=field_name,
    )


__all__ = [
    "SelectedQuestionImageValidationResult",
    "validate_selected_question_images",
]
