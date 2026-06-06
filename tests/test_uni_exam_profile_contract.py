from __future__ import annotations

import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import all_bank_text, object_to_dict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
EXAM_PROFILES_PATH = PROJECT_ROOT / "taxonomy" / "exam_profiles.yaml"
UNI_TAXONOMY_PATH = PROJECT_ROOT / "taxonomy" / "uni.yaml"

REQUIRED_UNI_EXAMS = {"aptitud_academica", "matematica", "ciencias"}
UNI_MATEMATICA_QUOTAS = {
    "aritmetica": 10,
    "algebra": 10,
    "geometria": 10,
    "trigonometria": 10,
}
UNI_CIENCIAS_QUOTAS = {
    "fisica": 20,
    "quimica": 20,
}
UNI_APTITUD_DIRECT_QUOTAS = {
    "razonamiento_matematico": 25,
    "razonamiento_verbal": 25,
}


class UniExamProfileContractTests(unittest.TestCase):
    def test_real_uni_profile_exposes_aptitud_academica(self) -> None:
        exams = _real_uni_exams(self)

        self.assertIn("aptitud_academica", exams)

    def test_real_uni_profile_exposes_matematica(self) -> None:
        exams = _real_uni_exams(self)

        self.assertIn("matematica", exams)

    def test_real_uni_profile_exposes_ciencias(self) -> None:
        exams = _real_uni_exams(self)

        self.assertIn("ciencias", exams)

    def test_real_uni_matematica_defines_required_course_quotas(self) -> None:
        exams = _real_uni_exams(self)

        self.assertEqual(
            UNI_MATEMATICA_QUOTAS,
            _direct_course_quotas(exams["matematica"]),
        )

    def test_real_uni_ciencias_defines_required_course_quotas(self) -> None:
        exams = _real_uni_exams(self)

        self.assertEqual(
            UNI_CIENCIAS_QUOTAS,
            _direct_course_quotas(exams["ciencias"]),
        )

    def test_real_uni_aptitud_academica_defines_required_course_quotas(self) -> None:
        exams = _real_uni_exams(self)

        self.assertEqual(
            UNI_APTITUD_DIRECT_QUOTAS,
            _direct_course_quotas(exams["aptitud_academica"]),
        )

    def test_real_uni_aptitud_academica_models_humanidades_as_topic_quotas(
        self,
    ) -> None:
        exams = _real_uni_exams(self)
        aptitud_courses = _courses_by_id(exams["aptitud_academica"])
        humanidades = aptitud_courses.get("humanidades")

        self.assertIsNotNone(humanidades)
        self.assertEqual("topic_quotas", humanidades.get("allocation"))

        humanidades_topics = _topic_quotas(humanidades)
        self.assertTrue(humanidades_topics)
        self.assertTrue(
            all(quota == 5 for quota in humanidades_topics.values()),
            humanidades_topics,
        )

        invented_course_ids = set(humanidades_topics).intersection(aptitud_courses)
        self.assertEqual(set(), invented_course_ids)

    def test_real_uni_profile_validates_courses_and_topic_quotas_against_taxonomy(
        self,
    ) -> None:
        result = _load_real_exam_profiles(self)

        self.assertTrue(result["ok"], all_bank_text(result["errors"]))
        self.assertEqual([], result["errors"])

        profiles = _profiles_payload(result)
        exams = profiles["universities"]["uni"]["exams"]
        self.assertEqual(REQUIRED_UNI_EXAMS, set(exams))

        taxonomy = _load_real_uni_taxonomy(self)
        taxonomy_courses = taxonomy["courses"]
        for exam_id, exam_profile in exams.items():
            for course_entry in exam_profile["courses"]:
                course_id = course_entry["course"]
                with self.subTest(exam=exam_id, course=course_id):
                    self.assertIn(course_id, taxonomy_courses)

                if course_entry.get("allocation") != "topic_quotas":
                    continue

                taxonomy_topics = taxonomy_courses[course_id]["topics"]
                for topic_entry in course_entry["topics"]:
                    topic_id = topic_entry["topic"]
                    with self.subTest(
                        exam=exam_id,
                        course=course_id,
                        topic=topic_id,
                    ):
                        self.assertIn(topic_id, taxonomy_topics)


def _real_uni_exams(test_case: unittest.TestCase) -> dict[str, Any]:
    result = _load_real_exam_profiles(test_case)
    test_case.assertTrue(result["ok"], all_bank_text(result["errors"]))
    profiles = _profiles_payload(result)
    return profiles["universities"]["uni"]["exams"]


def _load_real_exam_profiles(test_case: unittest.TestCase) -> dict[str, Any]:
    try:
        from admilab.exams.profiles import load_exam_profiles
    except ModuleNotFoundError as exc:
        if exc.name == "admilab.exams.profiles":
            test_case.fail("Expected admilab.exams.profiles for 004d T014")
        raise

    return object_to_dict(
        load_exam_profiles(
            EXAM_PROFILES_PATH,
            taxonomy_path=UNI_TAXONOMY_PATH,
        )
    )


def _load_real_uni_taxonomy(test_case: unittest.TestCase) -> dict[str, Any]:
    try:
        import yaml
    except ModuleNotFoundError as exc:
        test_case.fail(f"Expected PyYAML to inspect taxonomy/uni.yaml: {exc}")

    with UNI_TAXONOMY_PATH.open("r", encoding="utf-8") as handle:
        payload = yaml.safe_load(handle)

    if not isinstance(payload, dict):
        test_case.fail("Expected taxonomy/uni.yaml to load as a mapping")
    return payload


def _profiles_payload(result: dict[str, Any]) -> dict[str, Any]:
    payload = (
        result.get("profiles")
        or result.get("exam_profiles")
        or result.get("data")
    )
    if payload is None:
        raise AssertionError(f"Expected validated profiles payload in result: {result}")
    return object_to_dict(payload)


def _courses_by_id(exam_profile: dict[str, Any]) -> dict[str, dict[str, Any]]:
    courses: dict[str, dict[str, Any]] = {}
    for course_entry in exam_profile["courses"]:
        course_id = course_entry["course"]
        if course_id in courses:
            raise AssertionError(f"Duplicate course in exam profile: {course_id}")
        courses[course_id] = course_entry
    return courses


def _direct_course_quotas(exam_profile: dict[str, Any]) -> dict[str, int]:
    return {
        course_entry["course"]: course_entry["quota"]
        for course_entry in exam_profile["courses"]
        if course_entry.get("allocation") is None
    }


def _topic_quotas(course_entry: dict[str, Any] | None) -> dict[str, int]:
    if course_entry is None:
        return {}
    return {
        topic_entry["topic"]: topic_entry["quota"]
        for topic_entry in course_entry.get("topics", [])
    }


if __name__ == "__main__":
    unittest.main()
