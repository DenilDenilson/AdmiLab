"""Serializable models for human review."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


ReviewStatus = Literal["pending", "approved", "rejected", "needs_fix"]
ReviewMessageSeverity = Literal["error", "warning"]
ReviewReportStatus = Literal["not_started", "in_progress", "completed"]

VALID_REVIEW_STATUSES: tuple[ReviewStatus, ...] = (
    "pending",
    "approved",
    "rejected",
    "needs_fix",
)


@dataclass(frozen=True)
class ReviewMessage:
    """A review error or warning."""

    severity: ReviewMessageSeverity
    code: str
    message: str
    field: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "severity": self.severity,
            "code": self.code,
            "message": self.message,
        }
        if self.field is not None:
            data["field"] = self.field
        return data


@dataclass
class ImageReplacementEvent:
    """Traceability event for a reviewed image replacement."""

    replaced_at: str | None = None
    replaced_by: str | None = None
    original_image_path: str | None = None
    previous_image_path: str | None = None
    new_image_path: str | None = None
    new_image_sha256: str | None = None
    replacement_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "replaced_at": self.replaced_at,
            "replaced_by": self.replaced_by,
            "original_image_path": self.original_image_path,
            "previous_image_path": self.previous_image_path,
            "new_image_path": self.new_image_path,
            "new_image_sha256": self.new_image_sha256,
            "replacement_reason": self.replacement_reason,
        }


@dataclass
class ReviewedCandidate:
    """Candidate plus human-review fields."""

    candidate_id: str
    import_id: str
    external_id: str
    source_name: str | None = None
    source_type: str | None = None
    university: str | None = None
    license_status: str | None = None
    question_number: int | str | None = None
    question_year: int | str | None = None
    exam_period: str | None = None
    course: str | None = None
    topic: str | None = None
    subtopic: str | None = None
    difficulty: str | None = None
    correct_answer: str | None = None
    image_path: str | None = None
    original_image_path: str | None = None
    current_image_path: str | None = None
    original_image_filename: str | None = None
    image_sha256: str | None = None
    current_image_sha256: str | None = None
    statement: str | None = None
    alternatives: list[Any] | None = None
    solution: str | None = None
    extraction_confidence: float | None = None
    classification_confidence: float | None = None
    classification_reason: str | None = None
    review_status: ReviewStatus = "pending"
    review_notes: str | None = None
    review_errors: list[ReviewMessage] = field(default_factory=list)
    review_warnings: list[ReviewMessage] = field(default_factory=list)
    flags: list[str] = field(default_factory=list)
    image_replacements: list[ImageReplacementEvent] = field(default_factory=list)
    reviewed_at: str | None = None
    reviewed_by: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    original_candidate: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "import_id": self.import_id,
            "external_id": self.external_id,
            "source_name": self.source_name,
            "source_type": self.source_type,
            "university": self.university,
            "license_status": self.license_status,
            "question_number": self.question_number,
            "question_year": self.question_year,
            "exam_period": self.exam_period,
            "course": self.course,
            "topic": self.topic,
            "subtopic": self.subtopic,
            "difficulty": self.difficulty,
            "correct_answer": self.correct_answer,
            "image_path": self.image_path,
            "original_image_path": self.original_image_path,
            "current_image_path": self.current_image_path,
            "original_image_filename": self.original_image_filename,
            "image_sha256": self.image_sha256,
            "current_image_sha256": self.current_image_sha256,
            "statement": self.statement,
            "alternatives": self.alternatives,
            "solution": self.solution,
            "extraction_confidence": self.extraction_confidence,
            "classification_confidence": self.classification_confidence,
            "classification_reason": self.classification_reason,
            "review_status": self.review_status,
            "review_notes": self.review_notes,
            "review_errors": [
                error.to_dict() for error in self.review_errors
            ],
            "review_warnings": [
                warning.to_dict() for warning in self.review_warnings
            ],
            "flags": list(self.flags),
            "image_replacements": [
                replacement.to_dict() for replacement in self.image_replacements
            ],
            "reviewed_at": self.reviewed_at,
            "reviewed_by": self.reviewed_by,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "original_candidate": dict(self.original_candidate),
        }


@dataclass
class ReviewSummary:
    """Summary counters for one human-review set."""

    questions_total: int = 0
    questions_pending: int = 0
    questions_approved: int = 0
    questions_rejected: int = 0
    questions_needs_fix: int = 0
    questions_with_replaced_image: int = 0

    def to_dict(self) -> dict[str, int]:
        return {
            "questions_total": self.questions_total,
            "questions_pending": self.questions_pending,
            "questions_approved": self.questions_approved,
            "questions_rejected": self.questions_rejected,
            "questions_needs_fix": self.questions_needs_fix,
            "questions_with_replaced_image": (
                self.questions_with_replaced_image
            ),
        }


@dataclass
class ReviewReport:
    """JSON-ready report for one human-review import set."""

    import_id: str
    started_at: str | None = None
    updated_at: str | None = None
    summary: ReviewSummary = field(default_factory=ReviewSummary)
    status: ReviewReportStatus = "not_started"
    errors: list[ReviewMessage] = field(default_factory=list)
    warnings: list[ReviewMessage] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "import_id": self.import_id,
            "started_at": self.started_at,
            "updated_at": self.updated_at,
            "summary": self.summary.to_dict(),
            "status": self.status,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


__all__ = [
    "ImageReplacementEvent",
    "ReviewMessage",
    "ReviewMessageSeverity",
    "ReviewReport",
    "ReviewReportStatus",
    "ReviewStatus",
    "ReviewSummary",
    "ReviewedCandidate",
    "VALID_REVIEW_STATUSES",
]
