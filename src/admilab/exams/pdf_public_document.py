"""Public document model for generated exam PDFs."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


_TECHNICAL_PLACEHOLDERS = {
    "",
    "none",
    "null",
    "undefined",
    "unknown",
    "n/a",
    "na",
    "sin_dato",
}


@dataclass(frozen=True)
class PublicExamCover:
    """Public cover data for an exam document."""

    generation_id: str
    university: str | None = None
    exam_type: str | None = None
    alias: str | None = None

    def to_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"generation_id": self.generation_id}
        if self.university is not None:
            data["university"] = self.university
        if self.exam_type is not None:
            data["exam_type"] = self.exam_type
        if self.alias is not None:
            data["alias"] = self.alias
        return data


@dataclass(frozen=True)
class PublicExamQuestion:
    """One question as it can be exposed in the public exam PDF."""

    position: int
    display_metadata: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "position": self.position,
            "display_metadata": self.display_metadata,
        }


@dataclass(frozen=True)
class PublicAnswerKeyItem:
    """One public answer key row."""

    position: int
    correct_answer: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "position": self.position,
            "correct_answer": self.correct_answer,
        }


@dataclass(frozen=True)
class PublicAnswerKey:
    """Public answer key with local numbering."""

    items: list[PublicAnswerKeyItem] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {"items": [item.to_dict() for item in self.items]}


@dataclass(frozen=True)
class PublicExamDocument:
    """Public, PDF-ready exam document without internal bank details."""

    generation_id: str
    cover: PublicExamCover
    questions: list[PublicExamQuestion] = field(default_factory=list)
    answer_key: PublicAnswerKey = field(default_factory=PublicAnswerKey)

    def to_dict(self) -> dict[str, Any]:
        return {
            "generation_id": self.generation_id,
            "cover": self.cover.to_dict(),
            "questions": [question.to_dict() for question in self.questions],
            "answer_key": self.answer_key.to_dict(),
            "answer_key_items": [
                item.to_dict() for item in self.answer_key.items
            ],
        }


def build_public_exam_document(
    *,
    selected_questions: list[Any],
    request: Any,
    taxonomy: dict[str, Any] | None,
    generation_id: str,
) -> PublicExamDocument:
    """Build a public exam document using local numbering from 1."""

    taxonomy_data = taxonomy if isinstance(taxonomy, dict) else {}
    request_data = _object_to_dict(request)
    university = _clean_text(request_data.get("university"))
    university_label = _taxonomy_university_label(taxonomy_data, university)
    metadata_university_label = _taxonomy_short_university_label(
        taxonomy_data,
        university,
    )

    public_questions: list[PublicExamQuestion] = []
    answer_key_items: list[PublicAnswerKeyItem] = []

    for position, selected_question in enumerate(selected_questions, start=1):
        question_data = _object_to_dict(selected_question)
        display_metadata = _build_display_metadata(
            position=position,
            question=question_data,
            taxonomy=taxonomy_data,
            request_university=metadata_university_label,
        )
        public_questions.append(
            PublicExamQuestion(
                position=position,
                display_metadata=display_metadata,
            )
        )
        answer_key_items.append(
            PublicAnswerKeyItem(
                position=position,
                correct_answer=_clean_text(question_data.get("correct_answer")),
            )
        )

    return PublicExamDocument(
        generation_id=str(generation_id),
        cover=PublicExamCover(
            generation_id=str(generation_id),
            university=university_label,
            exam_type=_clean_text(request_data.get("exam_type")),
            alias=_clean_text(request_data.get("alias")),
        ),
        questions=public_questions,
        answer_key=PublicAnswerKey(items=answer_key_items),
    )


def _build_display_metadata(
    *,
    position: int,
    question: dict[str, Any],
    taxonomy: dict[str, Any],
    request_university: str | None,
) -> str:
    course_id = _clean_text(question.get("course"))
    topic_id = _clean_text(question.get("topic"))
    question_university = _clean_text(question.get("university"))

    parts = [
        _taxonomy_course_label(taxonomy, course_id),
        _taxonomy_topic_label(taxonomy, course_id, topic_id),
        _university_and_period_label(
            _taxonomy_short_university_label(taxonomy, question_university)
            or request_university,
            question.get("question_year"),
            question.get("exam_period"),
        ),
    ]
    visible_parts = [part for part in parts if part is not None]
    if not visible_parts:
        return f"{position}."
    return f"{position}. {' · '.join(visible_parts)}"


def _taxonomy_university_label(
    taxonomy: dict[str, Any],
    university_id: str | None,
) -> str | None:
    if university_id is None:
        return None

    universities = taxonomy.get("universities")
    if isinstance(universities, dict):
        label = _entry_label(universities.get(university_id))
        if label is not None:
            return label

    university = taxonomy.get("university")
    if isinstance(university, dict):
        if _clean_text(university.get("id")) == university_id:
            return _entry_label(university) or university_id

    return university_id


def _taxonomy_short_university_label(
    taxonomy: dict[str, Any],
    university_id: str | None,
) -> str | None:
    if university_id is None:
        return None

    universities = taxonomy.get("universities")
    if isinstance(universities, dict):
        label = _entry_label(universities.get(university_id))
        if label is not None:
            return label

    university = taxonomy.get("university")
    if isinstance(university, dict):
        taxonomy_id = _clean_text(university.get("id"))
        if taxonomy_id == university_id:
            return _short_label_from_id(taxonomy_id)

    return _short_label_from_id(university_id)


def _taxonomy_course_label(
    taxonomy: dict[str, Any],
    course_id: str | None,
) -> str | None:
    if course_id is None:
        return None
    courses = taxonomy.get("courses")
    if isinstance(courses, dict):
        label = _entry_label(courses.get(course_id))
        if label is not None:
            return label
    return course_id


def _taxonomy_topic_label(
    taxonomy: dict[str, Any],
    course_id: str | None,
    topic_id: str | None,
) -> str | None:
    if course_id is None or topic_id is None:
        return None

    courses = taxonomy.get("courses")
    if not isinstance(courses, dict):
        return topic_id

    course = courses.get(course_id)
    if not isinstance(course, dict):
        return topic_id

    topics = course.get("topics")
    if isinstance(topics, dict):
        label = _entry_label(topics.get(topic_id))
        if label is not None:
            return label
    return topic_id


def _university_and_period_label(
    university: str | None,
    question_year: Any,
    exam_period: Any,
) -> str | None:
    clean_university = _clean_text(university)
    clean_period = _clean_text(exam_period)
    clean_year = _clean_text(question_year)

    if clean_period is not None:
        period = clean_period
    elif clean_year is not None:
        period = clean_year
    else:
        period = None

    if clean_university is not None and period is not None:
        return f"{clean_university} {period}"
    if clean_university is not None:
        return clean_university
    return period


def _entry_label(value: Any) -> str | None:
    if isinstance(value, dict):
        return _clean_text(value.get("label")) or _clean_text(value.get("name"))
    return _clean_text(value)


def _short_label_from_id(value: str | None) -> str | None:
    clean_value = _clean_text(value)
    if clean_value is None:
        return None
    return clean_value.upper()


def _clean_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if text.lower() in _TECHNICAL_PLACEHOLDERS:
        return None
    return text


def _object_to_dict(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, dict):
        return value
    if hasattr(value, "to_dict"):
        converted = value.to_dict()
        return converted if isinstance(converted, dict) else {}
    return {
        key: item
        for key, item in vars(value).items()
        if not key.startswith("_")
    }
