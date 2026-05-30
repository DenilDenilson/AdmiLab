"""Taxonomy options for human review."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .review_models import ReviewMessage


@dataclass(frozen=True)
class TaxonomyOption:
    """A selectable taxonomy value."""

    id: str
    name: str

    def to_dict(self) -> dict[str, str]:
        return {
            "id": self.id,
            "name": self.name,
        }


@dataclass
class TaxonomyOptionsResult:
    """JSON-ready options derived from a taxonomy file."""

    taxonomy_path: str | None
    taxonomy_available: bool = False
    courses: list[TaxonomyOption] = field(default_factory=list)
    topics_by_course: dict[str, list[TaxonomyOption]] = field(
        default_factory=dict
    )
    subtopics_by_topic: dict[str, dict[str, list[TaxonomyOption]]] = field(
        default_factory=dict
    )
    difficulty_levels: list[TaxonomyOption] = field(default_factory=list)
    topics: list[TaxonomyOption] = field(default_factory=list)
    subtopics: list[TaxonomyOption] = field(default_factory=list)
    errors: list[ReviewMessage] = field(default_factory=list)
    warnings: list[ReviewMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.taxonomy_available and not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "taxonomy_path": self.taxonomy_path,
            "taxonomy_available": self.taxonomy_available,
            "courses": [option.to_dict() for option in self.courses],
            "topics_by_course": {
                course_id: [option.to_dict() for option in options]
                for course_id, options in self.topics_by_course.items()
            },
            "subtopics_by_topic": {
                course_id: {
                    topic_id: [option.to_dict() for option in options]
                    for topic_id, options in topics.items()
                }
                for course_id, topics in self.subtopics_by_topic.items()
            },
            "difficulty_levels": [
                option.to_dict() for option in self.difficulty_levels
            ],
            "topics": [option.to_dict() for option in self.topics],
            "subtopics": [option.to_dict() for option in self.subtopics],
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def load_taxonomy_options(
    *,
    taxonomy_path: str | Path | None,
    course_id: str | None = None,
    topic_id: str | None = None,
) -> TaxonomyOptionsResult:
    """Load taxonomy YAML and return review option lists."""

    result = TaxonomyOptionsResult(
        taxonomy_path=str(taxonomy_path) if taxonomy_path is not None else None
    )
    taxonomy = _load_taxonomy_yaml(taxonomy_path, result.warnings)
    if taxonomy is None:
        return result

    result.taxonomy_available = True
    result.courses = get_course_options(taxonomy)
    result.topics_by_course = {
        option.id: get_topic_options(taxonomy, option.id)
        for option in result.courses
    }
    result.subtopics_by_topic = {
        course_option.id: {
            topic_option.id: get_subtopic_options(
                taxonomy,
                course_option.id,
                topic_option.id,
            )
            for topic_option in result.topics_by_course[course_option.id]
        }
        for course_option in result.courses
    }
    result.difficulty_levels = get_difficulty_options(taxonomy)

    if course_id is not None:
        result.topics = result.topics_by_course.get(course_id, [])
    if course_id is not None and topic_id is not None:
        result.subtopics = result.subtopics_by_topic.get(course_id, {}).get(
            topic_id,
            [],
        )

    return result


def get_course_options(taxonomy: dict[str, Any]) -> list[TaxonomyOption]:
    """Return course options from taxonomy courses."""

    return _options_from_collection(taxonomy.get("courses"))


def get_topic_options(
    taxonomy: dict[str, Any],
    course_id: str,
) -> list[TaxonomyOption]:
    """Return topic options for one taxonomy course."""

    course = _item_from_collection(taxonomy.get("courses"), course_id)
    if not isinstance(course, dict):
        return []
    return _options_from_collection(course.get("topics"))


def get_subtopic_options(
    taxonomy: dict[str, Any],
    course_id: str,
    topic_id: str,
) -> list[TaxonomyOption]:
    """Return subtopic options for one taxonomy topic."""

    course = _item_from_collection(taxonomy.get("courses"), course_id)
    if not isinstance(course, dict):
        return []

    topic = _item_from_collection(course.get("topics"), topic_id)
    if not isinstance(topic, dict):
        return []

    return _options_from_collection(topic.get("subtopics"))


def get_difficulty_options(taxonomy: dict[str, Any]) -> list[TaxonomyOption]:
    """Return difficulty options from taxonomy difficulty_levels."""

    return _options_from_collection(taxonomy.get("difficulty_levels"))


def _load_taxonomy_yaml(
    taxonomy_path: str | Path | None,
    warnings: list[ReviewMessage],
) -> dict[str, Any] | None:
    if taxonomy_path is None:
        warnings.append(
            _warning(
                "taxonomy_path_missing",
                "Taxonomy options are not available: no path was provided",
                "taxonomy_path",
            )
        )
        return None

    path = Path(taxonomy_path)
    if not path.is_file():
        warnings.append(
            _warning(
                "taxonomy_file_missing",
                f"Taxonomy options are not available: {path}",
                "taxonomy_path",
            )
        )
        return None

    try:
        import yaml
    except ImportError as exc:
        warnings.append(
            _warning(
                "taxonomy_yaml_unavailable",
                f"Taxonomy options are not available: {exc}",
                "taxonomy_path",
            )
        )
        return None

    try:
        with path.open(encoding="utf-8") as handle:
            taxonomy = yaml.safe_load(handle)
    except (OSError, yaml.YAMLError) as exc:
        warnings.append(
            _warning(
                "taxonomy_load_failed",
                f"Taxonomy options are not available: {exc}",
                "taxonomy_path",
            )
        )
        return None

    if not isinstance(taxonomy, dict):
        warnings.append(
            _warning(
                "taxonomy_not_object",
                "Taxonomy options are not available: YAML root is not an object",
                "taxonomy",
            )
        )
        return None

    return taxonomy


def _options_from_collection(collection: Any) -> list[TaxonomyOption]:
    if isinstance(collection, dict):
        return [
            TaxonomyOption(id=str(option_id), name=_option_name(option_id, item))
            for option_id, item in collection.items()
        ]

    if isinstance(collection, list):
        options: list[TaxonomyOption] = []
        for item in collection:
            option = _option_from_list_item(item)
            if option is not None:
                options.append(option)
        return options

    return []


def _option_from_list_item(item: Any) -> TaxonomyOption | None:
    if isinstance(item, dict):
        option_id = item.get("id")
        if option_id is None:
            return None
        return TaxonomyOption(
            id=str(option_id),
            name=str(item.get("name") or option_id),
        )

    if isinstance(item, str):
        return TaxonomyOption(id=item, name=item)

    return None


def _option_name(option_id: Any, item: Any) -> str:
    if isinstance(item, dict):
        name = item.get("name")
        if name is not None:
            return str(name)
    return str(option_id)


def _item_from_collection(collection: Any, item_id: str) -> Any:
    if isinstance(collection, dict):
        return collection.get(item_id)

    if isinstance(collection, list):
        for item in collection:
            if isinstance(item, dict) and str(item.get("id")) == item_id:
                return item
            if isinstance(item, str) and item == item_id:
                return item

    return None


def _warning(code: str, message: str, field: str) -> ReviewMessage:
    return ReviewMessage(
        severity="warning",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "TaxonomyOption",
    "TaxonomyOptionsResult",
    "get_course_options",
    "get_difficulty_options",
    "get_subtopic_options",
    "get_topic_options",
    "load_taxonomy_options",
]
