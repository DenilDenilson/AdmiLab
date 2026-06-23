"""Helpers for taxonomy topic order and inclusive ranges."""

from __future__ import annotations

from typing import Any

from .models import ExamMessage


def get_ordered_topics(taxonomy: dict[str, Any], course: str) -> dict[str, Any]:
    """Return course topics sorted by taxonomy order."""

    errors: list[ExamMessage] = []
    warnings: list[ExamMessage] = []

    topics = _course_topics(taxonomy, course, errors)
    if topics is None:
        return _result(errors, warnings, topics=[])

    _validate_ordered_mapping(
        topics,
        item_kind="topic",
        parent_label=f"course {course}",
        field=f"courses.{course}.topics",
        errors=errors,
    )
    if errors:
        return _result(errors, warnings, topics=[])

    return _result(
        errors,
        warnings,
        topics=_ordered_payloads(topics, id_key="topic"),
    )


def get_ordered_subtopics(
    taxonomy: dict[str, Any],
    course: str,
    topic: str,
) -> dict[str, Any]:
    """Return topic subtopics sorted by taxonomy order."""

    errors: list[ExamMessage] = []
    warnings: list[ExamMessage] = []

    subtopics = _topic_subtopics(taxonomy, course, topic, errors)
    if subtopics is None:
        return _result(errors, warnings, subtopics=[])

    _validate_ordered_mapping(
        subtopics,
        item_kind="subtopic",
        parent_label=f"topic {topic}",
        field=f"courses.{course}.topics.{topic}.subtopics",
        errors=errors,
    )
    if errors:
        return _result(errors, warnings, subtopics=[])

    return _result(
        errors,
        warnings,
        subtopics=_ordered_payloads(subtopics, id_key="subtopic"),
    )


def build_topic_range(
    taxonomy: dict[str, Any],
    course: str,
    from_topic: str,
    to_topic: str,
) -> dict[str, Any]:
    """Build an inclusive topic range within one course."""

    errors: list[ExamMessage] = []
    warnings: list[ExamMessage] = []

    topics = _course_topics(taxonomy, course, errors)
    if topics is None:
        return _result(errors, warnings, topics=[])

    _validate_topic_exists(topics, from_topic, course, "from_topic", errors)
    _validate_topic_exists(topics, to_topic, course, "to_topic", errors)
    _validate_ordered_mapping(
        topics,
        item_kind="topic",
        parent_label=f"course {course}",
        field=f"courses.{course}.topics",
        errors=errors,
    )
    if errors:
        return _result(errors, warnings, topics=[])

    ordered_topics = _ordered_payloads(topics, id_key="topic")
    selected_topics = _inclusive_range(
        ordered_topics,
        from_id=from_topic,
        to_id=to_topic,
        item_kind="topic",
        errors=errors,
    )

    return _result(errors, warnings, topics=selected_topics)


def build_subtopic_range(
    taxonomy: dict[str, Any],
    course: str,
    topic: str,
    from_subtopic: str,
    to_subtopic: str,
) -> dict[str, Any]:
    """Build an inclusive subtopic range inside one topic."""

    errors: list[ExamMessage] = []
    warnings: list[ExamMessage] = []

    subtopics = _topic_subtopics(taxonomy, course, topic, errors)
    if subtopics is None:
        return _result(errors, warnings, subtopics=[])

    _validate_subtopic_exists(
        subtopics,
        from_subtopic,
        topic,
        "from_subtopic",
        errors,
    )
    _validate_subtopic_exists(
        subtopics,
        to_subtopic,
        topic,
        "to_subtopic",
        errors,
    )
    _validate_ordered_mapping(
        subtopics,
        item_kind="subtopic",
        parent_label=f"topic {topic}",
        field=f"courses.{course}.topics.{topic}.subtopics",
        errors=errors,
    )
    if errors:
        return _result(errors, warnings, subtopics=[])

    ordered_subtopics = _ordered_payloads(subtopics, id_key="subtopic")
    selected_subtopics = _inclusive_range(
        ordered_subtopics,
        from_id=from_subtopic,
        to_id=to_subtopic,
        item_kind="subtopic",
        errors=errors,
    )

    return _result(errors, warnings, subtopics=selected_subtopics)


def validate_topic_orders(
    taxonomy: dict[str, Any],
    courses: list[str] | tuple[str, ...] | set[str] | str | None = None,
) -> dict[str, Any]:
    """Validate topic order presence and uniqueness by course."""

    errors: list[ExamMessage] = []
    warnings: list[ExamMessage] = []
    taxonomy_courses = _taxonomy_courses(taxonomy, errors)
    if taxonomy_courses is None:
        return _result(errors, warnings)

    course_ids = _course_ids_for_validation(taxonomy_courses, courses)
    for course in course_ids:
        topics = _course_topics_from_courses(taxonomy_courses, course, errors)
        if topics is None:
            continue
        _validate_ordered_mapping(
            topics,
            item_kind="topic",
            parent_label=f"course {course}",
            field=f"courses.{course}.topics",
            errors=errors,
        )

    return _result(errors, warnings)


def validate_subtopic_orders(
    taxonomy: dict[str, Any],
    course: str,
    topic: str,
) -> dict[str, Any]:
    """Validate subtopic order presence and uniqueness within a topic."""

    errors: list[ExamMessage] = []
    warnings: list[ExamMessage] = []

    subtopics = _topic_subtopics(taxonomy, course, topic, errors)
    if subtopics is None:
        return _result(errors, warnings)

    _validate_ordered_mapping(
        subtopics,
        item_kind="subtopic",
        parent_label=f"topic {topic}",
        field=f"courses.{course}.topics.{topic}.subtopics",
        errors=errors,
    )

    return _result(errors, warnings)


def _taxonomy_courses(
    taxonomy: dict[str, Any],
    errors: list[ExamMessage],
) -> dict[str, Any] | None:
    if not isinstance(taxonomy, dict):
        errors.append(
            _error("taxonomy_invalid", "taxonomy must be a mapping", "taxonomy")
        )
        return None

    courses = taxonomy.get("courses")
    if not isinstance(courses, dict):
        errors.append(
            _error(
                "courses_required",
                "taxonomy courses must be a mapping",
                "courses",
            )
        )
        return None
    return courses


def _course_topics(
    taxonomy: dict[str, Any],
    course: str,
    errors: list[ExamMessage],
) -> dict[str, Any] | None:
    courses = _taxonomy_courses(taxonomy, errors)
    if courses is None:
        return None
    return _course_topics_from_courses(courses, course, errors)


def _course_topics_from_courses(
    courses: dict[str, Any],
    course: str,
    errors: list[ExamMessage],
) -> dict[str, Any] | None:
    course_payload = courses.get(course)
    if course_payload is None:
        errors.append(
            _error(
                "course_unknown",
                f"course {course} does not exist in taxonomy",
                f"courses.{course}",
            )
        )
        return None

    if not isinstance(course_payload, dict):
        errors.append(
            _error(
                "course_invalid",
                f"course {course} must be a mapping",
                f"courses.{course}",
            )
        )
        return None

    topics = course_payload.get("topics")
    if not isinstance(topics, dict):
        errors.append(
            _error(
                "topics_required",
                f"course {course} topics must be a mapping",
                f"courses.{course}.topics",
            )
        )
        return None

    return topics


def _topic_subtopics(
    taxonomy: dict[str, Any],
    course: str,
    topic: str,
    errors: list[ExamMessage],
) -> dict[str, Any] | None:
    topics = _course_topics(taxonomy, course, errors)
    if topics is None:
        return None

    topic_payload = topics.get(topic)
    if topic_payload is None:
        errors.append(
            _error(
                "topic_unknown",
                f"topic {topic} does not exist under course {course}",
                f"courses.{course}.topics.{topic}",
            )
        )
        return None

    if not isinstance(topic_payload, dict):
        errors.append(
            _error(
                "topic_invalid",
                f"topic {topic} must be a mapping",
                f"courses.{course}.topics.{topic}",
            )
        )
        return None

    subtopics = topic_payload.get("subtopics")
    if not isinstance(subtopics, dict):
        errors.append(
            _error(
                "subtopics_required",
                f"topic {topic} subtopics must be a mapping",
                f"courses.{course}.topics.{topic}.subtopics",
            )
        )
        return None

    return subtopics


def _validate_ordered_mapping(
    items: dict[str, Any],
    *,
    item_kind: str,
    parent_label: str,
    field: str,
    errors: list[ExamMessage],
) -> None:
    seen_orders: dict[int | float, str] = {}

    for item_id, item_payload in items.items():
        item_field = f"{field}.{item_id}"
        if not isinstance(item_payload, dict):
            errors.append(
                _error(
                    f"{item_kind}_invalid",
                    f"{item_kind} {item_id} in {parent_label} must be a mapping",
                    item_field,
                )
            )
            continue

        if "order" not in item_payload:
            errors.append(
                _error(
                    f"{item_kind}_order_missing",
                    f"{item_kind} {item_id} in {parent_label} is missing order",
                    f"{item_field}.order",
                )
            )
            continue

        order = item_payload["order"]
        if not _is_numeric_order(order):
            errors.append(
                _error(
                    f"{item_kind}_order_invalid",
                    f"{item_kind} {item_id} in {parent_label} has non-numeric order",
                    f"{item_field}.order",
                )
            )
            continue

        previous_item = seen_orders.get(order)
        if previous_item is not None:
            errors.append(
                _error(
                    f"{item_kind}_order_duplicate",
                    (
                        f"duplicate order {order} in {parent_label}: "
                        f"{previous_item} and {item_id}"
                    ),
                    f"{item_field}.order",
                )
            )
            continue

        seen_orders[order] = str(item_id)


def _validate_topic_exists(
    topics: dict[str, Any],
    topic: str,
    course: str,
    field: str,
    errors: list[ExamMessage],
) -> None:
    if topic not in topics:
        errors.append(
            _error(
                "topic_unknown",
                f"{field} {topic} does not exist under course {course}",
                field,
            )
        )


def _validate_subtopic_exists(
    subtopics: dict[str, Any],
    subtopic: str,
    topic: str,
    field: str,
    errors: list[ExamMessage],
) -> None:
    if subtopic not in subtopics:
        errors.append(
            _error(
                "subtopic_unknown",
                f"{field} {subtopic} does not exist under topic {topic}",
                field,
            )
        )


def _inclusive_range(
    ordered_items: list[dict[str, Any]],
    *,
    from_id: str,
    to_id: str,
    item_kind: str,
    errors: list[ExamMessage],
) -> list[dict[str, Any]]:
    from_item = _find_item(ordered_items, from_id)
    to_item = _find_item(ordered_items, to_id)
    if from_item is None or to_item is None:
        return []

    if from_item["order"] > to_item["order"]:
        errors.append(
            _error(
                f"{item_kind}_range_invalid",
                (
                    f"from {item_kind} order must be <= to {item_kind} order: "
                    f"{from_id} ({from_item['order']}) > {to_id} ({to_item['order']})"
                ),
                "order",
            )
        )
        return []

    return [
        item
        for item in ordered_items
        if from_item["order"] <= item["order"] <= to_item["order"]
    ]


def _find_item(
    ordered_items: list[dict[str, Any]],
    item_id: str,
) -> dict[str, Any] | None:
    for item in ordered_items:
        if item["id"] == item_id:
            return item
    return None


def _ordered_payloads(
    items: dict[str, Any],
    *,
    id_key: str,
) -> list[dict[str, Any]]:
    ordered_items = sorted(
        items.items(),
        key=lambda item: item[1]["order"],
    )
    return [
        _item_payload(item_id, item_payload, id_key)
        for item_id, item_payload in ordered_items
    ]


def _item_payload(
    item_id: str,
    item_payload: dict[str, Any],
    id_key: str,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "id": str(item_id),
        id_key: str(item_id),
        "order": item_payload["order"],
    }
    name = item_payload.get("name")
    if isinstance(name, str) and name.strip():
        payload["name"] = name
    return payload


def _course_ids_for_validation(
    taxonomy_courses: dict[str, Any],
    courses: list[str] | tuple[str, ...] | set[str] | str | None,
) -> list[str]:
    if courses is None:
        return [str(course_id) for course_id in taxonomy_courses]
    if isinstance(courses, str):
        return [courses]
    return [str(course_id) for course_id in courses]


def _is_numeric_order(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _result(
    errors: list[ExamMessage],
    warnings: list[ExamMessage],
    **payload: Any,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "ok": not errors,
        "errors": [error.to_dict() for error in errors],
        "warnings": [warning.to_dict() for warning in warnings],
    }
    result.update(payload)
    return result


def _error(code: str, message: str, field: str) -> ExamMessage:
    return ExamMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "build_subtopic_range",
    "build_topic_range",
    "get_ordered_subtopics",
    "get_ordered_topics",
    "validate_subtopic_orders",
    "validate_topic_orders",
]
