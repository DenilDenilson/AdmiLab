from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from admilab.exams.availability import calculate_dynamic_exam_availability
from admilab.exams.dynamic_request import build_dynamic_exam_request
from admilab.public_catalog import build_public_catalog

from .codec import (
    PublicCodeError,
    decode_public_code,
    encode_compact_public_selection,
)
from .contract import DEFAULT_CODE_VERSION


def encode_public_selection_request(
    payload: dict[str, Any],
    *,
    taxonomy_path: str | Path,
    profiles_path: str | Path,
) -> dict[str, Any]:
    selection = _selection_with_current_versions(
        payload,
        taxonomy_path=taxonomy_path,
        profiles_path=profiles_path,
    )
    code = encode_compact_public_selection(
        selection,
        taxonomy_path=taxonomy_path,
        profiles_path=profiles_path,
    )
    return {
        "code": code,
        "version": DEFAULT_CODE_VERSION,
        "preview_url": f"/api/codes/{code}/preview",
    }


def build_public_code_preview(
    code: str,
    *,
    taxonomy_path: str | Path,
    profiles_path: str | Path,
    bank_db_path: str | Path | None = None,
) -> dict[str, Any]:
    decoded = decode_public_code(
        code,
        taxonomy_path=taxonomy_path,
        profiles_path=profiles_path,
    )
    taxonomy = _load_yaml_mapping(taxonomy_path)
    profiles = _load_yaml_mapping(profiles_path)
    catalog = build_public_catalog(
        taxonomy_path=taxonomy_path,
        profiles_path=profiles_path,
    )
    warnings = _version_warnings(decoded, taxonomy=taxonomy, profiles=profiles)

    dynamic_payload = _dynamic_payload_from_code(decoded)
    request_result = build_dynamic_exam_request(dynamic_payload, profiles, taxonomy)
    request = _request_payload(request_result.get("request"))
    errors = _messages(request_result.get("errors"))
    warnings.extend(_messages(request_result.get("warnings")))
    if not request_result.get("ok") or request is None:
        return {
            "ok": False,
            "code": code.strip().upper(),
            "selection": decoded,
            "errors": errors,
            "warnings": warnings,
        }

    availability = _availability_snapshot(request, bank_db_path)
    if isinstance(availability, dict):
        warnings.extend(_messages(availability.get("warnings")))
        errors.extend(_messages(availability.get("errors")))

    university = _catalog_university(catalog, decoded["university"])
    exam = _catalog_exam(university, decoded["exam_type"])
    return {
        "ok": not errors,
        "code": code.strip().upper(),
        "selection": decoded,
        "university": {
            "id": decoded["university"],
            "label": university.get("label") or decoded["university"],
        },
        "exam": {
            "id": decoded["exam_type"],
            "label": exam.get("label") or decoded["exam_type"],
        },
        "courses": _preview_courses(decoded, request, exam),
        "total_questions": request.get("total_questions") or request.get("total_quota"),
        "can_generate": (
            bool(availability.get("can_generate"))
            if isinstance(availability, dict)
            else None
        ),
        "availability": availability,
        "errors": errors,
        "warnings": warnings,
    }


def _selection_with_current_versions(
    payload: dict[str, Any],
    *,
    taxonomy_path: str | Path,
    profiles_path: str | Path,
) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise PublicCodeError("selection_invalid", "selection payload must be a mapping")
    taxonomy = _load_yaml_mapping(taxonomy_path)
    profiles = _load_yaml_mapping(profiles_path)
    selection = dict(payload)
    selection.setdefault("version", DEFAULT_CODE_VERSION)
    selection.setdefault("taxonomy_version", _version(taxonomy))
    selection.setdefault("profiles_version", _version(profiles))
    return selection


def _dynamic_payload_from_code(decoded: dict[str, Any]) -> dict[str, Any]:
    return {
        "university": decoded["university"],
        "exam_type": decoded["exam_type"],
        "include_answer_key": True,
        "topic_selections": [
            _dynamic_topic_selection(selection)
            for selection in decoded["course_selections"]
        ],
    }


def _dynamic_topic_selection(selection: dict[str, Any]) -> dict[str, Any]:
    mode = selection["mode"]
    payload = {
        "course": selection["course"],
        "mode": mode,
    }
    if mode == "topic_range":
        payload["from_topic"] = selection["from_topic"]
        payload["to_topic"] = selection["to_topic"]
    if mode == "explicit_topics":
        payload["topics"] = list(selection["topics"])
    return payload


def _preview_courses(
    decoded: dict[str, Any],
    request: dict[str, Any],
    exam: dict[str, Any],
) -> list[dict[str, Any]]:
    catalog_courses = {
        course["id"]: course
        for course in _list(exam.get("courses"))
        if isinstance(course, dict) and isinstance(course.get("id"), str)
    }
    selections = {
        selection["course"]: selection
        for selection in decoded["course_selections"]
    }
    request_selections = {
        selection["course"]: selection
        for selection in _list(request.get("topic_selections"))
        if isinstance(selection, dict) and isinstance(selection.get("course"), str)
    }
    courses: list[dict[str, Any]] = []
    for quota in _list(request.get("course_quotas")):
        if not isinstance(quota, dict):
            continue
        course_id = quota.get("course")
        if not isinstance(course_id, str):
            continue
        selection = selections.get(course_id, {"mode": "all_topics"})
        request_selection = request_selections.get(course_id, {})
        catalog_course = catalog_courses.get(course_id, {})
        courses.append(
            {
                "id": course_id,
                "label": catalog_course.get("label") or course_id,
                "quota": quota.get("quota"),
                "mode": selection.get("mode"),
                "from_topic": selection.get("from_topic"),
                "to_topic": selection.get("to_topic"),
                "topics": _preview_topics(request_selection, catalog_course),
            }
        )
    return courses


def _preview_topics(
    request_selection: dict[str, Any],
    catalog_course: dict[str, Any],
) -> list[dict[str, Any]]:
    labels = {
        topic["id"]: topic.get("label") or topic["id"]
        for topic in _list(catalog_course.get("topics"))
        if isinstance(topic, dict) and isinstance(topic.get("id"), str)
    }
    topics: list[dict[str, Any]] = []
    for topic in _list(request_selection.get("selected_topics")):
        if not isinstance(topic, dict):
            continue
        topic_id = topic.get("id") or topic.get("topic")
        if not isinstance(topic_id, str):
            continue
        topics.append(
            {
                "id": topic_id,
                "label": labels.get(topic_id, topic_id),
            }
        )
    return topics


def _availability_snapshot(
    request: dict[str, Any],
    bank_db_path: str | Path | None,
) -> dict[str, Any] | None:
    if bank_db_path is None or not Path(bank_db_path).is_file():
        return None
    return calculate_dynamic_exam_availability(request, db_path=bank_db_path)


def _version_warnings(
    decoded: dict[str, Any],
    *,
    taxonomy: dict[str, Any],
    profiles: dict[str, Any],
) -> list[dict[str, str]]:
    warnings: list[dict[str, str]] = []
    expected = {
        "taxonomy_version": _version(taxonomy),
        "profiles_version": _version(profiles),
    }
    for field, current_version in expected.items():
        if decoded.get(field) != current_version:
            warnings.append(
                {
                    "code": f"{field}_mismatch",
                    "message": (
                        f"code uses {field}={decoded.get(field)} but current "
                        f"value is {current_version}"
                    ),
                    "field": field,
                }
            )
    return warnings


def _catalog_university(catalog: dict[str, Any], university_id: str) -> dict[str, Any]:
    for university in _list(catalog.get("universities")):
        if isinstance(university, dict) and university.get("id") == university_id:
            return university
    return {"id": university_id, "label": university_id, "exams": []}


def _catalog_exam(university: dict[str, Any], exam_id: str) -> dict[str, Any]:
    for exam in _list(university.get("exams")):
        if isinstance(exam, dict) and exam.get("id") == exam_id:
            return exam
    return {"id": exam_id, "label": exam_id, "courses": []}


def _request_payload(value: Any) -> dict[str, Any] | None:
    if hasattr(value, "to_dict"):
        value = value.to_dict()
    if isinstance(value, dict):
        return value
    return None


def _load_yaml_mapping(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)
    if isinstance(payload, dict):
        return payload
    return {}


def _version(payload: dict[str, Any]) -> int:
    for key in ("version", "schema_version"):
        value = payload.get(key)
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            return value
    return 1


def _messages(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _list(value: Any) -> list[Any]:
    if isinstance(value, list):
        return value
    return []
