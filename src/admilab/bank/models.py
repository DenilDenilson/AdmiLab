"""Serializable models for the approved question bank."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


BankQuestionResultStatus = Literal[
    "imported",
    "updated",
    "skipped",
    "invalid",
    "deactivated",
]
BankStatus = Literal["active", "inactive"]
BankMessageSeverity = Literal["error", "warning"]

BANK_QUESTION_RESULT_STATUSES: tuple[BankQuestionResultStatus, ...] = (
    "imported",
    "updated",
    "skipped",
    "invalid",
    "deactivated",
)
BANK_STATUSES: tuple[BankStatus, ...] = ("active", "inactive")


StringFilter = str | list[str] | tuple[str, ...] | set[str] | None


def _none_if_blank(value: Any) -> Any:
    if isinstance(value, str) and value.strip() == "":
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


@dataclass(frozen=True)
class BankMessage:
    """A bank validation or report message."""

    severity: BankMessageSeverity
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
class BankQuestion:
    """Question record ready for the approved bank."""

    id: int | None = None
    bank_question_id: str | None = None
    import_id: str | None = None
    candidate_id: str | None = None
    external_id: str | None = None
    source_name: str | None = None
    source_type: str | None = None
    source_path: str | None = None
    source_url: str | None = None
    institution: str | None = None
    university: str | None = None
    question_number: int | str | None = None
    question_year: int | str | None = None
    exam_period: str | None = None
    course: str | None = None
    topic: str | None = None
    subtopic: str | None = None
    difficulty: str | None = None
    correct_answer: str | None = None
    has_correct_answer: bool = False
    bank_image_path: str | None = None
    original_image_path: str | None = None
    review_current_image_path: str | None = None
    image_sha256: str | None = None
    statement: str | None = None
    alternatives: list[Any] | None = None
    solution: str | None = None
    review_status: Literal["approved"] = "approved"
    bank_status: BankStatus = "active"
    reviewed_at: str | None = None
    reviewed_by: str | None = None
    license_status: str | None = None
    legal_notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
    synced_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "bank_question_id": self.bank_question_id,
            "import_id": self.import_id,
            "candidate_id": self.candidate_id,
            "external_id": self.external_id,
            "source_name": self.source_name,
            "source_type": self.source_type,
            "source_path": self.source_path,
            "source_url": self.source_url,
            "institution": self.institution,
            "university": self.university,
            "question_number": self.question_number,
            "question_year": self.question_year,
            "exam_period": self.exam_period,
            "course": self.course,
            "topic": self.topic,
            "subtopic": self.subtopic,
            "difficulty": self.difficulty,
            "correct_answer": self.correct_answer,
            "has_correct_answer": self.has_correct_answer,
            "bank_image_path": self.bank_image_path,
            "original_image_path": self.original_image_path,
            "review_current_image_path": self.review_current_image_path,
            "image_sha256": self.image_sha256,
            "statement": self.statement,
            "alternatives": self.alternatives,
            "solution": self.solution,
            "review_status": self.review_status,
            "bank_status": self.bank_status,
            "reviewed_at": self.reviewed_at,
            "reviewed_by": self.reviewed_by,
            "license_status": self.license_status,
            "legal_notes": self.legal_notes,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "synced_at": self.synced_at,
        }


@dataclass
class BankQuestionFilters:
    """Filters for approved bank queries."""

    university: StringFilter = None
    course: StringFilter = None
    topic: StringFilter = None
    subtopic: StringFilter = None
    difficulty: StringFilter = None
    source_name: StringFilter = None
    source_type: StringFilter = None
    question_year: int | str | None = None
    exam_period: StringFilter = None
    has_correct_answer: bool | None = None
    license_status: StringFilter = None
    limit: int | None = None
    offset: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "university": _none_if_blank(self.university),
            "course": _none_if_blank(self.course),
            "topic": _none_if_blank(self.topic),
            "subtopic": _none_if_blank(self.subtopic),
            "difficulty": _none_if_blank(self.difficulty),
            "source_name": _none_if_blank(self.source_name),
            "source_type": _none_if_blank(self.source_type),
            "question_year": _none_if_blank(self.question_year),
            "exam_period": _none_if_blank(self.exam_period),
            "has_correct_answer": self.has_correct_answer,
            "license_status": _none_if_blank(self.license_status),
            "limit": self.limit,
            "offset": self.offset,
        }


@dataclass
class BankQuestionResult:
    """Import outcome for one reviewed question."""

    candidate_id: str | None = None
    external_id: str | None = None
    review_status: str | None = None
    bank_question_id: str | None = None
    result: BankQuestionResultStatus = "skipped"
    errors: list[BankMessage] = field(default_factory=list)
    warnings: list[BankMessage] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "candidate_id": self.candidate_id,
            "external_id": self.external_id,
            "review_status": self.review_status,
            "bank_question_id": self.bank_question_id,
            "result": self.result,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


@dataclass
class BankImportSummary:
    """Summary counters for one bank import."""

    questions_seen: int = 0
    questions_imported: int = 0
    questions_updated: int = 0
    questions_skipped: int = 0
    questions_invalid: int = 0
    questions_deactivated: int = 0
    errors_total: int = 0
    warnings_total: int = 0

    def to_dict(self) -> dict[str, int]:
        return {
            "questions_seen": self.questions_seen,
            "questions_imported": self.questions_imported,
            "questions_updated": self.questions_updated,
            "questions_skipped": self.questions_skipped,
            "questions_invalid": self.questions_invalid,
            "questions_deactivated": self.questions_deactivated,
            "errors_total": self.errors_total,
            "warnings_total": self.warnings_total,
        }


@dataclass
class BankImportReport:
    """JSON-ready report for one approved-bank import."""

    bank_import_id: str | None = None
    import_id: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    status: str | None = None
    reviewed_candidates_path: str | None = None
    db_path: str | None = None
    summary: BankImportSummary = field(default_factory=BankImportSummary)
    question_results: list[BankQuestionResult] = field(default_factory=list)
    errors: list[BankMessage] = field(default_factory=list)
    warnings: list[BankMessage] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "bank_import_id": self.bank_import_id,
            "import_id": self.import_id,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "status": self.status,
            "reviewed_candidates_path": self.reviewed_candidates_path,
            "db_path": self.db_path,
            "summary": self.summary.to_dict(),
            "question_results": [
                result.to_dict() for result in self.question_results
            ],
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


__all__ = [
    "BANK_QUESTION_RESULT_STATUSES",
    "BANK_STATUSES",
    "BankImportReport",
    "BankImportSummary",
    "BankMessage",
    "BankMessageSeverity",
    "BankQuestion",
    "BankQuestionFilters",
    "BankQuestionResult",
    "BankQuestionResultStatus",
    "BankStatus",
]
