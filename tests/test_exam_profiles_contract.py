from __future__ import annotations

import copy
import importlib
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import all_bank_text, object_to_dict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
UNI_TAXONOMY_PATH = PROJECT_ROOT / "taxonomy" / "uni.yaml"
REQUIRED_UNI_EXAMS = {"aptitud_academica", "matematica", "ciencias"}


class ExamProfilesContractTests(unittest.TestCase):
    def test_loader_accepts_versioned_uni_profiles_root(self) -> None:
        profiles = _minimal_uni_profiles()
        with tempfile.TemporaryDirectory() as tempdir:
            profiles_path = Path(tempdir) / "exam_profiles.yaml"
            _write_yaml(profiles_path, profiles)

            result = _load_profiles(
                self,
                profiles_path,
                taxonomy_path=UNI_TAXONOMY_PATH,
            )

        self.assertTrue(result["ok"], result)
        loaded_profiles = _profiles_payload(result)
        self.assertEqual(1, loaded_profiles["version"])
        self.assertIn("universities", loaded_profiles)
        self.assertIn("uni", loaded_profiles["universities"])

    def test_missing_version_is_rejected(self) -> None:
        profiles = _without_key(_minimal_uni_profiles(), "version")

        result = _validate_profiles(self, profiles)

        self.assertFalse(result["ok"], result)
        self.assertIn("version", all_bank_text(result["errors"]))

    def test_missing_universities_is_rejected(self) -> None:
        profiles = _without_key(_minimal_uni_profiles(), "universities")

        result = _validate_profiles(self, profiles)

        self.assertFalse(result["ok"], result)
        self.assertIn("universities", all_bank_text(result["errors"]))

    def test_university_must_exist_in_taxonomy(self) -> None:
        profiles = _minimal_uni_profiles()
        profiles["universities"]["inventada"] = profiles["universities"].pop("uni")

        result = _validate_profiles(self, profiles)

        self.assertFalse(result["ok"], result)
        errors_text = all_bank_text(result["errors"])
        self.assertIn("inventada", errors_text)
        self.assertTrue(
            "university" in errors_text or "universities" in errors_text,
            errors_text,
        )

    def test_uni_profiles_must_include_required_exam_types(self) -> None:
        profiles = _minimal_uni_profiles()
        exams = profiles["universities"]["uni"]["exams"]
        exams.pop("ciencias")

        result = _validate_profiles(self, profiles)

        self.assertFalse(result["ok"], result)
        self.assertIn("ciencias", all_bank_text(result["errors"]))

    def test_valid_uni_profiles_reference_courses_from_uni_taxonomy(self) -> None:
        profiles = _minimal_uni_profiles()

        result = _validate_profiles(self, profiles)

        self.assertTrue(result["ok"], result)
        exams = profiles["universities"]["uni"]["exams"]
        self.assertEqual(REQUIRED_UNI_EXAMS, set(exams))
        self.assertEqual("fixed_quotas", exams["matematica"]["mode"])
        self.assertEqual("fixed_quotas", exams["ciencias"]["mode"])

    def test_profile_rejects_invented_courses(self) -> None:
        profiles = _minimal_uni_profiles()
        profiles["universities"]["uni"]["exams"]["matematica"]["courses"][0][
            "course"
        ] = "calculo_inventado"

        result = _validate_profiles(self, profiles)

        self.assertFalse(result["ok"], result)
        self.assertIn("calculo_inventado", all_bank_text(result["errors"]))
        self.assertIn("course", all_bank_text(result["errors"]))

    def test_topic_quotas_must_reference_topics_under_the_course(self) -> None:
        profiles = _minimal_uni_profiles()
        humanidades = profiles["universities"]["uni"]["exams"]["aptitud_academica"][
            "courses"
        ][2]
        humanidades["topics"][0]["topic"] = "tema_inventado"

        result = _validate_profiles(self, profiles)

        self.assertFalse(result["ok"], result)
        self.assertIn("tema_inventado", all_bank_text(result["errors"]))
        self.assertIn("topic", all_bank_text(result["errors"]))

    def test_fixed_quotas_reject_missing_or_non_positive_course_quota(self) -> None:
        for quota in [None, 0, -1]:
            with self.subTest(quota=quota):
                profiles = _minimal_uni_profiles()
                course_entry = profiles["universities"]["uni"]["exams"]["matematica"][
                    "courses"
                ][0]
                if quota is None:
                    course_entry.pop("quota")
                else:
                    course_entry["quota"] = quota

                result = _validate_profiles(self, profiles)

                self.assertFalse(result["ok"], result)
                self.assertIn("quota", all_bank_text(result["errors"]))

    def test_fixed_quotas_mode_requires_course_quotas(self) -> None:
        profiles = _minimal_uni_profiles()
        profiles["universities"]["uni"]["exams"]["matematica"]["mode"] = "manual"

        result = _validate_profiles(self, profiles)

        self.assertFalse(result["ok"], result)
        self.assertIn("mode", all_bank_text(result["errors"]))
        self.assertIn("fixed_quotas", all_bank_text(result["errors"]))

    def test_topic_quotas_require_positive_topic_quota(self) -> None:
        for quota in [None, 0, -1]:
            with self.subTest(quota=quota):
                profiles = _minimal_uni_profiles()
                topic_entry = profiles["universities"]["uni"]["exams"][
                    "aptitud_academica"
                ]["courses"][2]["topics"][0]
                if quota is None:
                    topic_entry.pop("quota")
                else:
                    topic_entry["quota"] = quota

                result = _validate_profiles(self, profiles)

                self.assertFalse(result["ok"], result)
                self.assertIn("quota", all_bank_text(result["errors"]))
                self.assertIn("topic", all_bank_text(result["errors"]))


def _load_profiles(
    test_case: unittest.TestCase,
    profiles_path: Path,
    *,
    taxonomy_path: Path,
) -> dict[str, Any]:
    profiles_module = _load_profiles_module(test_case)
    loader = getattr(profiles_module, "load_exam_profiles", None)
    if loader is None:
        test_case.fail("Expected admilab.exams.profiles.load_exam_profiles")
    return object_to_dict(loader(profiles_path, taxonomy_path=taxonomy_path))


def _validate_profiles(
    test_case: unittest.TestCase,
    profiles: dict[str, Any],
) -> dict[str, Any]:
    profiles_module = _load_profiles_module(test_case)
    validator = getattr(profiles_module, "validate_exam_profiles", None)
    if validator is None:
        test_case.fail("Expected admilab.exams.profiles.validate_exam_profiles")
    return object_to_dict(validator(profiles, taxonomy=_minimal_uni_taxonomy()))


def _load_profiles_module(test_case: unittest.TestCase) -> Any:
    try:
        return importlib.import_module("admilab.exams.profiles")
    except ModuleNotFoundError as exc:
        if exc.name == "admilab.exams.profiles":
            test_case.fail("Expected admilab.exams.profiles for 004d T002")
        raise


def _profiles_payload(result: dict[str, Any]) -> dict[str, Any]:
    payload = (
        result.get("profiles")
        or result.get("exam_profiles")
        or result.get("data")
    )
    if payload is None:
        raise AssertionError(f"Expected validated profiles payload in result: {result}")
    return object_to_dict(payload)


def _minimal_uni_profiles() -> dict[str, Any]:
    return {
        "version": 1,
        "universities": {
            "uni": {
                "label": "UNI",
                "exams": {
                    "aptitud_academica": {
                        "label": "Aptitud academica",
                        "exam_kind": "ordinario",
                        "mode": "fixed_quotas",
                        "courses": [
                            {
                                "course": "razonamiento_matematico",
                                "quota": 25,
                            },
                            {
                                "course": "razonamiento_verbal",
                                "quota": 25,
                            },
                            {
                                "course": "humanidades",
                                "allocation": "topic_quotas",
                                "topics": [
                                    {
                                        "topic": "comunicacion_y_lengua",
                                        "quota": 5,
                                    },
                                    {
                                        "topic": "literatura",
                                        "quota": 5,
                                    },
                                ],
                            },
                        ],
                    },
                    "matematica": {
                        "label": "Matematica",
                        "exam_kind": "ordinario",
                        "mode": "fixed_quotas",
                        "courses": [
                            {"course": "aritmetica", "quota": 10},
                            {"course": "algebra", "quota": 10},
                            {"course": "geometria", "quota": 10},
                            {"course": "trigonometria", "quota": 10},
                        ],
                    },
                    "ciencias": {
                        "label": "Ciencias",
                        "exam_kind": "ordinario",
                        "mode": "fixed_quotas",
                        "courses": [
                            {"course": "fisica", "quota": 20},
                            {"course": "quimica", "quota": 20},
                        ],
                    },
                },
            }
        },
    }


def _without_key(payload: dict[str, Any], key: str) -> dict[str, Any]:
    copied = copy.deepcopy(payload)
    copied.pop(key)
    return copied


def _minimal_uni_taxonomy() -> dict[str, Any]:
    return {
        "university": {
            "id": "uni",
            "name": "Universidad Nacional de Ingenieria",
        },
        "courses": {
            "razonamiento_matematico": {
                "name": "Razonamiento Matematico",
                "topics": {
                    "sucesiones_y_series": {"name": "Sucesiones y series"},
                },
            },
            "razonamiento_verbal": {
                "name": "Razonamiento Verbal",
                "topics": {
                    "comprension_lectora": {"name": "Comprension lectora"},
                },
            },
            "humanidades": {
                "name": "Humanidades",
                "topics": {
                    "comunicacion_y_lengua": {
                        "name": "Comunicacion y Lengua",
                    },
                    "literatura": {"name": "Literatura"},
                },
            },
            "aritmetica": {"name": "Aritmetica", "topics": {}},
            "algebra": {"name": "Algebra", "topics": {}},
            "geometria": {"name": "Geometria", "topics": {}},
            "trigonometria": {"name": "Trigonometria", "topics": {}},
            "fisica": {"name": "Fisica", "topics": {}},
            "quimica": {"name": "Quimica", "topics": {}},
        },
    }


def _write_yaml(path: Path, payload: dict[str, Any]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=True, indent=2, sort_keys=True)
        handle.write("\n")


if __name__ == "__main__":
    unittest.main()
