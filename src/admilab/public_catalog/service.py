from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from admilab.exams.profiles import load_exam_profiles


SUPPORTED_SELECTION_MODES = ["all_topics", "topic_range", "explicit_topics"]


def build_public_catalog(
    *,
    taxonomy_path: str | Path,
    profiles_path: str | Path,
) -> dict[str, Any]:
    taxonomy = _load_yaml_mapping(taxonomy_path)
    profiles = _load_validated_profiles(taxonomy_path, profiles_path)
    universities = profiles.get("universities")
    if not isinstance(universities, dict):
        universities = {}

    return {
        "universities": [
            _public_university(university_id, university, taxonomy)
            for university_id, university in universities.items()
        ]
    }


def _load_validated_profiles(
    taxonomy_path: str | Path,
    profiles_path: str | Path,
) -> dict[str, Any]:
    result = load_exam_profiles(
        profiles_path,
        taxonomy_path=taxonomy_path,
    )
    if not result.get("ok"):
        raise ValueError(f"Invalid exam profiles: {result.get('errors')}")

    profiles = result.get("profiles")
    if isinstance(profiles, dict):
        return profiles
    return {}


def _load_yaml_mapping(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)
    if isinstance(payload, dict):
        return payload
    return {}


def _public_university(
    university_id: str,
    payload: Any,
    taxonomy: dict[str, Any],
) -> dict[str, Any]:
    data = payload if isinstance(payload, dict) else {}
    exams = data.get("exams")
    if not isinstance(exams, dict):
        exams = {}

    return {
        "id": str(university_id),
        "label": _text(data.get("label")) or str(university_id),
        "exams": [
            _public_exam(exam_id, exam, taxonomy)
            for exam_id, exam in exams.items()
        ],
    }


def _public_exam(
    exam_id: str,
    payload: Any,
    taxonomy: dict[str, Any],
) -> dict[str, Any]:
    data = payload if isinstance(payload, dict) else {}
    courses = [
        _public_course(course_entry, taxonomy)
        for course_entry in _list(data.get("courses"))
    ]
    return {
        "id": str(exam_id),
        "label": _text(data.get("label")) or str(exam_id),
        "exam_kind": _text(data.get("exam_kind")),
        "mode": _text(data.get("mode")),
        "total_questions": sum(_int(course.get("quota")) or 0 for course in courses),
        "courses": courses,
    }


def _public_course(
    profile_entry: Any,
    taxonomy: dict[str, Any],
) -> dict[str, Any]:
    entry = profile_entry if isinstance(profile_entry, dict) else {}
    course_id = _text(entry.get("course")) or ""
    taxonomy_course = _taxonomy_course(taxonomy, course_id)

    course: dict[str, Any] = {
        "id": course_id,
        "label": _text(taxonomy_course.get("name")) or course_id,
        "quota": _course_quota(entry),
        "selection_modes": list(SUPPORTED_SELECTION_MODES),
        "topics": _public_course_topics(entry, taxonomy_course),
    }
    allocation = _text(entry.get("allocation"))
    if allocation is not None:
        course["allocation"] = allocation
    return course


def _public_course_topics(
    profile_entry: dict[str, Any],
    taxonomy_course: dict[str, Any],
) -> list[dict[str, Any]]:
    if profile_entry.get("allocation") == "topic_quotas":
        return [
            _public_topic(topic_entry.get("topic"), taxonomy_course, topic_entry)
            for topic_entry in _list(profile_entry.get("topics"))
            if isinstance(topic_entry, dict)
        ]

    topics = taxonomy_course.get("topics")
    if not isinstance(topics, dict):
        return []
    return [
        _public_topic(topic_id, taxonomy_course)
        for topic_id, _ in _ordered_items(topics)
    ]


def _public_topic(
    topic_id: Any,
    taxonomy_course: dict[str, Any],
    profile_topic: dict[str, Any] | None = None,
) -> dict[str, Any]:
    public_id = str(topic_id)
    taxonomy_topic = _taxonomy_topic(taxonomy_course, public_id)
    topic: dict[str, Any] = {
        "id": public_id,
        "label": _text(taxonomy_topic.get("name")) or public_id,
        "order": taxonomy_topic.get("order"),
        "subtopics": _public_subtopics(taxonomy_topic),
    }

    if profile_topic is not None:
        topic["quota"] = _int(profile_topic.get("quota")) or 0
    return topic


def _public_subtopics(taxonomy_topic: dict[str, Any]) -> list[dict[str, Any]]:
    subtopics = taxonomy_topic.get("subtopics")
    if not isinstance(subtopics, dict):
        return []

    return [
        _public_subtopic(subtopic_id, subtopic)
        for subtopic_id, subtopic in _ordered_items(subtopics)
    ]


def _public_subtopic(subtopic_id: str, payload: Any) -> dict[str, Any]:
    data = payload if isinstance(payload, dict) else {}
    subtopic = {
        "id": str(subtopic_id),
        "label": _text(data.get("name")) or str(subtopic_id),
    }
    if "order" in data:
        subtopic["order"] = data.get("order")
    return subtopic


def _taxonomy_course(taxonomy: dict[str, Any], course_id: str) -> dict[str, Any]:
    courses = taxonomy.get("courses")
    if not isinstance(courses, dict):
        return {}
    course = courses.get(course_id)
    if isinstance(course, dict):
        return course
    return {}


def _taxonomy_topic(taxonomy_course: dict[str, Any], topic_id: str) -> dict[str, Any]:
    topics = taxonomy_course.get("topics")
    if not isinstance(topics, dict):
        return {}
    topic = topics.get(topic_id)
    if isinstance(topic, dict):
        return topic
    return {}


def _course_quota(profile_entry: dict[str, Any]) -> int:
    quota = _int(profile_entry.get("quota"))
    if quota is not None:
        return quota

    return sum(
        _int(topic.get("quota")) or 0
        for topic in _list(profile_entry.get("topics"))
        if isinstance(topic, dict)
    )


def _ordered_items(payload: dict[str, Any]) -> list[tuple[str, Any]]:
    return sorted(
        payload.items(),
        key=lambda item: (
            _int(item[1].get("order")) if isinstance(item[1], dict) else None
        )
        or 10**9,
    )


def _list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    return []


def _int(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    return None


def _text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None
