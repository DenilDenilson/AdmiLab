"""Report models for ChatGPT package imports."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


ValidationSeverity = Literal["error", "warning"]
QuestionImportStatus = Literal["imported", "invalid", "skipped"]
ImportStatus = Literal["success", "partial", "failed"]


@dataclass(frozen=True)
class ValidationMessage:
    """A validation issue found while preparing an import report."""

    severity: ValidationSeverity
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
class QuestionImportResult:
    """Import outcome for one question entry."""

    external_id: str | None
    question_number: int | str | None
    image_filename: str | None
    status: QuestionImportStatus
    candidate_id: str | None = None
    errors: list[ValidationMessage] = field(default_factory=list)
    warnings: list[ValidationMessage] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "external_id": self.external_id,
            "question_number": self.question_number,
            "image_filename": self.image_filename,
            "status": self.status,
            "candidate_id": self.candidate_id,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


@dataclass
class ImportSummary:
    """Summary counters for one package import."""

    questions_total: int = 0
    questions_imported: int = 0
    questions_invalid: int = 0
    questions_skipped: int = 0
    errors_total: int = 0
    warnings_total: int = 0

    def to_dict(self) -> dict[str, int]:
        return {
            "questions_total": self.questions_total,
            "questions_imported": self.questions_imported,
            "questions_invalid": self.questions_invalid,
            "questions_skipped": self.questions_skipped,
            "errors_total": self.errors_total,
            "warnings_total": self.warnings_total,
        }


@dataclass
class CandidateRecord:
    """Candidate question record created by a future importer."""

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
    original_image_filename: str | None = None
    image_sha256: str | None = None
    statement: str | None = None
    alternatives: list[str] | None = None
    solution: str | None = None
    extraction_confidence: float | None = None
    classification_confidence: float | None = None
    classification_reason: str | None = None
    review_status: Literal["pending"] = "pending"
    flags: list[str] = field(default_factory=list)
    validation_errors: list[ValidationMessage] = field(default_factory=list)
    validation_warnings: list[ValidationMessage] = field(default_factory=list)
    created_at: str | None = None
    updated_at: str | None = None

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
            "original_image_filename": self.original_image_filename,
            "image_sha256": self.image_sha256,
            "statement": self.statement,
            "alternatives": self.alternatives,
            "solution": self.solution,
            "extraction_confidence": self.extraction_confidence,
            "classification_confidence": self.classification_confidence,
            "classification_reason": self.classification_reason,
            "review_status": self.review_status,
            "flags": list(self.flags),
            "validation_errors": [
                error.to_dict() for error in self.validation_errors
            ],
            "validation_warnings": [
                warning.to_dict() for warning in self.validation_warnings
            ],
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }


@dataclass
class ImportReport:
    """JSON-ready report for one package import attempt."""

    import_id: str
    started_at: str
    package_filename: str
    status: ImportStatus
    summary: ImportSummary = field(default_factory=ImportSummary)
    finished_at: str | None = None
    package_sha256: str | None = None
    package_errors: list[ValidationMessage] = field(default_factory=list)
    package_warnings: list[ValidationMessage] = field(default_factory=list)
    question_results: list[QuestionImportResult] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "import_id": self.import_id,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "package_filename": self.package_filename,
            "package_sha256": self.package_sha256,
            "status": self.status,
            "summary": self.summary.to_dict(),
            "package_errors": [error.to_dict() for error in self.package_errors],
            "package_warnings": [
                warning.to_dict() for warning in self.package_warnings
            ],
            "question_results": [
                result.to_dict() for result in self.question_results
            ],
        }


__all__ = [
    "CandidateRecord",
    "ImportReport",
    "ImportStatus",
    "ImportSummary",
    "QuestionImportResult",
    "QuestionImportStatus",
    "ValidationMessage",
    "ValidationSeverity",
]
