#!/usr/bin/env python3
"""Validate AdmiLab taxonomy YAML files.

This script intentionally does not migrate data. It checks whether a taxonomy can
be safely used by the importer/review tools and can optionally compare IDs
against another taxonomy so manual migrations are easier to plan.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


ID_PATTERN = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*$")


@dataclass
class Issue:
    severity: str
    code: str
    path: str
    message: str


@dataclass
class TaxonomyIds:
    courses: set[str] = field(default_factory=set)
    topics_by_course: dict[str, set[str]] = field(default_factory=dict)
    subtopics_by_topic: dict[str, dict[str, set[str]]] = field(default_factory=dict)


class DuplicateKeyError(ValueError):
    """Raised when a YAML mapping repeats a key."""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate an AdmiLab taxonomy YAML file."
    )
    parser.add_argument("taxonomy_path", type=Path)
    parser.add_argument(
        "--compare-base",
        type=Path,
        help="Optional taxonomy to compare IDs against.",
    )
    args = parser.parse_args(argv)

    taxonomy, load_issues = load_yaml_with_duplicate_checks(args.taxonomy_path)
    issues = list(load_issues)
    if taxonomy is not None:
        issues.extend(validate_taxonomy(taxonomy))

    print_issues(args.taxonomy_path, issues)

    if taxonomy is not None and args.compare_base is not None:
        base_taxonomy, base_issues = load_yaml_with_duplicate_checks(args.compare_base)
        if base_issues:
            print_issues(args.compare_base, base_issues)
        if base_taxonomy is not None:
            print_comparison(args.compare_base, base_taxonomy, args.taxonomy_path, taxonomy)

    return 1 if any(issue.severity == "error" for issue in issues) else 0


def load_yaml_with_duplicate_checks(path: Path) -> tuple[dict[str, Any] | None, list[Issue]]:
    issues: list[Issue] = []
    if not path.is_file():
        return None, [
            Issue("error", "taxonomy_missing", str(path), "taxonomy file does not exist")
        ]

    try:
        import yaml
    except ImportError as exc:
        return None, [
            Issue("error", "pyyaml_missing", str(path), f"PyYAML is required: {exc}")
        ]

    class UniqueKeyLoader(yaml.SafeLoader):
        pass

    def construct_mapping(loader: yaml.SafeLoader, node: Any, deep: bool = False) -> Any:
        seen: set[Any] = set()
        for key_node, _value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            if key in seen:
                mark = key_node.start_mark
                raise DuplicateKeyError(
                    f"duplicate key {key!r} at line {mark.line + 1}, column {mark.column + 1}"
                )
            seen.add(key)
        return yaml.SafeLoader.construct_mapping(loader, node, deep=deep)

    UniqueKeyLoader.add_constructor(
        yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
        construct_mapping,
    )

    try:
        with path.open(encoding="utf-8") as handle:
            payload = yaml.load(handle, Loader=UniqueKeyLoader)
    except DuplicateKeyError as exc:
        return None, [Issue("error", "duplicate_yaml_key", str(path), str(exc))]
    except (OSError, yaml.YAMLError) as exc:
        return None, [Issue("error", "taxonomy_yaml_invalid", str(path), str(exc))]

    if not isinstance(payload, dict):
        return None, [
            Issue("error", "taxonomy_not_object", str(path), "YAML root must be an object")
        ]

    return payload, issues


def validate_taxonomy(taxonomy: dict[str, Any]) -> list[Issue]:
    issues: list[Issue] = []
    courses = taxonomy.get("courses")
    if not isinstance(courses, dict) or not courses:
        issues.append(
            Issue("error", "courses_invalid", "courses", "courses must be a non-empty map")
        )
        return issues

    difficulty_levels = taxonomy.get("difficulty_levels")
    if not isinstance(difficulty_levels, list) or not difficulty_levels:
        issues.append(
            Issue(
                "error",
                "difficulty_levels_invalid",
                "difficulty_levels",
                "difficulty_levels must be a non-empty list",
            )
        )
    else:
        for index, level in enumerate(difficulty_levels):
            level_path = f"difficulty_levels[{index}]"
            if not isinstance(level, dict):
                issues.append(
                    Issue("error", "difficulty_level_invalid", level_path, "must be an object")
                )
                continue
            validate_id(level.get("id"), f"{level_path}.id", issues)

    for course_id, course in courses.items():
        course_path = f"courses.{course_id}"
        validate_id(course_id, course_path, issues)
        if not isinstance(course, dict):
            issues.append(Issue("error", "course_invalid", course_path, "must be an object"))
            continue
        if not _has_text(course.get("name")):
            issues.append(Issue("error", "course_name_missing", course_path, "name is required"))
        topics = course.get("topics")
        if not isinstance(topics, dict) or not topics:
            issues.append(
                Issue("error", "course_topics_invalid", course_path, "topics must be a non-empty map")
            )
            continue
        for topic_id, topic in topics.items():
            topic_path = f"{course_path}.topics.{topic_id}"
            validate_id(topic_id, topic_path, issues)
            if not isinstance(topic, dict):
                issues.append(Issue("error", "topic_invalid", topic_path, "must be an object"))
                continue
            if not _has_text(topic.get("name")):
                issues.append(Issue("error", "topic_name_missing", topic_path, "name is required"))
            subtopics = topic.get("subtopics")
            if subtopics is None:
                continue
            if not isinstance(subtopics, dict):
                issues.append(
                    Issue("error", "subtopics_invalid", topic_path, "subtopics must be a map")
                )
                continue
            for subtopic_id, subtopic in subtopics.items():
                subtopic_path = f"{topic_path}.subtopics.{subtopic_id}"
                validate_id(subtopic_id, subtopic_path, issues)
                if not isinstance(subtopic, dict):
                    issues.append(
                        Issue("error", "subtopic_invalid", subtopic_path, "must be an object")
                    )
                    continue
                if not _has_text(subtopic.get("name")):
                    issues.append(
                        Issue("error", "subtopic_name_missing", subtopic_path, "name is required")
                    )

    issues.extend(validate_course_groups(taxonomy, set(courses)))
    return issues


def validate_course_groups(taxonomy: dict[str, Any], course_ids: set[str]) -> list[Issue]:
    issues: list[Issue] = []
    groups = taxonomy.get("course_groups")
    if groups is None:
        return issues
    if not isinstance(groups, dict):
        return [
            Issue("error", "course_groups_invalid", "course_groups", "must be a map")
        ]
    for group_id, group in groups.items():
        group_path = f"course_groups.{group_id}"
        validate_id(group_id, group_path, issues)
        if not isinstance(group, dict):
            issues.append(Issue("error", "course_group_invalid", group_path, "must be an object"))
            continue
        members = group.get("courses")
        if not isinstance(members, list):
            issues.append(
                Issue("error", "course_group_courses_invalid", group_path, "courses must be a list")
            )
            continue
        for index, member in enumerate(members):
            member_path = f"{group_path}.courses[{index}]"
            validate_id(member, member_path, issues)
            if member not in course_ids:
                issues.append(
                    Issue(
                        "warning",
                        "course_group_unknown_course",
                        member_path,
                        f"course is not defined under courses: {member}",
                    )
                )
    return issues


def validate_id(value: Any, path: str, issues: list[Issue]) -> None:
    if not isinstance(value, str) or not value:
        issues.append(Issue("error", "id_missing", path, "id must be a non-empty string"))
        return
    if not ID_PATTERN.fullmatch(value):
        issues.append(
            Issue(
                "error",
                "id_not_snake_case_ascii",
                path,
                "id must be lowercase snake_case ASCII",
            )
        )


def collect_ids(taxonomy: dict[str, Any]) -> TaxonomyIds:
    ids = TaxonomyIds()
    courses = taxonomy.get("courses")
    if not isinstance(courses, dict):
        return ids
    ids.courses = set(courses)
    for course_id, course in courses.items():
        topics = course.get("topics") if isinstance(course, dict) else None
        if not isinstance(topics, dict):
            continue
        ids.topics_by_course[course_id] = set(topics)
        ids.subtopics_by_topic[course_id] = {}
        for topic_id, topic in topics.items():
            subtopics = topic.get("subtopics") if isinstance(topic, dict) else None
            if isinstance(subtopics, dict):
                ids.subtopics_by_topic[course_id][topic_id] = set(subtopics)
            else:
                ids.subtopics_by_topic[course_id][topic_id] = set()
    return ids


def print_issues(path: Path, issues: list[Issue]) -> None:
    if not issues:
        print(f"{path}: OK")
        return
    print(f"{path}:")
    for issue in issues:
        print(f"- {issue.severity.upper()} {issue.code} {issue.path}: {issue.message}")


def print_comparison(
    base_path: Path,
    base_taxonomy: dict[str, Any],
    target_path: Path,
    target_taxonomy: dict[str, Any],
) -> None:
    base = collect_ids(base_taxonomy)
    target = collect_ids(target_taxonomy)
    print(f"\nID comparison: {base_path} -> {target_path}")
    print_set_delta("courses", base.courses, target.courses)

    for course_id in sorted(base.courses | target.courses):
        base_topics = base.topics_by_course.get(course_id, set())
        target_topics = target.topics_by_course.get(course_id, set())
        if base_topics or target_topics:
            print_set_delta(f"topics[{course_id}]", base_topics, target_topics)
        for topic_id in sorted(base_topics | target_topics):
            base_subtopics = base.subtopics_by_topic.get(course_id, {}).get(topic_id, set())
            target_subtopics = target.subtopics_by_topic.get(course_id, {}).get(topic_id, set())
            if base_subtopics or target_subtopics:
                print_set_delta(
                    f"subtopics[{course_id}.{topic_id}]",
                    base_subtopics,
                    target_subtopics,
                )


def print_set_delta(label: str, base_values: set[str], target_values: set[str]) -> None:
    removed = sorted(base_values - target_values)
    added = sorted(target_values - base_values)
    if not removed and not added:
        return
    print(f"- {label}")
    if removed:
        print(f"  missing_from_target: {', '.join(removed)}")
    if added:
        print(f"  added_in_target: {', '.join(added)}")


def _has_text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


if __name__ == "__main__":
    raise SystemExit(main())
