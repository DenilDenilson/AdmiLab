"""Serializable models for exam PDF generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


ExamGenerationStatus = Literal["success", "failed"]
ExamMessageSeverity = Literal["error", "warning"]
StringFilter = str | list[str] | tuple[str, ...] | set[str] | None

EXAM_GENERATION_STATUSES: tuple[ExamGenerationStatus, ...] = (
    "success",
    "failed",
)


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
class ExamMessage:
    """An exam generation warning or error."""

    severity: ExamMessageSeverity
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
class ExamFilters:
    """Filters used to select bank questions for an exam."""

    university: StringFilter = None
    course: StringFilter = None
    topic: StringFilter = None
    subtopic: str | None = None
    difficulty: str | None = None
    source_name: str | None = None
    question_year: int | str | None = None
    exam_period: str | None = None
    has_correct_answer: bool | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "university": _none_if_blank(self.university),
            "course": _none_if_blank(self.course),
            "topic": _none_if_blank(self.topic),
            "subtopic": _none_if_blank(self.subtopic),
            "difficulty": _none_if_blank(self.difficulty),
            "source_name": _none_if_blank(self.source_name),
            "question_year": _none_if_blank(self.question_year),
            "exam_period": _none_if_blank(self.exam_period),
            "has_correct_answer": self.has_correct_answer,
        }


@dataclass
class ExamGenerationRequest:
    """Local request for generating one exam PDF."""

    university: StringFilter = None
    question_count: int | None = None
    course: StringFilter = None
    topic: StringFilter = None
    subtopic: str | None = None
    difficulty: str | None = None
    source_name: str | None = None
    question_year: int | str | None = None
    exam_period: str | None = None
    has_correct_answer: bool | None = None
    include_answer_key: bool = False
    alias: str | None = None
    watermark_text: str | None = None
    random_seed: int | None = None
    output_dir: str | None = None

    def to_filters(self) -> ExamFilters:
        return ExamFilters(
            university=self.university,
            course=self.course,
            topic=self.topic,
            subtopic=self.subtopic,
            difficulty=self.difficulty,
            source_name=self.source_name,
            question_year=self.question_year,
            exam_period=self.exam_period,
            has_correct_answer=self.has_correct_answer,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "university": _none_if_blank(self.university),
            "question_count": self.question_count,
            "course": _none_if_blank(self.course),
            "topic": _none_if_blank(self.topic),
            "subtopic": _none_if_blank(self.subtopic),
            "difficulty": _none_if_blank(self.difficulty),
            "source_name": _none_if_blank(self.source_name),
            "question_year": _none_if_blank(self.question_year),
            "exam_period": _none_if_blank(self.exam_period),
            "has_correct_answer": self.has_correct_answer,
            "include_answer_key": self.include_answer_key,
            "alias": _none_if_blank(self.alias),
            "watermark_text": _none_if_blank(self.watermark_text),
            "random_seed": self.random_seed,
            "output_dir": _none_if_blank(self.output_dir),
        }


@dataclass
class SelectedQuestion:
    """One bank question selected for an exam."""

    position: int
    bank_question_id: str
    source_name: str | None = None
    university: str | None = None
    course: str | None = None
    topic: str | None = None
    subtopic: str | None = None
    difficulty: str | None = None
    question_year: int | str | None = None
    question_number: int | str | None = None
    exam_period: str | None = None
    has_correct_answer: bool | None = None
    correct_answer: str | None = None
    bank_image_path: str | None = None
    image_sha256: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "position": self.position,
            "bank_question_id": self.bank_question_id,
            "source_name": self.source_name,
            "university": self.university,
            "course": self.course,
            "topic": self.topic,
            "subtopic": self.subtopic,
            "difficulty": self.difficulty,
            "question_year": self.question_year,
            "question_number": self.question_number,
            "exam_period": self.exam_period,
            "has_correct_answer": self.has_correct_answer,
            "correct_answer": self.correct_answer,
            "bank_image_path": self.bank_image_path,
            "image_sha256": self.image_sha256,
        }


@dataclass
class ExamGenerationReport:
    """JSON-ready report for one exam generation attempt."""

    generation_id: str | None = None
    status: ExamGenerationStatus = "failed"
    started_at: str | None = None
    finished_at: str | None = None
    request: ExamGenerationRequest | dict[str, Any] | None = None
    question_count_available: int = 0
    question_count_selected: int = 0
    output_pdf_path: str | None = None
    main_pdf_path: str | None = None
    answer_key_pdf_path: str | None = None
    main_pdf_public_filename: str | None = None
    answer_key_pdf_public_filename: str | None = None
    cover_message_source: str | None = None
    motivational_phrase_source: str | None = None
    motivational_phrase_selected: str | None = None
    layout_version: str | None = None
    manifest_path: str | None = None
    warnings: list[ExamMessage] = field(default_factory=list)
    errors: list[ExamMessage] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "generation_id": self.generation_id,
            "status": self.status,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "request": _model_to_dict(self.request),
            "question_count_available": self.question_count_available,
            "question_count_selected": self.question_count_selected,
            "output_pdf_path": self.output_pdf_path,
            "main_pdf_path": self.main_pdf_path,
            "answer_key_pdf_path": self.answer_key_pdf_path,
            "main_pdf_public_filename": self.main_pdf_public_filename,
            "answer_key_pdf_public_filename": self.answer_key_pdf_public_filename,
            "cover_message_source": self.cover_message_source,
            "motivational_phrase_source": self.motivational_phrase_source,
            "motivational_phrase_selected": self.motivational_phrase_selected,
            "layout_version": self.layout_version,
            "manifest_path": self.manifest_path,
            "warnings": [warning.to_dict() for warning in self.warnings],
            "errors": [error.to_dict() for error in self.errors],
        }


@dataclass
class ExamManifest:
    """Internal manifest for one generated exam."""

    generation_id: str
    created_at: str | None = None
    started_at: str | None = None
    finished_at: str | None = None
    status: ExamGenerationStatus = "failed"
    request: ExamGenerationRequest | dict[str, Any] | None = None
    filters: ExamFilters | dict[str, Any] | None = None
    random_seed: int | None = None
    question_count_requested: int = 0
    question_count_available: int = 0
    question_count_selected: int = 0
    include_answer_key: bool = False
    watermark_text: str | None = None
    alias: str | None = None
    output_pdf_path: str | None = None
    main_pdf_path: str | None = None
    answer_key_pdf_path: str | None = None
    main_pdf_public_filename: str | None = None
    answer_key_pdf_public_filename: str | None = None
    cover_message_source: str | None = None
    motivational_phrase_source: str | None = None
    motivational_phrase_selected: str | None = None
    layout_version: str | None = None
    manifest_path: str | None = None
    exam_profile_version: int | str | None = None
    exam_type: str | None = None
    profile_mode: str | None = None
    course_quotas: list[Any] | None = None
    topic_selections: list[Any] | None = None
    availability_snapshot: dict[str, Any] | None = None
    selected_questions: list[SelectedQuestion] = field(default_factory=list)
    warnings: list[ExamMessage] = field(default_factory=list)
    errors: list[ExamMessage] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        request_payload = _model_to_dict(self.request)
        data = {
            "generation_id": self.generation_id,
            "created_at": self.created_at,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "status": self.status,
            "request": request_payload,
            "filters": _model_to_dict(self.filters),
            "random_seed": self.random_seed,
            "question_count_requested": self.question_count_requested,
            "question_count_available": self.question_count_available,
            "question_count_selected": self.question_count_selected,
            "include_answer_key": self.include_answer_key,
            "watermark_text": self.watermark_text,
            "alias": self.alias,
            "output_pdf_path": self.output_pdf_path,
            "main_pdf_path": self.main_pdf_path,
            "answer_key_pdf_path": self.answer_key_pdf_path,
            "main_pdf_public_filename": self.main_pdf_public_filename,
            "answer_key_pdf_public_filename": self.answer_key_pdf_public_filename,
            "cover_message_source": self.cover_message_source,
            "motivational_phrase_source": self.motivational_phrase_source,
            "motivational_phrase_selected": self.motivational_phrase_selected,
            "layout_version": self.layout_version,
            "manifest_path": self.manifest_path,
            "selected_questions": [
                question.to_dict() for question in self.selected_questions
            ],
            "warnings": [warning.to_dict() for warning in self.warnings],
            "errors": [error.to_dict() for error in self.errors],
        }
        dynamic_fields = _dynamic_manifest_fields(
            request_payload,
            exam_profile_version=self.exam_profile_version,
            exam_type=self.exam_type,
            profile_mode=self.profile_mode,
            course_quotas=self.course_quotas,
            topic_selections=self.topic_selections,
            availability_snapshot=self.availability_snapshot,
        )
        data.update(dynamic_fields)
        return data


def _model_to_dict(value: Any) -> Any:
    if value is None:
        return None
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if isinstance(value, dict):
        return {str(key): _model_to_dict(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_model_to_dict(item) for item in value]
    return value


def _dynamic_manifest_fields(
    request_payload: Any,
    *,
    exam_profile_version: int | str | None,
    exam_type: str | None,
    profile_mode: str | None,
    course_quotas: list[Any] | None,
    topic_selections: list[Any] | None,
    availability_snapshot: dict[str, Any] | None,
) -> dict[str, Any]:
    request_data = request_payload if isinstance(request_payload, dict) else {}
    fields: dict[str, Any] = {}

    _set_dynamic_manifest_field(
        fields,
        "exam_profile_version",
        (
            exam_profile_version
            if exam_profile_version is not None
            else request_data.get("version")
        ),
    )
    _set_dynamic_manifest_field(
        fields,
        "exam_type",
        exam_type if exam_type is not None else request_data.get("exam_type"),
    )
    _set_dynamic_manifest_field(
        fields,
        "profile_mode",
        profile_mode if profile_mode is not None else request_data.get("profile_mode"),
    )
    _set_dynamic_manifest_field(
        fields,
        "course_quotas",
        course_quotas if course_quotas is not None else request_data.get("course_quotas"),
    )
    _set_dynamic_manifest_field(
        fields,
        "topic_selections",
        (
            topic_selections
            if topic_selections is not None
            else request_data.get("topic_selections")
        ),
    )
    _set_dynamic_manifest_field(
        fields,
        "availability_snapshot",
        (
            availability_snapshot
            if availability_snapshot is not None
            else request_data.get(
                "availability_snapshot",
                request_data.get("availability"),
            )
        ),
    )

    return fields


def _set_dynamic_manifest_field(
    fields: dict[str, Any],
    field_name: str,
    value: Any,
) -> None:
    if value is not None:
        fields[field_name] = _model_to_dict(value)


__all__ = [
    "EXAM_GENERATION_STATUSES",
    "ExamFilters",
    "ExamGenerationReport",
    "ExamGenerationRequest",
    "ExamGenerationStatus",
    "ExamManifest",
    "ExamMessage",
    "ExamMessageSeverity",
    "SelectedQuestion",
]
