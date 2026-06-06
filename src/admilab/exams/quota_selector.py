"""Quota-based question selector for dynamic exam requests."""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from admilab.bank import (
    BankQuestionFilters,
    DEFAULT_BANK_DB_PATH,
    list_bank_questions,
)

from .models import ExamMessage, SelectedQuestion
from .selector import RESTRICTED_LICENSE_STATUS


TOPIC_QUOTAS_ALLOCATION = "topic_quotas"
NO_SELECTED_TOPIC = "__admilab_no_selected_topic__"


@dataclass(frozen=True)
class _QuotaBucket:
    course: str
    quota: int
    topics: tuple[str, ...] = ()
    subtopics: tuple[str, ...] = ()
    topic_label: str | None = None
    field: str = "course_quotas"


@dataclass
class DynamicExamQuotaSelectionResult:
    """JSON-ready result for selecting a dynamic exam by quotas."""

    selected_questions: list[SelectedQuestion] = field(default_factory=list)
    errors: list[ExamMessage] = field(default_factory=list)
    warnings: list[ExamMessage] = field(default_factory=list)
    total_required: int = 0
    total_available: int = 0

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "selected_questions": [
                question.to_dict() for question in self.selected_questions
            ],
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
            "total_required": self.total_required,
            "total_available": self.total_available,
        }


def select_dynamic_exam_questions(
    request: Any,
    *,
    db_path: str | Path = DEFAULT_BANK_DB_PATH,
) -> DynamicExamQuotaSelectionResult:
    """Select approved active bank questions that satisfy course/topic quotas."""

    result = DynamicExamQuotaSelectionResult()
    payload = _request_payload(request)
    if payload is None:
        result.errors.append(
            _error(
                "request_invalid",
                "dynamic exam selection request must be a mapping",
                "request",
            )
        )
        return result

    university = _optional_text(payload.get("university"))
    if university is None:
        result.errors.append(
            _error("university_required", "university is required", "university")
        )

    course_quotas = _course_quotas(payload.get("course_quotas"), result.errors)
    topic_selections = _topic_selections(
        payload.get("topic_selections"),
        result.errors,
    )
    topic_quotas = _topic_quotas(payload, course_quotas)

    if result.errors:
        return result

    buckets = _quota_buckets(course_quotas, topic_selections, topic_quotas)
    result.total_required = sum(bucket.quota for bucket in buckets)

    pools_by_bucket: dict[_QuotaBucket, list[dict[str, Any]]] = {}
    for bucket in buckets:
        pool = _eligible_pool(
            db_path,
            university=university,
            course=bucket.course,
            topics=bucket.topics,
            subtopics=bucket.subtopics,
        )
        pools_by_bucket[bucket] = pool
        result.total_available += len(pool)
        if len(pool) < bucket.quota:
            result.errors.append(_insufficient_quota_error(bucket, len(pool)))

    if result.errors:
        result.selected_questions = []
        return result

    rng = random.Random(payload.get("random_seed"))
    used_bank_question_ids: set[str] = set()
    selected_rows: list[dict[str, Any]] = []

    for bucket in buckets:
        pool = [
            row
            for row in pools_by_bucket[bucket]
            if row["bank_question_id"] not in used_bank_question_ids
        ]
        if len(pool) < bucket.quota:
            result.errors.append(_insufficient_unique_quota_error(bucket, len(pool)))
            result.selected_questions = []
            return result

        shuffled_pool = list(pool)
        rng.shuffle(shuffled_pool)
        bucket_rows = shuffled_pool[: bucket.quota]
        selected_rows.extend(bucket_rows)
        used_bank_question_ids.update(row["bank_question_id"] for row in bucket_rows)

    result.selected_questions = [
        _selected_question_from_row(position, row)
        for position, row in enumerate(selected_rows, start=1)
    ]
    return result


def _quota_buckets(
    course_quotas: list[dict[str, Any]],
    topic_selections: dict[str, dict[str, Any]],
    topic_quotas: dict[str, dict[str, int]],
) -> list[_QuotaBucket]:
    buckets: list[_QuotaBucket] = []

    for course_quota in course_quotas:
        course = course_quota["course"]
        selected_topics = _selected_topics(topic_selections.get(course))
        selected_subtopics = _selected_subtopics(topic_selections.get(course))
        required_by_topic = topic_quotas.get(course, {})

        if required_by_topic:
            allowed_topics = set(selected_topics)
            for topic, quota in required_by_topic.items():
                topic_filter = (topic,)
                if allowed_topics and topic not in allowed_topics:
                    topic_filter = (NO_SELECTED_TOPIC,)
                buckets.append(
                    _QuotaBucket(
                        course=course,
                        quota=quota,
                        topics=topic_filter,
                        subtopics=tuple(selected_subtopics),
                        topic_label=topic,
                        field=f"topic_quotas.{course}.{topic}",
                    )
                )
            continue

        buckets.append(
            _QuotaBucket(
                course=course,
                quota=course_quota["quota"],
                topics=tuple(selected_topics),
                subtopics=tuple(selected_subtopics),
                field=f"course_quotas.{course}",
            )
        )

    return buckets


def _eligible_pool(
    db_path: str | Path,
    *,
    university: str,
    course: str,
    topics: tuple[str, ...],
    subtopics: tuple[str, ...],
) -> list[dict[str, Any]]:
    rows = list_bank_questions(
        BankQuestionFilters(
            university=university,
            course=course,
            topic=list(topics) or None,
            subtopic=list(subtopics) or None,
        ),
        db_path=db_path,
    )
    return _unique_eligible_rows(rows)


def _unique_eligible_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    unique_rows: list[dict[str, Any]] = []

    for row in rows:
        if _license_status(row) == RESTRICTED_LICENSE_STATUS:
            continue
        bank_question_id = _optional_text(row.get("bank_question_id"))
        if bank_question_id is None or bank_question_id in seen:
            continue
        seen.add(bank_question_id)
        normalized = dict(row)
        normalized["bank_question_id"] = bank_question_id
        if normalized.get("has_correct_answer") is not None:
            normalized["has_correct_answer"] = _optional_bool(
                normalized.get("has_correct_answer")
            )
        unique_rows.append(normalized)

    return unique_rows


def _course_quotas(
    value: Any,
    errors: list[ExamMessage],
) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        entries = [
            {"course": course, "quota": quota}
            for course, quota in value.items()
        ]
    elif isinstance(value, list):
        entries = value
    else:
        errors.append(
            _error(
                "course_quotas_required",
                "dynamic exam request requires course_quotas",
                "course_quotas",
            )
        )
        return []

    quotas: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        field = f"course_quotas[{index}]"
        if not isinstance(entry, dict):
            errors.append(
                _error(
                    "course_quota_invalid",
                    "course quota entry must be a mapping",
                    field,
                )
            )
            continue

        course = _optional_text(entry.get("course"))
        quota = _positive_int(entry.get("quota"))
        if course is None:
            errors.append(
                _error(
                    "course_required",
                    "course is required",
                    f"{field}.course",
                )
            )
            continue
        if quota is None:
            errors.append(
                _error(
                    "course_quota_invalid",
                    "course quota must be a positive integer",
                    f"{field}.quota",
                )
            )
            continue
        if course in seen:
            errors.append(
                _error(
                    "course_quota_duplicate",
                    f"course {course} has duplicate quota entries",
                    field,
                )
            )
            continue

        seen.add(course)
        quotas.append(
            {
                "course": course,
                "quota": quota,
                "allocation": _optional_text(entry.get("allocation")),
                "topics": entry.get("topics"),
            }
        )

    return quotas


def _topic_selections(
    value: Any,
    errors: list[ExamMessage],
) -> dict[str, dict[str, Any]]:
    if value in (None, ""):
        return {}

    if isinstance(value, dict):
        selections: dict[str, dict[str, Any]] = {}
        for course, selection in value.items():
            course_id = _optional_text(course)
            if course_id is None:
                continue
            if not isinstance(selection, dict):
                errors.append(
                    _error(
                        "topic_selection_invalid",
                        "topic selection must be a mapping",
                        f"topic_selections.{course_id}",
                    )
                )
                continue
            selections[course_id] = selection
        return selections

    if isinstance(value, list):
        selections: dict[str, dict[str, Any]] = {}
        for index, selection in enumerate(value):
            field = f"topic_selections[{index}]"
            if not isinstance(selection, dict):
                errors.append(
                    _error(
                        "topic_selection_invalid",
                        "topic selection entry must be a mapping",
                        field,
                    )
                )
                continue
            course = _optional_text(selection.get("course"))
            if course is None:
                errors.append(
                    _error(
                        "topic_selection_course_required",
                        "topic selection entry requires course",
                        f"{field}.course",
                    )
                )
                continue
            selections[course] = selection
        return selections

    errors.append(
        _error(
            "topic_selections_invalid",
            "topic_selections must be a mapping or list",
            "topic_selections",
        )
    )
    return {}


def _topic_quotas(
    payload: dict[str, Any],
    course_quotas: list[dict[str, Any]],
) -> dict[str, dict[str, int]]:
    quotas: dict[str, dict[str, int]] = {}

    for course, entries in _topic_quotas_mapping(payload.get("topic_quotas")).items():
        quota_map = _quota_map(entries)
        if quota_map:
            quotas[course] = quota_map

    for course_quota in course_quotas:
        course = course_quota["course"]
        embedded_quotas = _quota_map(course_quota.get("topics"))
        if (
            course_quota.get("allocation") == TOPIC_QUOTAS_ALLOCATION
            or embedded_quotas
        ) and embedded_quotas:
            quotas[course] = embedded_quotas

    return quotas


def _topic_quotas_mapping(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {}
    return {
        course: entries
        for course, entries in value.items()
        if isinstance(course, str) and course.strip()
    }


def _quota_map(value: Any) -> dict[str, int]:
    if isinstance(value, dict):
        quotas: dict[str, int] = {}
        for raw_topic, raw_quota in value.items():
            topic = _optional_text(raw_topic)
            quota = _positive_int(raw_quota)
            if topic is None or quota is None:
                continue
            quotas[topic] = quota
        return quotas

    if not isinstance(value, list):
        return {}

    quotas: dict[str, int] = {}
    for entry in value:
        if not isinstance(entry, dict):
            continue
        topic = _optional_text(entry.get("topic") or entry.get("id"))
        quota = _positive_int(entry.get("quota"))
        if topic is None or quota is None:
            continue
        quotas[topic] = quota
    return quotas


def _selected_topics(selection: dict[str, Any] | None) -> list[str]:
    if not isinstance(selection, dict):
        return []
    return _selection_ids(selection.get("selected_topics"), keys=("topic", "id"))


def _selected_subtopics(selection: dict[str, Any] | None) -> list[str]:
    if not isinstance(selection, dict):
        return []
    return _selection_ids(
        selection.get("selected_subtopics"),
        keys=("subtopic", "id"),
    )


def _selection_ids(value: Any, *, keys: tuple[str, ...]) -> list[str]:
    if not isinstance(value, list):
        return []

    ids: list[str] = []
    seen: set[str] = set()
    for entry in value:
        if isinstance(entry, dict):
            item = None
            for key in keys:
                item = _optional_text(entry.get(key))
                if item is not None:
                    break
        else:
            item = _optional_text(entry)
        if item is None or item in seen:
            continue
        seen.add(item)
        ids.append(item)
    return ids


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


def _insufficient_quota_error(bucket: _QuotaBucket, available: int) -> ExamMessage:
    if bucket.topics:
        topic_text = bucket.topic_label or ", ".join(bucket.topics)
        return _error(
            "topic_quota_insufficient",
            (
                f"course {bucket.course} topic {topic_text} quota is insufficient: "
                f"requires {bucket.quota} questions but only {available} are available"
            ),
            bucket.field,
        )
    return _error(
        "course_quota_insufficient",
        (
            f"course {bucket.course} quota is insufficient: "
            f"requires {bucket.quota} questions but only {available} are available"
        ),
        bucket.field,
    )


def _insufficient_unique_quota_error(bucket: _QuotaBucket, available: int) -> ExamMessage:
    if bucket.topics:
        topic_text = bucket.topic_label or ", ".join(bucket.topics)
        return _error(
            "topic_quota_insufficient",
            (
                f"course {bucket.course} topic {topic_text} quota is insufficient "
                f"after removing duplicate questions: requires {bucket.quota} "
                f"questions but only {available} are available"
            ),
            bucket.field,
        )
    return _error(
        "course_quota_insufficient",
        (
            f"course {bucket.course} quota is insufficient after removing duplicate "
            f"questions: requires {bucket.quota} questions but only {available} "
            "are available"
        ),
        bucket.field,
    )


def _request_payload(request: Any) -> dict[str, Any] | None:
    if hasattr(request, "to_dict"):
        request = request.to_dict()
    if not isinstance(request, dict):
        return None
    return {str(key): value for key, value in request.items()}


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


def _none_if_blank(value: Any) -> Any:
    if isinstance(value, str) and not value.strip():
        return None
    return value


def _positive_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    if number <= 0:
        return None
    return number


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


def _error(code: str, message: str, field: str) -> ExamMessage:
    return ExamMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "DynamicExamQuotaSelectionResult",
    "TOPIC_QUOTAS_ALLOCATION",
    "select_dynamic_exam_questions",
]
