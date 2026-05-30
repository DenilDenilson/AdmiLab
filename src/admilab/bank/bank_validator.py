"""Pure validation for reviewed candidates entering the question bank."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import BankMessage, BankQuestionResult


IMPORTABLE_REVIEW_STATUS = "approved"
SKIPPED_REVIEW_STATUSES = ("pending", "rejected", "needs_fix")
RESTRICTED_LICENSE_STATUS = "restricted"
LICENSE_WARNING_STATUSES = ("unknown", "needs_review")

_REQUIRED_APPROVED_FIELDS = (
    "candidate_id",
    "import_id",
    "external_id",
    "university",
    "reviewed_at",
    "reviewed_by",
)


def validate_reviewed_candidate_for_bank(
    candidate: dict[str, Any],
    taxonomy_path: str | Path | None = "taxonomy/uni.yaml",
    taxonomy_options: Any | None = None,
) -> BankQuestionResult:
    """Validate whether one reviewed candidate is importable to the bank."""

    if not isinstance(candidate, dict):
        return BankQuestionResult(
            result="invalid",
            errors=[
                _error(
                    "candidate_not_object",
                    "candidate must be a JSON object",
                    "candidate",
                )
            ],
        )

    review_status = _optional_text(candidate.get("review_status"))
    result = BankQuestionResult(
        candidate_id=_optional_text(candidate.get("candidate_id")),
        external_id=_optional_text(candidate.get("external_id")),
        review_status=review_status,
        bank_question_id=_bank_question_id(candidate),
        result="skipped",
    )

    if review_status in SKIPPED_REVIEW_STATUSES:
        return result

    if review_status != IMPORTABLE_REVIEW_STATUS:
        result.result = "invalid"
        result.errors.append(
            _error(
                "review_status_not_importable",
                f"review_status is not importable: {review_status}",
                "review_status",
            )
        )
        return result

    result.result = "imported"
    _validate_required_fields(candidate, result)
    _validate_license(candidate, result)
    _validate_taxonomy(candidate, taxonomy_path, taxonomy_options, result)

    if result.errors:
        result.result = "invalid"
    return result


def _validate_required_fields(
    candidate: dict[str, Any],
    result: BankQuestionResult,
) -> None:
    for field_name in _REQUIRED_APPROVED_FIELDS:
        if _is_blank(candidate.get(field_name)):
            result.errors.append(
                _error(
                    "required_field_missing",
                    f"{field_name} is required for approved bank import",
                    field_name,
                )
            )


def _validate_license(
    candidate: dict[str, Any],
    result: BankQuestionResult,
) -> None:
    license_status = _optional_text(candidate.get("license_status"))
    if license_status == RESTRICTED_LICENSE_STATUS:
        result.errors.append(
            _error(
                "license_restricted",
                "license_status restricted cannot enter the active bank",
                "license_status",
            )
        )
    elif license_status in LICENSE_WARNING_STATUSES:
        result.warnings.append(
            _warning(
                "license_needs_review",
                f"license_status requires future legal review: {license_status}",
                "license_status",
            )
        )


def _validate_taxonomy(
    candidate: dict[str, Any],
    taxonomy_path: str | Path | None,
    taxonomy_options: Any | None,
    result: BankQuestionResult,
) -> None:
    options = _load_taxonomy_options(taxonomy_path, taxonomy_options, result)
    if not _taxonomy_available(options):
        result.errors.append(
            _error(
                "taxonomy_unavailable",
                "taxonomy is required to import an approved candidate",
                "taxonomy",
            )
        )
        return

    course = _optional_text(candidate.get("course"))
    topic = _optional_text(candidate.get("topic"))
    subtopic = _optional_text(candidate.get("subtopic"))
    difficulty = _optional_text(candidate.get("difficulty"))

    if _is_blank(course):
        result.errors.append(
            _error("course_missing", "course is required", "course")
        )
    elif course not in _course_ids(options):
        result.errors.append(
            _error(
                "course_unknown",
                f"course is not defined in taxonomy: {course}",
                "course",
            )
        )

    if _is_blank(topic):
        result.errors.append(
            _error("topic_missing", "topic is required", "topic")
        )
    elif not _is_blank(course) and topic not in _topic_ids(options, str(course)):
        result.errors.append(
            _error(
                "topic_unknown",
                f"topic is not defined for course: {topic}",
                "topic",
            )
        )

    if _is_blank(subtopic):
        result.errors.append(
            _error("subtopic_missing", "subtopic is required", "subtopic")
        )
    elif (
        not _is_blank(course)
        and not _is_blank(topic)
        and subtopic not in _subtopic_ids(options, str(course), str(topic))
    ):
        result.errors.append(
            _error(
                "subtopic_unknown",
                f"subtopic is not defined for topic: {subtopic}",
                "subtopic",
            )
        )

    if _is_blank(difficulty):
        result.errors.append(
            _error(
                "difficulty_missing",
                "difficulty is required",
                "difficulty",
            )
        )
    elif difficulty not in _difficulty_ids(options):
        result.errors.append(
            _error(
                "difficulty_unknown",
                f"difficulty is not defined in taxonomy: {difficulty}",
                "difficulty",
            )
        )


def _load_taxonomy_options(
    taxonomy_path: str | Path | None,
    taxonomy_options: Any | None,
    result: BankQuestionResult,
) -> dict[str, Any]:
    if taxonomy_options is not None:
        return _normalize_taxonomy_options(taxonomy_options)

    if taxonomy_path is None:
        result.errors.append(
            _error(
                "taxonomy_path_missing",
                "taxonomy path is required",
                "taxonomy_path",
            )
        )
        return {"taxonomy_available": False}

    path = Path(taxonomy_path)
    if not path.is_file():
        result.errors.append(
            _error(
                "taxonomy_file_missing",
                f"taxonomy file was not found: {path}",
                "taxonomy_path",
            )
        )
        return {"taxonomy_available": False}

    try:
        import yaml
    except ImportError as exc:
        result.errors.append(
            _error(
                "taxonomy_yaml_unavailable",
                f"PyYAML is required to load taxonomy: {exc}",
                "taxonomy_path",
            )
        )
        return {"taxonomy_available": False}

    try:
        with path.open(encoding="utf-8") as handle:
            taxonomy = yaml.safe_load(handle)
    except (OSError, yaml.YAMLError) as exc:
        result.errors.append(
            _error(
                "taxonomy_load_failed",
                f"taxonomy could not be loaded: {exc}",
                "taxonomy_path",
            )
        )
        return {"taxonomy_available": False}

    if not isinstance(taxonomy, dict):
        result.errors.append(
            _error(
                "taxonomy_not_object",
                "taxonomy YAML root must be an object",
                "taxonomy",
            )
        )
        return {"taxonomy_available": False}

    return _options_from_taxonomy(taxonomy)


def _normalize_taxonomy_options(taxonomy_options: Any) -> dict[str, Any]:
    if hasattr(taxonomy_options, "to_dict"):
        taxonomy_options = taxonomy_options.to_dict()

    if not isinstance(taxonomy_options, dict):
        return {"taxonomy_available": False}

    if "topics_by_course" in taxonomy_options:
        options = dict(taxonomy_options)
        options.setdefault("taxonomy_available", True)
        return options

    if "courses" in taxonomy_options and "difficulty_levels" in taxonomy_options:
        return _options_from_taxonomy(taxonomy_options)

    return dict(taxonomy_options)


def _options_from_taxonomy(taxonomy: dict[str, Any]) -> dict[str, Any]:
    courses = _options_from_collection(taxonomy.get("courses"))
    topics_by_course = {
        option["id"]: _options_from_collection(
            _taxonomy_course(taxonomy, option["id"]).get("topics")
        )
        for option in courses
    }
    subtopics_by_topic = {
        course["id"]: {
            topic["id"]: _options_from_collection(
                _taxonomy_topic(taxonomy, course["id"], topic["id"]).get(
                    "subtopics"
                )
            )
            for topic in topics_by_course[course["id"]]
        }
        for course in courses
    }
    return {
        "taxonomy_available": True,
        "courses": courses,
        "topics_by_course": topics_by_course,
        "subtopics_by_topic": subtopics_by_topic,
        "difficulty_levels": _options_from_collection(
            taxonomy.get("difficulty_levels")
        ),
    }


def _taxonomy_course(taxonomy: dict[str, Any], course_id: str) -> dict[str, Any]:
    course = _item_from_collection(taxonomy.get("courses"), course_id)
    return course if isinstance(course, dict) else {}


def _taxonomy_topic(
    taxonomy: dict[str, Any],
    course_id: str,
    topic_id: str,
) -> dict[str, Any]:
    topic = _item_from_collection(
        _taxonomy_course(taxonomy, course_id).get("topics"),
        topic_id,
    )
    return topic if isinstance(topic, dict) else {}


def _options_from_collection(collection: Any) -> list[dict[str, str]]:
    if isinstance(collection, dict):
        return [
            {"id": str(option_id), "name": _option_name(option_id, item)}
            for option_id, item in collection.items()
        ]

    if isinstance(collection, list):
        options: list[dict[str, str]] = []
        for item in collection:
            option = _option_from_item(item)
            if option is not None:
                options.append(option)
        return options

    return []


def _option_from_item(item: Any) -> dict[str, str] | None:
    if isinstance(item, dict):
        option_id = item.get("id")
        if option_id is None:
            return None
        return {"id": str(option_id), "name": str(item.get("name") or option_id)}

    if isinstance(item, str):
        return {"id": item, "name": item}

    return None


def _item_from_collection(collection: Any, option_id: str) -> Any:
    if isinstance(collection, dict):
        return collection.get(option_id)

    if isinstance(collection, list):
        for item in collection:
            if isinstance(item, dict) and str(item.get("id")) == option_id:
                return item

    return None


def _option_name(option_id: Any, item: Any) -> str:
    if isinstance(item, dict):
        return str(item.get("name") or option_id)
    return str(option_id)


def _taxonomy_available(options: dict[str, Any]) -> bool:
    if "taxonomy_available" in options:
        return bool(options["taxonomy_available"])
    return bool(_course_ids(options) and _difficulty_ids(options))


def _course_ids(options: dict[str, Any]) -> set[str]:
    return _ids_from_options(options.get("courses"))


def _topic_ids(options: dict[str, Any], course_id: str) -> set[str]:
    topics_by_course = options.get("topics_by_course")
    if isinstance(topics_by_course, dict):
        return _ids_from_options(topics_by_course.get(course_id))
    return set()


def _subtopic_ids(
    options: dict[str, Any],
    course_id: str,
    topic_id: str,
) -> set[str]:
    subtopics_by_topic = options.get("subtopics_by_topic")
    if not isinstance(subtopics_by_topic, dict):
        return set()

    topics = subtopics_by_topic.get(course_id)
    if isinstance(topics, dict):
        return _ids_from_options(topics.get(topic_id))
    return set()


def _difficulty_ids(options: dict[str, Any]) -> set[str]:
    return _ids_from_options(options.get("difficulty_levels"))


def _ids_from_options(options: Any) -> set[str]:
    if not isinstance(options, list):
        return set()

    ids: set[str] = set()
    for option in options:
        if isinstance(option, dict):
            option_id = option.get("id")
        else:
            option_id = getattr(option, "id", option)
        if option_id is not None:
            ids.add(str(option_id))
    return ids


def _bank_question_id(candidate: dict[str, Any]) -> str | None:
    import_id = _optional_text(candidate.get("import_id"))
    candidate_id = _optional_text(candidate.get("candidate_id"))
    if _is_blank(import_id) or _is_blank(candidate_id):
        return None
    return f"{import_id}:{candidate_id}"


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def _is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _error(code: str, message: str, field: str) -> BankMessage:
    return BankMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


def _warning(code: str, message: str, field: str) -> BankMessage:
    return BankMessage(
        severity="warning",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "IMPORTABLE_REVIEW_STATUS",
    "RESTRICTED_LICENSE_STATUS",
    "SKIPPED_REVIEW_STATUSES",
    "validate_reviewed_candidate_for_bank",
]
