"""Dynamic exam request models and validation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .models import ExamMessage
from .topic_ranges import (
    build_subtopic_range,
    build_topic_range,
    get_ordered_topics,
)


EXACT_SELECTOR_FIELDS = frozenset(
    (
        "bank_question_id",
        "bank_question_ids",
        "question_ids",
        "selected_questions",
    )
)
SUPPORTED_PROFILE_MODES = frozenset(("fixed_quotas",))
TOPIC_QUOTAS_ALLOCATION = "topic_quotas"


@dataclass(frozen=True)
class ExamTopicQuota:
    """Quota required for one topic inside a profile course."""

    topic: str
    quota: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "topic": self.topic,
            "quota": self.quota,
        }


@dataclass(frozen=True)
class ExamCourseQuota:
    """Course quota derived from an exam profile."""

    course: str
    quota: int
    allocation: str | None = None
    topics: tuple[ExamTopicQuota, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "course": self.course,
            "quota": self.quota,
        }
        if self.allocation is not None:
            payload["allocation"] = self.allocation
        if self.topics:
            payload["topics"] = [topic.to_dict() for topic in self.topics]
        return payload


@dataclass(frozen=True)
class CourseTopicSelection:
    """Topic or subtopic selection for one course in the dynamic request."""

    course: str
    mode: str
    quota: int
    selected_topics: tuple[dict[str, Any], ...] = field(default_factory=tuple)
    from_topic: str | None = None
    to_topic: str | None = None
    topic: str | None = None
    from_subtopic: str | None = None
    to_subtopic: str | None = None
    selected_subtopics: tuple[dict[str, Any], ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "course": self.course,
            "mode": self.mode,
            "quota": self.quota,
            "selected_topics": [
                _json_ready(topic) for topic in self.selected_topics
            ],
        }
        if self.from_topic is not None:
            payload["from_topic"] = self.from_topic
        if self.to_topic is not None:
            payload["to_topic"] = self.to_topic
        if self.topic is not None:
            payload["topic"] = self.topic
        if self.from_subtopic is not None:
            payload["from_subtopic"] = self.from_subtopic
        if self.to_subtopic is not None:
            payload["to_subtopic"] = self.to_subtopic
        if self.selected_subtopics:
            payload["selected_subtopics"] = [
                _json_ready(subtopic) for subtopic in self.selected_subtopics
            ]
        return payload


@dataclass(frozen=True)
class DynamicExamRequest:
    """Normalized request used by the dynamic exam flow."""

    university: str
    exam_type: str
    profile_mode: str
    course_quotas: tuple[ExamCourseQuota, ...]
    topic_selections: tuple[CourseTopicSelection, ...]
    total_quota: int
    include_answer_key: bool = False
    random_seed: Any = None
    alias: str | None = None
    watermark_text: str | None = None

    def to_dict(self) -> dict[str, Any]:
        topic_quotas = {
            quota.course: [topic.to_dict() for topic in quota.topics]
            for quota in self.course_quotas
            if quota.topics
        }
        return {
            "university": self.university,
            "exam_type": self.exam_type,
            "profile_mode": self.profile_mode,
            "course_quotas": [
                course_quota.to_dict()
                for course_quota in self.course_quotas
            ],
            "topic_quotas": topic_quotas,
            "topic_selections": [
                selection.to_dict() for selection in self.topic_selections
            ],
            "total_quota": self.total_quota,
            "total_questions": self.total_quota,
            "include_answer_key": self.include_answer_key,
            "random_seed": self.random_seed,
            "alias": _none_if_blank(self.alias),
            "watermark_text": _none_if_blank(self.watermark_text),
        }


def build_dynamic_exam_request(
    payload: dict[str, Any],
    profiles: dict[str, Any],
    taxonomy: dict[str, Any],
) -> dict[str, Any]:
    """Build a normalized dynamic exam request from UI payload data."""

    return _build_dynamic_exam_request(payload, profiles, taxonomy)


def validate_dynamic_exam_request(
    payload: dict[str, Any],
    profiles: dict[str, Any],
    taxonomy: dict[str, Any],
) -> dict[str, Any]:
    """Validate a dynamic exam request and return the normalized form."""

    return _build_dynamic_exam_request(payload, profiles, taxonomy)


def _build_dynamic_exam_request(
    payload: dict[str, Any],
    profiles: dict[str, Any],
    taxonomy: dict[str, Any],
) -> dict[str, Any]:
    errors: list[ExamMessage] = []
    warnings: list[ExamMessage] = []

    if not isinstance(payload, dict):
        errors.append(
            _error(
                "request_invalid",
                "dynamic exam request payload must be a mapping",
                "payload",
            )
        )
        return _result(None, errors, warnings)

    _reject_exact_selector_fields(payload, errors)

    university = _required_text(payload.get("university"))
    if university is None:
        errors.append(
            _error(
                "university_required",
                "university is required",
                "university",
            )
        )

    exam_type = _required_text(payload.get("exam_type"))
    if exam_type is None:
        errors.append(
            _error(
                "exam_type_required",
                "exam_type is required",
                "exam_type",
            )
        )

    if errors:
        return _result(None, errors, warnings)

    exam_profile = _find_exam_profile(profiles, university, exam_type, errors)
    if exam_profile is None:
        return _result(None, errors, warnings)

    profile_mode = _required_text(exam_profile.get("mode"))
    if profile_mode not in SUPPORTED_PROFILE_MODES:
        errors.append(
            _error(
                "profile_mode_unsupported",
                "only fixed_quotas dynamic exam profiles are supported",
                "exam_profile.mode",
            )
        )
        return _result(None, errors, warnings)

    course_quotas = _derive_course_quotas(exam_profile, errors)
    if errors:
        return _result(None, errors, warnings)

    selection_payloads = _normalize_topic_selection_payloads(
        payload.get("topic_selections"),
        errors,
    )
    if errors:
        return _result(None, errors, warnings)

    topic_selections: list[CourseTopicSelection] = []
    for course_quota in course_quotas:
        selection = _build_course_topic_selection(
            taxonomy,
            course_quota,
            selection_payloads.get(course_quota.course),
            errors,
            warnings,
        )
        if selection is not None:
            topic_selections.append(selection)

    if errors:
        return _result(None, errors, warnings)

    request = DynamicExamRequest(
        university=university,
        exam_type=exam_type,
        profile_mode=profile_mode,
        course_quotas=tuple(course_quotas),
        topic_selections=tuple(topic_selections),
        total_quota=sum(course.quota for course in course_quotas),
        include_answer_key=_bool_flag(payload.get("include_answer_key")),
        random_seed=payload.get("random_seed"),
        alias=_optional_text(payload.get("alias")),
        watermark_text=_optional_text(payload.get("watermark_text")),
    )
    return _result(request, errors, warnings)


def _find_exam_profile(
    profiles: dict[str, Any],
    university: str,
    exam_type: str,
    errors: list[ExamMessage],
) -> dict[str, Any] | None:
    profiles_payload = _profiles_payload(profiles)
    if profiles_payload is None:
        errors.append(
            _error(
                "profiles_invalid",
                "exam profiles must be a mapping",
                "profiles",
            )
        )
        return None

    universities = profiles_payload.get("universities")
    if not isinstance(universities, dict):
        errors.append(
            _error(
                "profiles_universities_required",
                "exam profiles must define universities",
                "profiles.universities",
            )
        )
        return None

    university_profile = universities.get(university)
    if not isinstance(university_profile, dict):
        errors.append(
            _error(
                "exam_university_unknown",
                f"university {university} does not define exam profiles",
                f"profiles.universities.{university}",
            )
        )
        return None

    exams = university_profile.get("exams")
    if not isinstance(exams, dict):
        errors.append(
            _error(
                "profile_exams_required",
                f"university {university} must define exams",
                f"profiles.universities.{university}.exams",
            )
        )
        return None

    exam_profile = exams.get(exam_type)
    if not isinstance(exam_profile, dict):
        errors.append(
            _error(
                "exam_type_unknown",
                f"exam_type {exam_type} does not exist for {university}",
                f"profiles.universities.{university}.exams.{exam_type}",
            )
        )
        return None

    return exam_profile


def _derive_course_quotas(
    exam_profile: dict[str, Any],
    errors: list[ExamMessage],
) -> list[ExamCourseQuota]:
    courses = exam_profile.get("courses")
    if not isinstance(courses, list) or not courses:
        errors.append(
            _error(
                "course_quotas_required",
                "fixed_quotas profile requires course quotas",
                "exam_profile.courses",
            )
        )
        return []

    course_quotas: list[ExamCourseQuota] = []
    for index, course_payload in enumerate(courses):
        field = f"exam_profile.courses[{index}]"
        course_quota = _derive_course_quota(course_payload, field, errors)
        if course_quota is not None:
            course_quotas.append(course_quota)
    return course_quotas


def _derive_course_quota(
    course_payload: Any,
    field: str,
    errors: list[ExamMessage],
) -> ExamCourseQuota | None:
    if not isinstance(course_payload, dict):
        errors.append(
            _error(
                "course_quota_invalid",
                "course quota entry must be a mapping",
                field,
            )
        )
        return None

    course = _required_text(course_payload.get("course"))
    if course is None:
        errors.append(
            _error(
                "course_required",
                "course is required in profile quota entry",
                f"{field}.course",
            )
        )
        return None

    allocation = _optional_text(course_payload.get("allocation"))
    if allocation is None:
        quota = _positive_int(course_payload.get("quota"))
        if quota is None:
            errors.append(
                _error(
                    "course_quota_invalid",
                    "course quota must be a positive integer",
                    f"{field}.quota",
                )
            )
            return None
        return ExamCourseQuota(course=course, quota=quota)

    if allocation != TOPIC_QUOTAS_ALLOCATION:
        errors.append(
            _error(
                "course_allocation_unsupported",
                "only topic_quotas course allocation is supported",
                f"{field}.allocation",
            )
        )
        return None

    topic_quotas = _derive_topic_quotas(course_payload.get("topics"), field, errors)
    if not topic_quotas:
        return None
    return ExamCourseQuota(
        course=course,
        quota=sum(topic.quota for topic in topic_quotas),
        allocation=allocation,
        topics=tuple(topic_quotas),
    )


def _derive_topic_quotas(
    topics_payload: Any,
    parent_field: str,
    errors: list[ExamMessage],
) -> list[ExamTopicQuota]:
    if not isinstance(topics_payload, list) or not topics_payload:
        errors.append(
            _error(
                "topic_quotas_required",
                "topic_quotas allocation requires topic quotas",
                f"{parent_field}.topics",
            )
        )
        return []

    topic_quotas: list[ExamTopicQuota] = []
    for index, topic_payload in enumerate(topics_payload):
        field = f"{parent_field}.topics[{index}]"
        if not isinstance(topic_payload, dict):
            errors.append(
                _error(
                    "topic_quota_invalid",
                    "topic quota entry must be a mapping",
                    field,
                )
            )
            continue

        topic = _required_text(topic_payload.get("topic"))
        if topic is None:
            errors.append(
                _error(
                    "topic_required",
                    "topic is required in topic quota entry",
                    f"{field}.topic",
                )
            )
            continue

        quota = _positive_int(topic_payload.get("quota"))
        if quota is None:
            errors.append(
                _error(
                    "topic_quota_invalid",
                    "topic quota must be a positive integer",
                    f"{field}.quota",
                )
            )
            continue

        topic_quotas.append(ExamTopicQuota(topic=topic, quota=quota))

    return topic_quotas


def _build_course_topic_selection(
    taxonomy: dict[str, Any],
    course_quota: ExamCourseQuota,
    selection_payload: Any,
    errors: list[ExamMessage],
    warnings: list[ExamMessage],
) -> CourseTopicSelection | None:
    selection = _selection_mapping(selection_payload, course_quota.course, errors)
    if selection is None:
        return None

    mode = _optional_text(selection.get("mode")) or "all_topics"
    if mode == "all_topics":
        topics = _topics_from_result(
            get_ordered_topics(taxonomy, course_quota.course),
            errors,
            warnings,
        )
        if topics is None:
            return None
        return CourseTopicSelection(
            course=course_quota.course,
            mode=mode,
            quota=course_quota.quota,
            selected_topics=tuple(topics),
        )

    if mode == "topic_range":
        from_topic = _required_text(selection.get("from_topic"))
        to_topic = _required_text(selection.get("to_topic"))
        if from_topic is None:
            errors.append(
                _error(
                    "from_topic_required",
                    "from_topic is required for topic_range",
                    f"topic_selections.{course_quota.course}.from_topic",
                )
            )
        if to_topic is None:
            errors.append(
                _error(
                    "to_topic_required",
                    "to_topic is required for topic_range",
                    f"topic_selections.{course_quota.course}.to_topic",
                )
            )
        if from_topic is None or to_topic is None:
            return None

        topics = _topics_from_result(
            build_topic_range(
                taxonomy,
                course_quota.course,
                from_topic,
                to_topic,
            ),
            errors,
            warnings,
        )
        if topics is None:
            return None
        return CourseTopicSelection(
            course=course_quota.course,
            mode=mode,
            quota=course_quota.quota,
            selected_topics=tuple(topics),
            from_topic=from_topic,
            to_topic=to_topic,
        )

    if mode == "explicit_topics":
        return _build_explicit_topics_selection(
            taxonomy,
            course_quota,
            selection,
            errors,
            warnings,
        )

    if mode == "subtopic_range":
        return _build_subtopic_selection(
            taxonomy,
            course_quota,
            selection,
            errors,
            warnings,
        )

    errors.append(
        _error(
            "topic_selection_mode_unsupported",
            (
                "topic selection mode must be all_topics, topic_range, "
                "explicit_topics or subtopic_range"
            ),
            f"topic_selections.{course_quota.course}.mode",
        )
    )
    return None


def _build_explicit_topics_selection(
    taxonomy: dict[str, Any],
    course_quota: ExamCourseQuota,
    selection: dict[str, Any],
    errors: list[ExamMessage],
    warnings: list[ExamMessage],
) -> CourseTopicSelection | None:
    topic_ids = _explicit_topic_ids(
        selection.get("topics"),
        course=course_quota.course,
        errors=errors,
    )
    if not topic_ids:
        return None

    ordered_topics = _topics_from_result(
        get_ordered_topics(taxonomy, course_quota.course),
        errors,
        warnings,
    )
    if ordered_topics is None:
        return None

    selected_ids = set(topic_ids)
    known_ids = {
        topic["id"]
        for topic in ordered_topics
        if isinstance(topic.get("id"), str)
    }
    unknown_ids = sorted(selected_ids.difference(known_ids))
    for topic_id in unknown_ids:
        errors.append(
            _error(
                "topic_unknown",
                f"topic {topic_id} does not exist under course {course_quota.course}",
                f"topic_selections.{course_quota.course}.topics",
            )
        )
    if unknown_ids:
        return None

    return CourseTopicSelection(
        course=course_quota.course,
        mode="explicit_topics",
        quota=course_quota.quota,
        selected_topics=tuple(
            topic for topic in ordered_topics if topic.get("id") in selected_ids
        ),
    )


def _build_subtopic_selection(
    taxonomy: dict[str, Any],
    course_quota: ExamCourseQuota,
    selection: dict[str, Any],
    errors: list[ExamMessage],
    warnings: list[ExamMessage],
) -> CourseTopicSelection | None:
    if course_quota.course != "humanidades":
        errors.append(
            _error(
                "subtopic_range_course_unsupported",
                "subtopic_range is only supported for humanidades",
                f"topic_selections.{course_quota.course}.mode",
            )
        )
        return None

    topic = _required_text(selection.get("topic"))
    from_subtopic = _required_text(selection.get("from_subtopic"))
    to_subtopic = _required_text(selection.get("to_subtopic"))
    field = f"topic_selections.{course_quota.course}"

    if topic is None:
        errors.append(
            _error(
                "topic_required",
                "topic is required for subtopic_range",
                f"{field}.topic",
            )
        )
    if from_subtopic is None:
        errors.append(
            _error(
                "from_subtopic_required",
                "from_subtopic is required for subtopic_range",
                f"{field}.from_subtopic",
            )
        )
    if to_subtopic is None:
        errors.append(
            _error(
                "to_subtopic_required",
                "to_subtopic is required for subtopic_range",
                f"{field}.to_subtopic",
            )
        )
    if topic is None or from_subtopic is None or to_subtopic is None:
        return None

    subtopics = _subtopics_from_result(
        build_subtopic_range(
            taxonomy,
            course_quota.course,
            topic,
            from_subtopic,
            to_subtopic,
        ),
        errors,
        warnings,
    )
    if subtopics is None:
        return None

    return CourseTopicSelection(
        course=course_quota.course,
        mode="subtopic_range",
        quota=course_quota.quota,
        selected_topics=({"id": topic, "topic": topic},),
        topic=topic,
        from_subtopic=from_subtopic,
        to_subtopic=to_subtopic,
        selected_subtopics=tuple(subtopics),
    )


def _explicit_topic_ids(
    value: Any,
    *,
    course: str,
    errors: list[ExamMessage],
) -> list[str]:
    if not isinstance(value, list) or not value:
        errors.append(
            _error(
                "topics_required",
                "topics is required for explicit_topics",
                f"topic_selections.{course}.topics",
            )
        )
        return []

    topic_ids: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(value):
        topic_id = _optional_text(item)
        if topic_id is None and isinstance(item, dict):
            topic_id = _optional_text(item.get("topic") or item.get("id"))
        if topic_id is None:
            errors.append(
                _error(
                    "topic_invalid",
                    "explicit topic entries must be topic ids",
                    f"topic_selections.{course}.topics[{index}]",
                )
            )
            continue
        if topic_id not in seen:
            seen.add(topic_id)
            topic_ids.append(topic_id)
    return topic_ids


def _topics_from_result(
    result: dict[str, Any],
    errors: list[ExamMessage],
    warnings: list[ExamMessage],
) -> list[dict[str, Any]] | None:
    _extend_messages(result, errors, warnings)
    if not result.get("ok"):
        return None
    topics = result.get("topics")
    if not isinstance(topics, list):
        errors.append(
            _error(
                "topics_invalid",
                "topic range helper returned invalid topics",
                "topics",
            )
        )
        return None
    return [_json_ready(topic) for topic in topics if isinstance(topic, dict)]


def _subtopics_from_result(
    result: dict[str, Any],
    errors: list[ExamMessage],
    warnings: list[ExamMessage],
) -> list[dict[str, Any]] | None:
    _extend_messages(result, errors, warnings)
    if not result.get("ok"):
        return None
    subtopics = result.get("subtopics")
    if not isinstance(subtopics, list):
        errors.append(
            _error(
                "subtopics_invalid",
                "subtopic range helper returned invalid subtopics",
                "subtopics",
            )
        )
        return None
    return [
        _json_ready(subtopic)
        for subtopic in subtopics
        if isinstance(subtopic, dict)
    ]


def _normalize_topic_selection_payloads(
    selections: Any,
    errors: list[ExamMessage],
) -> dict[str, Any]:
    if selections in (None, ""):
        return {}

    if isinstance(selections, dict):
        return {
            str(course): selection
            for course, selection in selections.items()
            if isinstance(course, str) and course.strip()
        }

    if isinstance(selections, list):
        normalized: dict[str, Any] = {}
        for index, selection in enumerate(selections):
            if not isinstance(selection, dict):
                errors.append(
                    _error(
                        "topic_selection_invalid",
                        "topic selection entry must be a mapping",
                        f"topic_selections[{index}]",
                    )
                )
                continue
            course = _required_text(selection.get("course"))
            if course is None:
                errors.append(
                    _error(
                        "topic_selection_course_required",
                        "topic selection entry requires course",
                        f"topic_selections[{index}].course",
                    )
                )
                continue
            normalized[course] = selection
        return normalized

    errors.append(
        _error(
            "topic_selections_invalid",
            "topic_selections must be a mapping or list",
            "topic_selections",
        )
    )
    return {}


def _selection_mapping(
    selection_payload: Any,
    course: str,
    errors: list[ExamMessage],
) -> dict[str, Any] | None:
    if selection_payload in (None, ""):
        return {}
    if isinstance(selection_payload, dict):
        return selection_payload
    errors.append(
        _error(
            "topic_selection_invalid",
            "topic selection must be a mapping",
            f"topic_selections.{course}",
        )
    )
    return None


def _reject_exact_selector_fields(
    payload: Any,
    errors: list[ExamMessage],
    *,
    path: str = "payload",
) -> None:
    if isinstance(payload, dict):
        for key, value in payload.items():
            key_text = str(key)
            field_path = f"{path}.{key_text}"
            if key_text in EXACT_SELECTOR_FIELDS:
                errors.append(
                    _error(
                        "exact_question_selector_rejected",
                        f"{key_text} is not allowed in dynamic exam requests",
                        field_path,
                    )
                )
            _reject_exact_selector_fields(value, errors, path=field_path)
        return

    if isinstance(payload, list):
        for index, value in enumerate(payload):
            _reject_exact_selector_fields(value, errors, path=f"{path}[{index}]")


def _extend_messages(
    result: dict[str, Any],
    errors: list[ExamMessage],
    warnings: list[ExamMessage],
) -> None:
    for error in result.get("errors", []):
        errors.append(_message_from_payload(error, severity="error"))
    for warning in result.get("warnings", []):
        warnings.append(_message_from_payload(warning, severity="warning"))


def _message_from_payload(
    payload: Any,
    *,
    severity: str,
) -> ExamMessage:
    if isinstance(payload, dict):
        return ExamMessage(
            severity="warning" if severity == "warning" else "error",
            code=str(payload.get("code") or "message"),
            message=str(payload.get("message") or payload),
            field=_optional_text(payload.get("field")),
        )
    return ExamMessage(
        severity="warning" if severity == "warning" else "error",
        code="message",
        message=str(payload),
    )


def _profiles_payload(profiles: dict[str, Any]) -> dict[str, Any] | None:
    if not isinstance(profiles, dict):
        return None
    if isinstance(profiles.get("universities"), dict):
        return profiles
    nested = profiles.get("profiles")
    if isinstance(nested, dict):
        return nested
    return profiles


def _required_text(value: Any) -> str | None:
    text = _optional_text(value)
    if text is None:
        return None
    return text


def _optional_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    return text


def _positive_int(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return None


def _bool_flag(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return False


def _none_if_blank(value: Any) -> Any:
    if isinstance(value, str) and not value.strip():
        return None
    return value


def _json_ready(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_ready(item) for item in value]
    if hasattr(value, "to_dict"):
        return _json_ready(value.to_dict())
    return value


def _result(
    request: DynamicExamRequest | None,
    errors: list[ExamMessage],
    warnings: list[ExamMessage],
) -> dict[str, Any]:
    return {
        "ok": not errors,
        "request": request,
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
    "EXACT_SELECTOR_FIELDS",
    "DynamicExamRequest",
    "CourseTopicSelection",
    "ExamCourseQuota",
    "ExamTopicQuota",
    "build_dynamic_exam_request",
    "validate_dynamic_exam_request",
]
