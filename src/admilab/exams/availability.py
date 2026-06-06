"""Aggregated availability service for dynamic exam requests."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

from admilab.bank.repository import DEFAULT_BANK_DB_PATH

from .models import ExamMessage


RESTRICTED_LICENSE_STATUS = "restricted"
TOPIC_QUOTAS_ALLOCATION = "topic_quotas"


def calculate_dynamic_exam_availability(
    request: Any,
    *,
    db_path: str | Path = DEFAULT_BANK_DB_PATH,
) -> dict[str, Any]:
    """Return aggregated question availability for a dynamic exam request."""

    payload = _request_payload(request)
    errors: list[ExamMessage] = []
    warnings: list[ExamMessage] = []

    if payload is None:
        errors.append(
            _error(
                "request_invalid",
                "dynamic exam availability request must be a mapping",
                "request",
            )
        )
        return _report([], 0, 0, errors, warnings)

    university = _optional_text(payload.get("university"))
    if university is None:
        errors.append(
            _error("university_required", "university is required", "university")
        )

    course_quotas = _course_quotas(payload.get("course_quotas"), errors)
    selections = _topic_selections(payload.get("topic_selections"), errors)
    topic_quotas = _topic_quotas(payload, course_quotas)

    courses: list[dict[str, Any]] = []
    total_required = 0
    total_available = 0

    if errors:
        return _report(courses, total_required, total_available, errors, warnings)

    for index, quota_entry in enumerate(course_quotas):
        course = quota_entry["course"]
        quota = quota_entry["quota"]
        selection = selections.get(course)
        topics = _selected_topics(selection)
        subtopics = _selected_subtopics(selection)
        required_by_topic = topic_quotas.get(course, {})

        if selection is None:
            warnings.append(
                _warning(
                    "topic_selection_missing",
                    f"course {course} has no topic selection; counting all topics",
                    f"topic_selections.{course}",
                )
            )

        available = _count_questions(
            db_path,
            university=university,
            course=course,
            topics=topics,
            subtopics=subtopics,
        )
        topic_reports = _topic_reports(
            db_path,
            university=university,
            course=course,
            selected_topics=topics,
            selected_subtopics=subtopics,
            required_by_topic=required_by_topic,
        )

        if required_by_topic:
            _validate_topic_quotas(
                course,
                topic_reports,
                required_by_topic,
                errors,
                warnings,
            )

        can_fill_quota = available >= quota
        if not can_fill_quota:
            errors.append(
                _error(
                    "course_quota_insufficient",
                    (
                        f"course {course} requires {quota} questions "
                        f"but only {available} are available"
                    ),
                    f"course_quotas[{index}].quota",
                )
            )
            warnings.append(
                _warning(
                    "course_availability_low",
                    f"course {course} is below the required quota",
                    f"courses.{course}",
                )
            )

        courses.append(
            {
                "course": course,
                "quota": quota,
                "available": available,
                "can_fill_quota": can_fill_quota,
                "topics": topic_reports,
            }
        )
        total_required += quota
        total_available += available

    return _report(courses, total_required, total_available, errors, warnings)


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

    course_quotas: list[dict[str, Any]] = []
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
                _error("course_required", "course is required", f"{field}.course")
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
        course_quotas.append(
            {
                "course": course,
                "quota": quota,
                "allocation": _optional_text(entry.get("allocation")),
                "topics": entry.get("topics"),
            }
        )

    return course_quotas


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
        selections = {}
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
        quotas[course] = _quota_map(entries)

    for course_quota in course_quotas:
        if course_quota.get("allocation") != TOPIC_QUOTAS_ALLOCATION:
            continue
        course = course_quota["course"]
        embedded_quotas = _quota_map(course_quota.get("topics"))
        if embedded_quotas:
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


def _selected_topics(selection: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not isinstance(selection, dict):
        return []
    raw_topics = selection.get("selected_topics")
    if not isinstance(raw_topics, list):
        return []

    topics: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, entry in enumerate(raw_topics):
        if not isinstance(entry, dict):
            continue
        topic = _optional_text(entry.get("topic") or entry.get("id"))
        if topic is None or topic in seen:
            continue
        seen.add(topic)
        topics.append(
            {
                "topic": topic,
                "order": _order_value(entry.get("order"), fallback=index),
            }
        )
    return topics


def _selected_subtopics(selection: dict[str, Any] | None) -> list[dict[str, Any]]:
    if not isinstance(selection, dict):
        return []
    raw_subtopics = selection.get("selected_subtopics")
    if not isinstance(raw_subtopics, list):
        return []

    subtopics: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, entry in enumerate(raw_subtopics):
        if not isinstance(entry, dict):
            continue
        subtopic = _optional_text(entry.get("subtopic") or entry.get("id"))
        if subtopic is None or subtopic in seen:
            continue
        seen.add(subtopic)
        subtopics.append(
            {
                "subtopic": subtopic,
                "order": _order_value(entry.get("order"), fallback=index),
            }
        )
    return subtopics


def _topic_reports(
    db_path: str | Path,
    *,
    university: str,
    course: str,
    selected_topics: list[dict[str, Any]],
    selected_subtopics: list[dict[str, Any]],
    required_by_topic: dict[str, int],
) -> list[dict[str, Any]]:
    topics_for_report = selected_topics

    if not topics_for_report and required_by_topic:
        topics_for_report = [
            {"topic": topic, "order": index}
            for index, topic in enumerate(required_by_topic)
        ]

    topic_reports: list[dict[str, Any]] = []
    for topic in topics_for_report:
        topic_id = topic["topic"]
        item: dict[str, Any] = {
            "topic": topic_id,
            "available": _count_questions(
                db_path,
                university=university,
                course=course,
                topics=[topic],
                subtopics=selected_subtopics,
            ),
        }
        if topic.get("order") is not None:
            item["order"] = topic.get("order")
        if topic_id in required_by_topic:
            item["quota_required"] = required_by_topic[topic_id]
        if selected_subtopics:
            item["subtopics"] = _subtopic_reports(
                db_path,
                university=university,
                course=course,
                topic=topic,
                selected_subtopics=selected_subtopics,
            )
        topic_reports.append(item)

    reported_topics = {topic["topic"] for topic in topic_reports}
    for index, topic_id in enumerate(required_by_topic):
        if topic_id in reported_topics:
            continue
        topic_reports.append(
            {
                "topic": topic_id,
                "order": index,
                "available": 0,
                "quota_required": required_by_topic[topic_id],
            }
        )

    return topic_reports


def _subtopic_reports(
    db_path: str | Path,
    *,
    university: str,
    course: str,
    topic: dict[str, Any],
    selected_subtopics: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    reports: list[dict[str, Any]] = []
    for subtopic in selected_subtopics:
        item = {
            "subtopic": subtopic["subtopic"],
            "available": _count_questions(
                db_path,
                university=university,
                course=course,
                topics=[topic],
                subtopics=[subtopic],
            ),
        }
        if subtopic.get("order") is not None:
            item["order"] = subtopic.get("order")
        reports.append(item)
    return reports


def _validate_topic_quotas(
    course: str,
    topic_reports: list[dict[str, Any]],
    required_by_topic: dict[str, int],
    errors: list[ExamMessage],
    warnings: list[ExamMessage],
) -> None:
    available_by_topic = {
        report["topic"]: int(report.get("available") or 0)
        for report in topic_reports
    }

    for topic, quota in required_by_topic.items():
        available = available_by_topic.get(topic, 0)
        if available >= quota:
            continue
        errors.append(
            _error(
                "topic_quota_insufficient",
                (
                    f"course {course} topic {topic} requires {quota} questions "
                    f"but only {available} are available"
                ),
                f"topic_quotas.{course}.{topic}",
            )
        )
        warnings.append(
            _warning(
                "topic_availability_low",
                f"course {course} topic {topic} is below the required quota",
                f"topics.{course}.{topic}",
            )
        )


def _count_questions(
    db_path: str | Path,
    *,
    university: str,
    course: str,
    topics: list[dict[str, Any]],
    subtopics: list[dict[str, Any]],
) -> int:
    clauses = [
        "review_status = ?",
        "bank_status = ?",
        "(license_status IS NULL OR LOWER(TRIM(license_status)) != ?)",
        "university = ?",
        "course = ?",
    ]
    params: list[Any] = [
        "approved",
        "active",
        RESTRICTED_LICENSE_STATUS,
        university,
        course,
    ]

    topic_ids = [topic["topic"] for topic in topics]
    if topic_ids:
        placeholders = ", ".join("?" for _item in topic_ids)
        clauses.append(f"topic IN ({placeholders})")
        params.extend(topic_ids)

    subtopic_ids = [subtopic["subtopic"] for subtopic in subtopics]
    if subtopic_ids:
        placeholders = ", ".join("?" for _item in subtopic_ids)
        clauses.append(f"subtopic IN ({placeholders})")
        params.extend(subtopic_ids)

    query = f"SELECT COUNT(*) FROM questions WHERE {' AND '.join(clauses)}"
    with closing(sqlite3.connect(Path(db_path))) as connection:
        cursor = connection.execute(query, params)
        return int(cursor.fetchone()[0])


def _report(
    courses: list[dict[str, Any]],
    total_required: int,
    total_available: int,
    errors: list[ExamMessage],
    warnings: list[ExamMessage],
) -> dict[str, Any]:
    return {
        "can_generate": not errors,
        "total_required": total_required,
        "total_available": total_available,
        "courses": courses,
        "errors": [error.to_dict() for error in errors],
        "warnings": [warning.to_dict() for warning in warnings],
    }


def _request_payload(request: Any) -> dict[str, Any] | None:
    if hasattr(request, "to_dict"):
        request = request.to_dict()
    if not isinstance(request, dict):
        return None
    return {str(key): value for key, value in request.items()}


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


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


def _order_value(value: Any, *, fallback: int) -> Any:
    if value is None:
        return fallback
    try:
        return int(value)
    except (TypeError, ValueError):
        return value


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
    "calculate_dynamic_exam_availability",
]
