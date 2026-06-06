"""Loading and validation for dynamic exam profiles."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .models import ExamMessage


DEFAULT_EXAM_PROFILES_PATH = Path("taxonomy/exam_profiles.yaml")
DEFAULT_TAXONOMY_PATH = Path("taxonomy/uni.yaml")
REQUIRED_UNI_EXAMS = frozenset(
    ("aptitud_academica", "matematica", "ciencias")
)
VALID_EXAM_MODES = frozenset(("fixed_quotas",))
VALID_COURSE_ALLOCATIONS = frozenset(("topic_quotas",))


def load_exam_profiles(
    profiles_path: str | Path = DEFAULT_EXAM_PROFILES_PATH,
    *,
    taxonomy_path: str | Path = DEFAULT_TAXONOMY_PATH,
) -> dict[str, Any]:
    """Load exam profiles from YAML and validate them against taxonomy."""

    errors: list[ExamMessage] = []
    warnings: list[ExamMessage] = []

    profiles = _load_yaml_mapping(Path(profiles_path), "profiles", errors)
    taxonomy = _load_yaml_mapping(Path(taxonomy_path), "taxonomy", errors)
    if errors:
        return _result(None, errors, warnings)

    return validate_exam_profiles(profiles, taxonomy=taxonomy)


def validate_exam_profiles(
    profiles: dict[str, Any],
    *,
    taxonomy: dict[str, Any] | str | Path | None = None,
) -> dict[str, Any]:
    """Validate versioned exam profiles without mutating the input payload."""

    errors: list[ExamMessage] = []
    warnings: list[ExamMessage] = []

    if not isinstance(profiles, dict):
        errors.append(
            _error(
                "profiles_invalid",
                "exam profiles must be a mapping",
                "profiles",
            )
        )
        return _result(None, errors, warnings)

    taxonomy_payload = _load_taxonomy_for_validation(taxonomy, errors)
    if taxonomy_payload is None:
        return _result(profiles, errors, warnings)

    if "version" not in profiles:
        errors.append(
            _error(
                "version_required",
                "version is required in exam profiles",
                "version",
            )
        )
    elif not _is_positive_int(profiles.get("version")):
        errors.append(
            _error(
                "version_invalid",
                "version must be a positive integer",
                "version",
            )
        )

    universities = profiles.get("universities")
    if not isinstance(universities, dict) or not universities:
        errors.append(
            _error(
                "universities_required",
                "universities is required and must be a non-empty mapping",
                "universities",
            )
        )
        return _result(profiles, errors, warnings)

    taxonomy_universities = _taxonomy_university_ids(taxonomy_payload)
    taxonomy_courses = _taxonomy_courses(taxonomy_payload)
    for university_id, university_profile in universities.items():
        _validate_university_profile(
            str(university_id),
            university_profile,
            taxonomy_universities=taxonomy_universities,
            taxonomy_courses=taxonomy_courses,
            errors=errors,
        )

    return _result(profiles, errors, warnings)


def _validate_university_profile(
    university_id: str,
    university_profile: Any,
    *,
    taxonomy_universities: set[str],
    taxonomy_courses: dict[str, Any],
    errors: list[ExamMessage],
) -> None:
    university_field = f"universities.{university_id}"
    if university_id not in taxonomy_universities:
        errors.append(
            _error(
                "university_unknown",
                f"university {university_id} does not exist in taxonomy",
                university_field,
            )
        )

    if not isinstance(university_profile, dict):
        errors.append(
            _error(
                "university_profile_invalid",
                f"university profile {university_id} must be a mapping",
                university_field,
            )
        )
        return

    exams = university_profile.get("exams")
    if not isinstance(exams, dict) or not exams:
        errors.append(
            _error(
                "exams_required",
                f"university {university_id} must define exams",
                f"{university_field}.exams",
            )
        )
        return

    if university_id == "uni":
        missing_exams = sorted(REQUIRED_UNI_EXAMS.difference(exams))
        for exam_id in missing_exams:
            errors.append(
                _error(
                    "uni_exam_required",
                    f"UNI exam {exam_id} is required",
                    f"{university_field}.exams",
                )
            )

    for exam_id, exam_profile in exams.items():
        _validate_exam_profile(
            university_id,
            str(exam_id),
            exam_profile,
            taxonomy_courses=taxonomy_courses,
            errors=errors,
        )


def _validate_exam_profile(
    university_id: str,
    exam_id: str,
    exam_profile: Any,
    *,
    taxonomy_courses: dict[str, Any],
    errors: list[ExamMessage],
) -> None:
    exam_field = f"universities.{university_id}.exams.{exam_id}"
    if not isinstance(exam_profile, dict):
        errors.append(
            _error(
                "exam_profile_invalid",
                f"exam profile {exam_id} must be a mapping",
                exam_field,
            )
        )
        return

    _validate_required_text(exam_profile, "label", f"{exam_field}.label", errors)
    _validate_required_text(
        exam_profile,
        "exam_kind",
        f"{exam_field}.exam_kind",
        errors,
    )

    mode = exam_profile.get("mode")
    if mode not in VALID_EXAM_MODES:
        errors.append(
            _error(
                "exam_mode_invalid",
                f"mode must be fixed_quotas for exam {exam_id}",
                f"{exam_field}.mode",
            )
        )
        return

    courses = exam_profile.get("courses")
    if not isinstance(courses, list) or not courses:
        errors.append(
            _error(
                "courses_required",
                f"fixed_quotas exam {exam_id} requires course quotas",
                f"{exam_field}.courses",
            )
        )
        return

    for index, course_entry in enumerate(courses):
        _validate_course_entry(
            course_entry,
            taxonomy_courses=taxonomy_courses,
            field=f"{exam_field}.courses[{index}]",
            errors=errors,
        )


def _validate_course_entry(
    course_entry: Any,
    *,
    taxonomy_courses: dict[str, Any],
    field: str,
    errors: list[ExamMessage],
) -> None:
    if not isinstance(course_entry, dict):
        errors.append(
            _error(
                "course_entry_invalid",
                "course entry must be a mapping",
                field,
            )
        )
        return

    course_id = _required_text(course_entry.get("course"))
    if course_id is None:
        errors.append(
            _error(
                "course_required",
                "course is required in profile course quotas",
                f"{field}.course",
            )
        )
        return

    course_payload = taxonomy_courses.get(course_id)
    if course_payload is None:
        errors.append(
            _error(
                "course_unknown",
                f"course {course_id} does not exist in taxonomy",
                f"{field}.course",
            )
        )
        return

    allocation = course_entry.get("allocation")
    if allocation is None:
        _validate_positive_quota(course_entry.get("quota"), f"{field}.quota", errors)
        return

    if allocation not in VALID_COURSE_ALLOCATIONS:
        errors.append(
            _error(
                "course_allocation_invalid",
                f"allocation must be topic_quotas for course {course_id}",
                f"{field}.allocation",
            )
        )
        return

    _validate_topic_quotas(
        course_entry.get("topics"),
        course_payload=course_payload,
        field=f"{field}.topics",
        errors=errors,
    )


def _validate_topic_quotas(
    topics: Any,
    *,
    course_payload: Any,
    field: str,
    errors: list[ExamMessage],
) -> None:
    if not isinstance(topics, list) or not topics:
        errors.append(
            _error(
                "topic_quotas_required",
                "topic_quotas requires a non-empty topics list",
                field,
            )
        )
        return

    taxonomy_topics = {}
    if isinstance(course_payload, dict) and isinstance(
        course_payload.get("topics"),
        dict,
    ):
        taxonomy_topics = course_payload["topics"]

    for index, topic_entry in enumerate(topics):
        topic_field = f"{field}[{index}]"
        if not isinstance(topic_entry, dict):
            errors.append(
                _error(
                    "topic_quota_invalid",
                    "topic quota entry must be a mapping",
                    topic_field,
                )
            )
            continue

        topic_id = _required_text(topic_entry.get("topic"))
        if topic_id is None:
            errors.append(
                _error(
                    "topic_required",
                    "topic is required in topic quotas",
                    f"{topic_field}.topic",
                )
            )
        elif topic_id not in taxonomy_topics:
            errors.append(
                _error(
                    "topic_unknown",
                    f"topic {topic_id} does not exist under course",
                    f"{topic_field}.topic",
                )
            )

        _validate_positive_quota(
            topic_entry.get("quota"),
            f"{topic_field}.quota",
            errors,
        )


def _load_taxonomy_for_validation(
    taxonomy: dict[str, Any] | str | Path | None,
    errors: list[ExamMessage],
) -> dict[str, Any] | None:
    if taxonomy is None:
        return _load_yaml_mapping(DEFAULT_TAXONOMY_PATH, "taxonomy", errors)
    if isinstance(taxonomy, (str, Path)):
        return _load_yaml_mapping(Path(taxonomy), "taxonomy", errors)
    if isinstance(taxonomy, dict):
        return taxonomy
    errors.append(
        _error(
            "taxonomy_invalid",
            "taxonomy must be a mapping or YAML path",
            "taxonomy",
        )
    )
    return None


def _load_yaml_mapping(
    path: Path,
    payload_name: str,
    errors: list[ExamMessage],
) -> dict[str, Any] | None:
    try:
        import yaml
    except ModuleNotFoundError as exc:
        errors.append(
            _error(
                "pyyaml_missing",
                f"PyYAML is required to load {payload_name}: {exc}",
                payload_name,
            )
        )
        return None

    try:
        with path.open("r", encoding="utf-8") as handle:
            payload = yaml.safe_load(handle)
    except (OSError, yaml.YAMLError) as exc:
        errors.append(
            _error(
                f"{payload_name}_yaml_invalid",
                f"could not load {payload_name} YAML from {path}: {exc}",
                payload_name,
            )
        )
        return None

    if not isinstance(payload, dict):
        errors.append(
            _error(
                f"{payload_name}_invalid",
                f"{payload_name} YAML must contain a mapping",
                payload_name,
            )
        )
        return None
    return payload


def _taxonomy_university_ids(taxonomy: dict[str, Any]) -> set[str]:
    university_ids: set[str] = set()
    university = taxonomy.get("university")
    if isinstance(university, dict):
        university_id = _required_text(university.get("id"))
        if university_id is not None:
            university_ids.add(university_id)

    universities = taxonomy.get("universities")
    if isinstance(universities, dict):
        university_ids.update(str(university_id) for university_id in universities)
    return university_ids


def _taxonomy_courses(taxonomy: dict[str, Any]) -> dict[str, Any]:
    courses = taxonomy.get("courses")
    if isinstance(courses, dict):
        return courses
    return {}


def _validate_required_text(
    payload: dict[str, Any],
    key: str,
    field: str,
    errors: list[ExamMessage],
) -> None:
    if _required_text(payload.get(key)) is None:
        errors.append(
            _error(
                f"{key}_required",
                f"{key} is required",
                field,
            )
        )


def _validate_positive_quota(
    value: Any,
    field: str,
    errors: list[ExamMessage],
) -> None:
    if not _is_positive_int(value):
        errors.append(
            _error(
                "quota_invalid",
                "quota must be a positive integer",
                field,
            )
        )


def _required_text(value: Any) -> str | None:
    if isinstance(value, str):
        text = value.strip()
        if text:
            return text
    return None


def _is_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _result(
    profiles: dict[str, Any] | None,
    errors: list[ExamMessage],
    warnings: list[ExamMessage],
) -> dict[str, Any]:
    return {
        "ok": not errors,
        "profiles": profiles,
        "errors": [error.to_dict() for error in errors],
        "warnings": [warning.to_dict() for warning in warnings],
    }


def _error(code: str, message: str, field: str) -> ExamMessage:
    return ExamMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "DEFAULT_EXAM_PROFILES_PATH",
    "DEFAULT_TAXONOMY_PATH",
    "REQUIRED_UNI_EXAMS",
    "VALID_COURSE_ALLOCATIONS",
    "VALID_EXAM_MODES",
    "load_exam_profiles",
    "validate_exam_profiles",
]
