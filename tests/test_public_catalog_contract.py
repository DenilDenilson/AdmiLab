from __future__ import annotations

import importlib
import unittest
from pathlib import Path
from typing import Any

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
UNI_TAXONOMY_PATH = PROJECT_ROOT / "taxonomy" / "uni.yaml"
EXAM_PROFILES_PATH = PROJECT_ROOT / "taxonomy" / "exam_profiles.yaml"

SUPPORTED_SELECTION_MODES = {"all_topics", "topic_range", "explicit_topics"}
UNI_MATEMATICA_QUOTAS = {
    "aritmetica": 10,
    "algebra": 10,
    "geometria": 10,
    "trigonometria": 10,
}
INTERNAL_CATALOG_FIELDS = {
    "bank_question_id",
    "image_path",
    "source_path",
    "candidate_id",
    "external_id",
}


class PublicCatalogContractTests(unittest.TestCase):
    def test_public_catalog_exposes_uni_university(self) -> None:
        catalog = _build_public_catalog(self)

        universities = catalog.get("universities")
        self.assertIsInstance(universities, list, catalog)

        uni = _entry_by_id(self, universities, "uni")
        self.assertEqual("UNI", uni.get("label"))

    def test_public_catalog_exposes_uni_exam_profiles(self) -> None:
        catalog = _build_public_catalog(self)

        uni = _entry_by_id(self, catalog.get("universities"), "uni")
        exams = uni.get("exams")
        self.assertIsInstance(exams, list, uni)

        exam_ids = {exam.get("id") for exam in exams if isinstance(exam, dict)}
        self.assertEqual(
            {"aptitud_academica", "matematica", "ciencias"},
            exam_ids,
        )

        matematica = _entry_by_id(self, exams, "matematica")
        self.assertEqual("Matematica", matematica.get("label"))
        self.assertEqual("ordinario", matematica.get("exam_kind"))
        self.assertEqual("fixed_quotas", matematica.get("mode"))

    def test_matematica_exposes_course_quotas_labels_and_selection_modes(
        self,
    ) -> None:
        catalog = _build_public_catalog(self)
        taxonomy = _load_yaml_mapping(self, UNI_TAXONOMY_PATH)
        matematica = _exam_by_id(catalog, self, "matematica")

        self.assertEqual(40, matematica.get("total_questions"))

        courses = _entries_by_id(self, matematica.get("courses"))
        self.assertEqual(set(UNI_MATEMATICA_QUOTAS), set(courses))

        for course_id, quota in UNI_MATEMATICA_QUOTAS.items():
            with self.subTest(course=course_id):
                course = courses[course_id]
                taxonomy_course = _taxonomy_course(self, taxonomy, course_id)
                self.assertEqual(quota, course.get("quota"))
                self.assertEqual(taxonomy_course["name"], course.get("label"))
                self.assertEqual(
                    SUPPORTED_SELECTION_MODES,
                    set(_required_list(self, course, "selection_modes")),
                )

    def test_algebra_exposes_ordered_topics_with_public_shape(self) -> None:
        catalog = _build_public_catalog(self)
        taxonomy = _load_yaml_mapping(self, UNI_TAXONOMY_PATH)
        algebra = _course_by_id(catalog, self, "matematica", "algebra")

        topics = _required_list(self, algebra, "topics")
        expected_topics = _ordered_taxonomy_topics(self, taxonomy, "algebra")
        self.assertEqual(
            [topic["id"] for topic in expected_topics],
            [_required_text(self, topic, "id") for topic in topics],
        )

        for topic in topics:
            topic_id = _required_text(self, topic, "id")
            taxonomy_topic = _taxonomy_topic(self, taxonomy, "algebra", topic_id)
            with self.subTest(topic=topic_id):
                self.assertEqual(taxonomy_topic["name"], topic.get("label"))
                self.assertEqual(taxonomy_topic["order"], topic.get("order"))
                subtopics = _required_list(self, topic, "subtopics")
                self.assertEqual(
                    _ordered_subtopic_ids(taxonomy_topic),
                    [_required_text(self, subtopic, "id") for subtopic in subtopics],
                )
                for subtopic in subtopics:
                    subtopic_id = _required_text(self, subtopic, "id")
                    taxonomy_subtopic = taxonomy_topic["subtopics"][subtopic_id]
                    self.assertEqual(taxonomy_subtopic["name"], subtopic.get("label"))
                    if "order" in taxonomy_subtopic:
                        self.assertEqual(
                            taxonomy_subtopic["order"],
                            subtopic.get("order"),
                        )

    def test_humanidades_preserves_topic_quotas_and_ordered_subtopics(
        self,
    ) -> None:
        catalog = _build_public_catalog(self)
        taxonomy = _load_yaml_mapping(self, UNI_TAXONOMY_PATH)
        profiles = _load_yaml_mapping(self, EXAM_PROFILES_PATH)
        humanidades = _course_by_id(
            catalog,
            self,
            "aptitud_academica",
            "humanidades",
        )

        self.assertEqual("topic_quotas", humanidades.get("allocation"))

        topics = _required_list(self, humanidades, "topics")
        topics_by_id = _entries_by_id(self, topics)
        self.assertEqual(
            set(_profile_topic_ids(self, profiles, "aptitud_academica", "humanidades")),
            set(topics_by_id),
        )

        for topic_id, topic in topics_by_id.items():
            with self.subTest(topic=topic_id):
                self.assertEqual(5, topic.get("quota"))

        comunicacion = topics_by_id["comunicacion_y_lengua"]
        taxonomy_topic = _taxonomy_topic(
            self,
            taxonomy,
            "humanidades",
            "comunicacion_y_lengua",
        )
        self.assertEqual(
            _ordered_subtopic_ids(taxonomy_topic),
            [
                _required_text(self, subtopic, "id")
                for subtopic in _required_list(self, comunicacion, "subtopics")
            ],
        )

    def test_public_catalog_does_not_expose_internal_question_fields(self) -> None:
        catalog = _build_public_catalog(self)

        _assert_forbidden_fields_absent(self, catalog)


def _build_public_catalog(test_case: unittest.TestCase) -> dict[str, Any]:
    service = _load_catalog_service(test_case)
    builder = getattr(service, "build_public_catalog", None)
    if builder is None:
        test_case.fail(
            "Expected admilab.public_catalog.service.build_public_catalog"
        )

    result = builder(
        taxonomy_path=UNI_TAXONOMY_PATH,
        profiles_path=EXAM_PROFILES_PATH,
    )
    if not isinstance(result, dict):
        test_case.fail(f"Expected public catalog dict, got: {result!r}")
    return result


def _load_yaml_mapping(
    test_case: unittest.TestCase,
    path: Path,
) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)
    if not isinstance(payload, dict):
        test_case.fail(f"Expected YAML mapping at {path}: {payload!r}")
    return payload


def _load_catalog_service(test_case: unittest.TestCase) -> Any:
    try:
        return importlib.import_module("admilab.public_catalog.service")
    except ModuleNotFoundError as exc:
        if exc.name in {"admilab.public_catalog", "admilab.public_catalog.service"}:
            test_case.fail("Expected admilab.public_catalog.service for 005 T003")
        raise


def _entry_by_id(
    test_case: unittest.TestCase,
    entries: Any,
    expected_id: str,
) -> dict[str, Any]:
    if not isinstance(entries, list):
        test_case.fail(f"Expected list of entries, got: {entries!r}")

    for entry in entries:
        if isinstance(entry, dict) and entry.get("id") == expected_id:
            return entry

    test_case.fail(f"Expected entry with id {expected_id!r}: {entries!r}")
    raise AssertionError("unreachable")


def _exam_by_id(
    catalog: dict[str, Any],
    test_case: unittest.TestCase,
    exam_id: str,
) -> dict[str, Any]:
    uni = _entry_by_id(test_case, catalog.get("universities"), "uni")
    return _entry_by_id(test_case, uni.get("exams"), exam_id)


def _course_by_id(
    catalog: dict[str, Any],
    test_case: unittest.TestCase,
    exam_id: str,
    course_id: str,
) -> dict[str, Any]:
    exam = _exam_by_id(catalog, test_case, exam_id)
    return _entry_by_id(test_case, exam.get("courses"), course_id)


def _entries_by_id(
    test_case: unittest.TestCase,
    entries: Any,
) -> dict[str, dict[str, Any]]:
    if not isinstance(entries, list):
        test_case.fail(f"Expected list of entries, got: {entries!r}")

    result: dict[str, dict[str, Any]] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            test_case.fail(f"Expected entry mapping, got: {entry!r}")
        entry_id = entry.get("id")
        if not isinstance(entry_id, str) or not entry_id:
            test_case.fail(f"Expected entry with string id, got: {entry!r}")
        if entry_id in result:
            test_case.fail(f"Duplicate entry id {entry_id!r}: {entries!r}")
        result[entry_id] = entry
    return result


def _required_list(
    test_case: unittest.TestCase,
    payload: dict[str, Any],
    key: str,
) -> list[Any]:
    value = payload.get(key)
    if not isinstance(value, list):
        test_case.fail(f"Expected {key!r} list in {payload!r}")
    return value


def _required_text(
    test_case: unittest.TestCase,
    payload: dict[str, Any],
    key: str,
) -> str:
    value = payload.get(key)
    if not isinstance(value, str) or not value:
        test_case.fail(f"Expected {key!r} text in {payload!r}")
    return value


def _taxonomy_course(
    test_case: unittest.TestCase,
    taxonomy: dict[str, Any],
    course_id: str,
) -> dict[str, Any]:
    courses = taxonomy.get("courses")
    if not isinstance(courses, dict):
        test_case.fail(f"Expected taxonomy courses mapping: {taxonomy!r}")
    course = courses.get(course_id)
    if not isinstance(course, dict):
        test_case.fail(f"Expected taxonomy course {course_id!r}: {courses!r}")
    return course


def _taxonomy_topic(
    test_case: unittest.TestCase,
    taxonomy: dict[str, Any],
    course_id: str,
    topic_id: str,
) -> dict[str, Any]:
    course = _taxonomy_course(test_case, taxonomy, course_id)
    topics = course.get("topics")
    if not isinstance(topics, dict):
        test_case.fail(f"Expected taxonomy topics for {course_id!r}: {course!r}")
    topic = topics.get(topic_id)
    if not isinstance(topic, dict):
        test_case.fail(f"Expected taxonomy topic {topic_id!r}: {topics!r}")
    return topic


def _ordered_taxonomy_topics(
    test_case: unittest.TestCase,
    taxonomy: dict[str, Any],
    course_id: str,
) -> list[dict[str, Any]]:
    course = _taxonomy_course(test_case, taxonomy, course_id)
    topics = course.get("topics")
    if not isinstance(topics, dict):
        test_case.fail(f"Expected taxonomy topics for {course_id!r}: {course!r}")

    ordered: list[dict[str, Any]] = []
    for topic_id, topic in sorted(
        topics.items(),
        key=lambda item: item[1]["order"],
    ):
        if not isinstance(topic, dict):
            test_case.fail(f"Expected taxonomy topic mapping: {topic!r}")
        ordered.append(
            {
                "id": topic_id,
                "label": topic.get("name"),
                "order": topic.get("order"),
            }
        )
    return ordered


def _ordered_subtopic_ids(topic: dict[str, Any]) -> list[str]:
    subtopics = topic.get("subtopics")
    if not isinstance(subtopics, dict):
        return []
    return [
        str(subtopic_id)
        for subtopic_id, _ in sorted(
            subtopics.items(),
            key=lambda item: item[1].get("order", 10**9),
        )
    ]


def _profile_topic_ids(
    test_case: unittest.TestCase,
    profiles: dict[str, Any],
    exam_id: str,
    course_id: str,
) -> list[str]:
    exam = (
        profiles.get("universities", {})
        .get("uni", {})
        .get("exams", {})
        .get(exam_id)
    )
    if not isinstance(exam, dict):
        test_case.fail(f"Expected profile exam {exam_id!r}: {profiles!r}")

    for course in exam.get("courses", []):
        if isinstance(course, dict) and course.get("course") == course_id:
            topics = course.get("topics")
            if not isinstance(topics, list):
                test_case.fail(f"Expected profile topic quotas: {course!r}")
            return [
                topic["topic"]
                for topic in topics
                if isinstance(topic, dict) and isinstance(topic.get("topic"), str)
            ]

    test_case.fail(f"Expected profile course {course_id!r}: {exam!r}")
    raise AssertionError("unreachable")


def _assert_forbidden_fields_absent(
    test_case: unittest.TestCase,
    value: Any,
) -> None:
    if isinstance(value, dict):
        forbidden = INTERNAL_CATALOG_FIELDS.intersection(value)
        if forbidden:
            test_case.fail(f"Catalog exposes internal field(s) {sorted(forbidden)}")
        for child in value.values():
            _assert_forbidden_fields_absent(test_case, child)
    elif isinstance(value, list):
        for child in value:
            _assert_forbidden_fields_absent(test_case, child)
