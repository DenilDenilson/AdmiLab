"""Optional taxonomy validation for imported question metadata."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .report import ValidationMessage


CLASSIFICATION_UNCERTAIN_FLAG = "classification_uncertain"


@dataclass
class TaxonomyLoadResult:
    """Result of loading a taxonomy YAML file."""

    taxonomy_path: str | None
    taxonomy: dict[str, Any] | None = None
    errors: list[ValidationMessage] = field(default_factory=list)
    warnings: list[ValidationMessage] = field(default_factory=list)

    @property
    def available(self) -> bool:
        return self.taxonomy is not None and not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "taxonomy_path": self.taxonomy_path,
            "taxonomy_available": self.available,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


@dataclass
class TaxonomyValidationResult:
    """Classification validation result for one question."""

    course: str | None
    topic: str | None
    subtopic: str | None
    taxonomy_available: bool
    classification_valid: bool = False
    flags: list[str] = field(default_factory=list)
    errors: list[ValidationMessage] = field(default_factory=list)
    warnings: list[ValidationMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.classification_valid and not self.errors and not self.warnings

    def to_dict(self) -> dict[str, Any]:
        return {
            "course": self.course,
            "topic": self.topic,
            "subtopic": self.subtopic,
            "taxonomy_available": self.taxonomy_available,
            "classification_valid": self.classification_valid,
            "flags": list(self.flags),
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def load_taxonomy(taxonomy_path: str | Path | None) -> TaxonomyLoadResult:
    """Load a taxonomy YAML file if it exists."""

    if taxonomy_path is None:
        return TaxonomyLoadResult(
            taxonomy_path=None,
            warnings=[
                _warning(
                    "taxonomy_path_missing",
                    "Taxonomy validation is not available: no path was provided",
                    "taxonomy_path",
                )
            ],
        )

    path = Path(taxonomy_path)
    if not path.exists():
        return TaxonomyLoadResult(
            taxonomy_path=str(path),
            warnings=[
                _warning(
                    "taxonomy_file_missing",
                    f"Taxonomy validation is not available: {path}",
                    "taxonomy_path",
                )
            ],
        )

    try:
        import yaml
    except ImportError as exc:
        return TaxonomyLoadResult(
            taxonomy_path=str(path),
            warnings=[
                _warning(
                    "taxonomy_yaml_unavailable",
                    f"Taxonomy validation is not available: {exc}",
                    "taxonomy_path",
                )
            ],
        )

    try:
        with path.open(encoding="utf-8") as handle:
            taxonomy = yaml.safe_load(handle)
    except (OSError, yaml.YAMLError) as exc:
        return TaxonomyLoadResult(
            taxonomy_path=str(path),
            warnings=[
                _warning(
                    "taxonomy_load_failed",
                    f"Taxonomy validation is not available: {exc}",
                    "taxonomy_path",
                )
            ],
        )

    if not isinstance(taxonomy, dict):
        return TaxonomyLoadResult(
            taxonomy_path=str(path),
            warnings=[
                _warning(
                    "taxonomy_not_object",
                    "Taxonomy validation is not available: YAML root is not an object",
                    "taxonomy",
                )
            ],
        )

    return TaxonomyLoadResult(taxonomy_path=str(path), taxonomy=taxonomy)


def validate_taxonomy_classification(
    taxonomy: dict[str, Any] | None,
    course: Any,
    topic: Any,
    subtopic: Any,
) -> TaxonomyValidationResult:
    """Validate course, topic, and subtopic against a loaded taxonomy."""

    result = TaxonomyValidationResult(
        course=_optional_text(course),
        topic=_optional_text(topic),
        subtopic=_optional_text(subtopic),
        taxonomy_available=taxonomy is not None,
    )

    if taxonomy is None:
        _mark_uncertain(
            result,
            "taxonomy_unavailable",
            "Taxonomy validation is not available",
            "taxonomy",
        )
        return result

    if result.course is None:
        _mark_uncertain(
            result,
            "classification_course_missing",
            "course is required for taxonomy validation",
            "course",
        )
        return result

    courses = taxonomy.get("courses")
    course_match = _find_item(courses, result.course)
    if course_match is None:
        _mark_uncertain(
            result,
            "classification_course_unknown",
            f"course is not defined in taxonomy: {result.course}",
            "course",
        )
        return result

    if result.topic is None:
        _mark_uncertain(
            result,
            "classification_topic_missing",
            "topic is required for taxonomy validation",
            "topic",
        )
        return result

    topics = _child_collection(course_match.item, "topics")
    topic_match = _find_item(topics, result.topic)
    if topic_match is None:
        _mark_uncertain(
            result,
            "classification_topic_unknown",
            f"topic is not defined in taxonomy: {result.topic}",
            "topic",
        )
        return result

    if result.subtopic is None:
        _mark_uncertain(
            result,
            "classification_subtopic_missing",
            "subtopic is required for taxonomy validation",
            "subtopic",
        )
        return result

    subtopics = _child_collection(topic_match.item, "subtopics")
    subtopic_match = _find_item(subtopics, result.subtopic)
    if subtopic_match is None:
        _mark_uncertain(
            result,
            "classification_subtopic_unknown",
            f"subtopic is not defined in taxonomy: {result.subtopic}",
            "subtopic",
        )
        return result

    result.classification_valid = True
    return result


def validate_question_taxonomy(
    question: dict[str, Any],
    taxonomy: dict[str, Any] | None,
) -> TaxonomyValidationResult:
    """Validate taxonomy fields from one question mapping."""

    return validate_taxonomy_classification(
        taxonomy,
        question.get("course"),
        question.get("topic"),
        question.get("subtopic"),
    )


@dataclass(frozen=True)
class _TaxonomyMatch:
    key: str
    item: Any


def _find_item(collection: Any, value: str) -> _TaxonomyMatch | None:
    if isinstance(collection, dict):
        for key, item in collection.items():
            if _matches_item(value, key, item):
                return _TaxonomyMatch(key=str(key), item=item)
    elif isinstance(collection, list):
        for index, item in enumerate(collection):
            if _matches_item(value, str(index), item):
                return _TaxonomyMatch(key=str(index), item=item)
    return None


def _matches_item(value: str, key: str, item: Any) -> bool:
    expected = _normalise_label(value)
    candidates = [key]

    if isinstance(item, str):
        candidates.append(item)
    elif isinstance(item, dict):
        name = item.get("name")
        if isinstance(name, str):
            candidates.append(name)
        aliases = item.get("aliases")
        if isinstance(aliases, list):
            candidates.extend(alias for alias in aliases if isinstance(alias, str))

    return any(_normalise_label(candidate) == expected for candidate in candidates)


def _child_collection(item: Any, key: str) -> Any:
    if isinstance(item, dict):
        return item.get(key)
    return None


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _normalise_label(value: str) -> str:
    text = unicodedata.normalize("NFKD", str(value))
    text = text.encode("ascii", "ignore").decode("ascii")
    text = text.casefold()
    text = re.sub(r"[^a-z0-9]+", "_", text)
    return text.strip("_")


def _mark_uncertain(
    result: TaxonomyValidationResult,
    code: str,
    message: str,
    field: str,
) -> None:
    result.classification_valid = False
    if CLASSIFICATION_UNCERTAIN_FLAG not in result.flags:
        result.flags.append(CLASSIFICATION_UNCERTAIN_FLAG)
    result.warnings.append(_warning(code, message, field))


def _warning(code: str, message: str, field: str) -> ValidationMessage:
    return ValidationMessage(
        severity="warning",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "CLASSIFICATION_UNCERTAIN_FLAG",
    "TaxonomyLoadResult",
    "TaxonomyValidationResult",
    "load_taxonomy",
    "validate_question_taxonomy",
    "validate_taxonomy_classification",
]
