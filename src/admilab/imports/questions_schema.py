"""Structural validation for questions.json import payloads."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from .report import ValidationMessage


REQUIRED_ROOT_FIELDS = ("package_version", "document", "questions")
REQUIRED_DOCUMENT_FIELDS = (
    "source_name",
    "source_type",
    "university",
    "license_status",
    "notes",
)
REQUIRED_QUESTION_FIELDS = ("external_id", "image_filename")


@dataclass
class QuestionsSchemaResult:
    """Parsed payload plus structural validation messages."""

    payload: Any | None = None
    errors: list[ValidationMessage] = field(default_factory=list)
    warnings: list[ValidationMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.payload is not None and not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "payload": self.payload,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def parse_questions_json(raw_content: str | bytes) -> QuestionsSchemaResult:
    """Parse and validate a questions.json payload from text or bytes."""

    text_result = _decode_json_content(raw_content)
    if text_result.errors:
        return text_result

    try:
        payload = json.loads(text_result.payload)
    except json.JSONDecodeError as exc:
        return QuestionsSchemaResult(
            errors=[
                ValidationMessage(
                    severity="error",
                    code="questions_json_invalid",
                    message=f"questions.json is not valid JSON: {exc.msg}",
                    field="questions.json",
                )
            ]
        )

    return validate_questions_payload(payload)


def validate_questions_payload(payload: Any) -> QuestionsSchemaResult:
    """Validate the minimal structure expected in questions.json."""

    if not isinstance(payload, dict):
        return QuestionsSchemaResult(
            errors=[
                _error(
                    "questions_json_not_object",
                    "questions.json must contain a JSON object",
                    "questions.json",
                )
            ]
        )

    errors: list[ValidationMessage] = []
    warnings: list[ValidationMessage] = []
    errors.extend(_validate_required_fields(payload, REQUIRED_ROOT_FIELDS, "root"))

    document = payload.get("document")
    errors.extend(validate_document(document))

    questions = payload.get("questions")
    question_errors, question_warnings = validate_questions_list(questions)
    errors.extend(question_errors)
    warnings.extend(question_warnings)

    return QuestionsSchemaResult(
        payload=payload,
        errors=errors,
        warnings=warnings,
    )


def validate_document(document: Any) -> list[ValidationMessage]:
    """Validate minimal document metadata fields."""

    if not isinstance(document, dict):
        return [
            _error(
                "document_not_object",
                "document must be a JSON object",
                "document",
            )
        ]

    return _validate_required_fields(
        document,
        REQUIRED_DOCUMENT_FIELDS,
        "document",
        allow_blank=True,
    )


def validate_questions_list(
    questions: Any,
) -> tuple[list[ValidationMessage], list[ValidationMessage]]:
    """Validate the questions array and minimal per-question fields."""

    if not isinstance(questions, list):
        return (
            [
                _error(
                    "questions_not_list",
                    "questions must be a non-empty list",
                    "questions",
                )
            ],
            [],
        )

    if not questions:
        return (
            [
                _error(
                    "questions_empty",
                    "questions must be a non-empty list",
                    "questions",
                )
            ],
            [],
        )

    errors: list[ValidationMessage] = []
    warnings: list[ValidationMessage] = []
    seen_external_ids: set[str] = set()

    for index, question in enumerate(questions):
        question_errors, question_warnings = validate_question_entry(
            question,
            index,
            seen_external_ids,
        )
        errors.extend(question_errors)
        warnings.extend(question_warnings)

    return errors, warnings


def validate_question_entry(
    question: Any,
    index: int,
    seen_external_ids: set[str] | None = None,
) -> tuple[list[ValidationMessage], list[ValidationMessage]]:
    """Validate minimal fields for one question entry."""

    field_prefix = f"questions[{index}]"
    if not isinstance(question, dict):
        return (
            [
                _error(
                    "question_not_object",
                    f"{field_prefix} must be a JSON object",
                    field_prefix,
                )
            ],
            [],
        )

    errors = _validate_required_fields(
        question,
        REQUIRED_QUESTION_FIELDS,
        field_prefix,
        allow_blank=False,
    )
    warnings: list[ValidationMessage] = []

    external_id = question.get("external_id")
    if not _is_blank(external_id):
        external_id_key = str(external_id)
        if seen_external_ids is not None:
            if external_id_key in seen_external_ids:
                errors.append(
                    _error(
                        "external_id_duplicate",
                        f"external_id is duplicated: {external_id}",
                        f"{field_prefix}.external_id",
                    )
                )
            else:
                seen_external_ids.add(external_id_key)

    image_filename = question.get("image_filename")
    if "image_filename" in question and not isinstance(image_filename, str):
        errors.append(
            _error(
                "image_filename_not_string",
                "image_filename must be a string",
                f"{field_prefix}.image_filename",
            )
        )

    return errors, warnings


def _decode_json_content(raw_content: str | bytes) -> QuestionsSchemaResult:
    if isinstance(raw_content, bytes):
        try:
            return QuestionsSchemaResult(payload=raw_content.decode("utf-8"))
        except UnicodeDecodeError as exc:
            return QuestionsSchemaResult(
                errors=[
                    ValidationMessage(
                        severity="error",
                        code="questions_json_not_utf8",
                        message=f"questions.json must be UTF-8 text: {exc}",
                        field="questions.json",
                    )
                ]
            )

    if isinstance(raw_content, str):
        return QuestionsSchemaResult(payload=raw_content)

    return QuestionsSchemaResult(
        errors=[
            ValidationMessage(
                severity="error",
                code="questions_json_content_invalid",
                message="questions.json content must be text or bytes",
                field="questions.json",
            )
        ]
    )


def _validate_required_fields(
    data: dict[str, Any],
    fields: tuple[str, ...],
    prefix: str,
    *,
    allow_blank: bool = True,
) -> list[ValidationMessage]:
    errors: list[ValidationMessage] = []
    for field_name in fields:
        full_field = _join_field(prefix, field_name)
        if field_name not in data:
            errors.append(
                _error(
                    f"{field_name}_missing",
                    f"{full_field} is required",
                    full_field,
                )
            )
        elif not allow_blank and _is_blank(data[field_name]):
            errors.append(
                _error(
                    f"{field_name}_blank",
                    f"{full_field} must not be blank",
                    full_field,
                )
            )
    return errors


def _is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _join_field(prefix: str, field_name: str) -> str:
    if prefix == "root":
        return field_name
    return f"{prefix}.{field_name}"


def _error(code: str, message: str, field: str) -> ValidationMessage:
    return ValidationMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "QuestionsSchemaResult",
    "REQUIRED_DOCUMENT_FIELDS",
    "REQUIRED_QUESTION_FIELDS",
    "REQUIRED_ROOT_FIELDS",
    "parse_questions_json",
    "validate_document",
    "validate_question_entry",
    "validate_questions_list",
    "validate_questions_payload",
]
