"""Pure validation for human review records."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .review_models import ReviewMessage, VALID_REVIEW_STATUSES
from .taxonomy_options import TaxonomyOptionsResult, load_taxonomy_options


APPROVED_REQUIRED_FIELDS = (
    "course",
    "topic",
    "subtopic",
    "difficulty",
)
MAX_CORRECT_ANSWER_LENGTH = 120


@dataclass
class ReviewValidationResult:
    """JSON-ready result for validating one reviewed candidate."""

    review_status: str | None
    taxonomy_available: bool = False
    image_valid: bool = False
    errors: list[ReviewMessage] = field(default_factory=list)
    warnings: list[ReviewMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "review_status": self.review_status,
            "taxonomy_available": self.taxonomy_available,
            "image_valid": self.image_valid,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def validate_review(
    candidate: dict[str, Any],
    *,
    taxonomy_path: str | Path | None = None,
    taxonomy_options: TaxonomyOptionsResult | dict[str, Any] | None = None,
) -> ReviewValidationResult:
    """Validate one reviewed candidate without writing any files."""

    review_status = _optional_text(candidate.get("review_status"))
    result = ReviewValidationResult(review_status=review_status)

    if review_status not in VALID_REVIEW_STATUSES:
        result.errors.append(
            _error(
                "review_status_invalid",
                f"review_status is not allowed: {review_status}",
                "review_status",
            )
        )

    options = _load_options(taxonomy_path, taxonomy_options, result.warnings)
    result.taxonomy_available = _taxonomy_available(options)

    _validate_correct_answer(candidate.get("correct_answer"), result)
    result.image_valid = _validate_current_image(candidate, result)
    _validate_classification(candidate, options, result)

    if review_status == "approved":
        _validate_approved_requirements(candidate, result)

    return result


def _load_options(
    taxonomy_path: str | Path | None,
    taxonomy_options: TaxonomyOptionsResult | dict[str, Any] | None,
    warnings: list[ReviewMessage],
) -> TaxonomyOptionsResult | dict[str, Any]:
    if taxonomy_options is not None:
        return taxonomy_options

    loaded = load_taxonomy_options(taxonomy_path=taxonomy_path)
    warnings.extend(loaded.warnings)
    return loaded


def _validate_classification(
    candidate: dict[str, Any],
    options: TaxonomyOptionsResult | dict[str, Any],
    result: ReviewValidationResult,
) -> None:
    is_approved = result.review_status == "approved"
    issue = _error if is_approved else _warning
    target = result.errors if is_approved else result.warnings

    if not _taxonomy_available(options):
        target.append(
            issue(
                "taxonomy_unavailable",
                "Taxonomy is required to validate classification",
                "taxonomy",
            )
        )
        return

    course = _optional_text(candidate.get("course"))
    topic = _optional_text(candidate.get("topic"))
    subtopic = _optional_text(candidate.get("subtopic"))
    difficulty = _optional_text(candidate.get("difficulty"))

    if _is_blank(course):
        target.append(
            issue(
                "course_missing",
                "course is required for taxonomy validation",
                "course",
            )
        )
        return

    if course not in _course_ids(options):
        target.append(
            issue(
                "course_unknown",
                f"course is not defined in taxonomy: {course}",
                "course",
            )
        )
        return

    if _is_blank(topic):
        target.append(
            issue(
                "topic_missing",
                "topic is required for taxonomy validation",
                "topic",
            )
        )
        return

    if topic not in _topic_ids(options, course):
        target.append(
            issue(
                "topic_unknown",
                f"topic is not defined for course: {topic}",
                "topic",
            )
        )
        return

    if _is_blank(subtopic):
        target.append(
            issue(
                "subtopic_missing",
                "subtopic is required for taxonomy validation",
                "subtopic",
            )
        )
        return

    if subtopic not in _subtopic_ids(options, course, topic):
        target.append(
            issue(
                "subtopic_unknown",
                f"subtopic is not defined for topic: {subtopic}",
                "subtopic",
            )
        )

    if _is_blank(difficulty):
        target.append(
            issue(
                "difficulty_missing",
                "difficulty is required for taxonomy validation",
                "difficulty",
            )
        )
        return

    if difficulty not in _difficulty_ids(options):
        target.append(
            issue(
                "difficulty_unknown",
                f"difficulty is not defined in taxonomy: {difficulty}",
                "difficulty",
            )
        )


def _validate_approved_requirements(
    candidate: dict[str, Any],
    result: ReviewValidationResult,
) -> None:
    for field_name in APPROVED_REQUIRED_FIELDS:
        if _is_blank(candidate.get(field_name)):
            result.errors.append(
                _error(
                    "approved_required_field_missing",
                    f"{field_name} is required to approve a candidate",
                    field_name,
                )
            )

    if _is_blank(candidate.get("reviewed_by")):
        result.warnings.append(
            _warning(
                "reviewed_by_missing",
                "reviewed_by will be required when saving an approved candidate",
                "reviewed_by",
            )
        )

    if not result.taxonomy_available:
        result.errors.append(
            _error(
                "approved_taxonomy_unavailable",
                "Taxonomy must be available to approve a candidate",
                "taxonomy",
            )
        )

    if not result.image_valid:
        result.errors.append(
            _error(
                "approved_image_invalid",
                "A readable current image is required to approve a candidate",
                "current_image_path",
            )
        )


def _validate_correct_answer(
    correct_answer: Any,
    result: ReviewValidationResult,
) -> None:
    if _is_blank(correct_answer):
        result.warnings.append(
            _warning(
                "correct_answer_missing",
                "correct_answer is empty and should remain visible",
                "correct_answer",
            )
        )
        return

    answer = str(correct_answer)
    if len(answer) > MAX_CORRECT_ANSWER_LENGTH:
        result.errors.append(
            _error(
                "correct_answer_too_long",
                "correct_answer must be short text",
                "correct_answer",
            )
        )
    if any(_is_unsafe_control_character(character) for character in answer):
        result.errors.append(
            _error(
                "correct_answer_invalid_text",
                "correct_answer contains unsafe control characters",
                "correct_answer",
            )
        )


def _validate_current_image(
    candidate: dict[str, Any],
    result: ReviewValidationResult,
) -> bool:
    image_path = _optional_text(
        candidate.get("current_image_path") or candidate.get("image_path")
    )
    if _is_blank(image_path):
        _add_image_issue(result, "current_image_missing", "current image is missing")
        return False

    path = Path(str(image_path))
    if not path.is_file():
        _add_image_issue(
            result,
            "current_image_not_found",
            f"current image does not exist: {image_path}",
        )
        return False

    try:
        from PIL import Image, UnidentifiedImageError
    except ModuleNotFoundError:
        _add_image_issue(
            result,
            "pillow_unavailable",
            "Pillow is required to verify current image",
        )
        return False

    try:
        with Image.open(path) as image:
            image.load()
    except (OSError, SyntaxError, UnidentifiedImageError, ValueError) as exc:
        _add_image_issue(
            result,
            "current_image_unreadable",
            f"current image cannot be opened: {exc}",
        )
        return False

    return True


def _add_image_issue(
    result: ReviewValidationResult,
    code: str,
    message: str,
) -> None:
    message_factory = _error if result.review_status == "approved" else _warning
    target = result.errors if result.review_status == "approved" else result.warnings
    target.append(message_factory(code, message, "current_image_path"))


def _taxonomy_available(
    options: TaxonomyOptionsResult | dict[str, Any],
) -> bool:
    if isinstance(options, TaxonomyOptionsResult):
        return options.taxonomy_available
    return bool(options.get("taxonomy_available"))


def _course_ids(options: TaxonomyOptionsResult | dict[str, Any]) -> set[str]:
    return _ids_from_options(_options_value(options, "courses"))


def _topic_ids(
    options: TaxonomyOptionsResult | dict[str, Any],
    course_id: str,
) -> set[str]:
    topics_by_course = _options_value(options, "topics_by_course")
    if isinstance(topics_by_course, dict):
        return _ids_from_options(topics_by_course.get(course_id, []))
    return set()


def _subtopic_ids(
    options: TaxonomyOptionsResult | dict[str, Any],
    course_id: str,
    topic_id: str,
) -> set[str]:
    subtopics_by_topic = _options_value(options, "subtopics_by_topic")
    if not isinstance(subtopics_by_topic, dict):
        return set()

    topics = subtopics_by_topic.get(course_id, {})
    if isinstance(topics, dict):
        return _ids_from_options(topics.get(topic_id, []))
    return set()


def _difficulty_ids(options: TaxonomyOptionsResult | dict[str, Any]) -> set[str]:
    return _ids_from_options(_options_value(options, "difficulty_levels"))


def _options_value(
    options: TaxonomyOptionsResult | dict[str, Any],
    field_name: str,
) -> Any:
    if isinstance(options, TaxonomyOptionsResult):
        return getattr(options, field_name)
    return options.get(field_name)


def _ids_from_options(options: Any) -> set[str]:
    if not isinstance(options, list):
        return set()

    ids: set[str] = set()
    for option in options:
        if isinstance(option, dict):
            option_id = option.get("id")
        else:
            option_id = getattr(option, "id", None)
        if option_id is not None:
            ids.add(str(option_id))
    return ids


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def _is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _is_unsafe_control_character(character: str) -> bool:
    return ord(character) < 32 and character not in "\t\n\r"


def _error(code: str, message: str, field: str) -> ReviewMessage:
    return ReviewMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


def _warning(code: str, message: str, field: str) -> ReviewMessage:
    return ReviewMessage(
        severity="warning",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "APPROVED_REQUIRED_FIELDS",
    "MAX_CORRECT_ANSWER_LENGTH",
    "ReviewValidationResult",
    "validate_review",
]
