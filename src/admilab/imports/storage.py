"""In-memory candidate helpers for imported question packages."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

from .report import CandidateRecord, ValidationMessage


def build_candidate_id(import_id: str, external_id: str) -> str:
    """Build a stable candidate id from an import id and external id."""

    import_key = _required_text(import_id, "import_id")
    external_key = _required_text(external_id, "external_id")
    digest = hashlib.sha256(f"{import_key}:{external_key}".encode("utf-8")).hexdigest()
    return f"candidate_{digest[:16]}"


def create_candidate_record(
    *,
    import_id: str,
    document: dict[str, Any],
    question: dict[str, Any],
    image_path: str | Path | None = None,
    image_sha256: str | None = None,
    validation_errors: list[ValidationMessage] | None = None,
    validation_warnings: list[ValidationMessage] | None = None,
    flags: list[str] | None = None,
    created_at: str | None = None,
    updated_at: str | None = None,
) -> CandidateRecord:
    """Create a pending candidate record without writing it to disk."""

    external_id = _required_text(question.get("external_id"), "external_id")
    warnings = list(validation_warnings or [])
    warnings.extend(_review_status_warnings(question))

    return CandidateRecord(
        candidate_id=build_candidate_id(import_id, external_id),
        import_id=_required_text(import_id, "import_id"),
        external_id=external_id,
        source_name=_optional_text(document.get("source_name")),
        source_type=_optional_text(document.get("source_type")),
        university=_optional_text(document.get("university")),
        license_status=_optional_text(document.get("license_status")),
        question_number=question.get("question_number"),
        question_year=question.get("question_year"),
        exam_period=_optional_text(question.get("exam_period")),
        course=_optional_text(question.get("course")),
        topic=_optional_text(question.get("topic")),
        subtopic=_optional_text(question.get("subtopic")),
        difficulty=_optional_text(question.get("difficulty")),
        correct_answer=_optional_text(question.get("correct_answer")),
        image_path=str(image_path) if image_path is not None else None,
        original_image_filename=_optional_text(question.get("image_filename")),
        image_sha256=image_sha256,
        statement=_optional_text(question.get("statement")),
        alternatives=_optional_list(question.get("alternatives")),
        solution=_optional_text(question.get("solution")),
        extraction_confidence=question.get("extraction_confidence"),
        classification_confidence=question.get("classification_confidence"),
        classification_reason=_optional_text(question.get("classification_reason")),
        review_status="pending",
        flags=_merge_flags(question.get("flags"), flags),
        validation_errors=list(validation_errors or []),
        validation_warnings=warnings,
        created_at=created_at,
        updated_at=updated_at,
    )


def _review_status_warnings(question: dict[str, Any]) -> list[ValidationMessage]:
    if "review_status" not in question:
        return []

    review_status = question.get("review_status")
    if review_status == "pending":
        return []

    return [
        ValidationMessage(
            severity="warning",
            code="review_status_forced_pending",
            message=(
                "Input review_status was ignored and candidate review_status "
                f"was forced to pending: {review_status}"
            ),
            field="review_status",
        )
    ]


def _merge_flags(
    question_flags: Any,
    extra_flags: list[str] | None,
) -> list[str]:
    merged: list[str] = []
    for flag in _optional_list(question_flags) or []:
        if flag not in merged:
            merged.append(flag)
    for flag in extra_flags or []:
        if flag not in merged:
            merged.append(flag)
    return merged


def _required_text(value: Any, field_name: str) -> str:
    text = _optional_text(value)
    if text is None:
        raise ValueError(f"{field_name} is required")
    return text


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _optional_list(value: Any) -> list[Any] | None:
    if value is None:
        return None
    if isinstance(value, list):
        return list(value)
    return [value]


__all__ = [
    "build_candidate_id",
    "create_candidate_record",
]
