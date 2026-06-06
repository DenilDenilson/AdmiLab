from __future__ import annotations

import dataclasses
import importlib
import unittest
from typing import Any

from tests.fixtures.bank_factory import all_bank_text


UNI_MATEMATICA_QUOTAS = {
    "aritmetica": 10,
    "algebra": 10,
    "geometria": 10,
    "trigonometria": 10,
}


class DynamicExamRequestContractTests(unittest.TestCase):
    def test_fixed_quotas_profile_builds_dynamic_exam_request(self) -> None:
        module = _load_dynamic_request_module(self)
        self.assertTrue(
            hasattr(module, "DynamicExamRequest"),
            "Expected admilab.exams.dynamic_request.DynamicExamRequest",
        )

        result = _build_request(self, _valid_payload())

        self.assertTrue(result["ok"], result)
        self.assertEqual([], result["errors"])
        request = _normalized_request(result)
        self.assertEqual("uni", request["university"])
        self.assertEqual("matematica", request["exam_type"])
        self.assertEqual("fixed_quotas", request["profile_mode"])
        self.assertEqual(40, _total_questions(request))
        self.assertTrue(_flag(request, "include_answer_key"))
        self.assertEqual(123, _flag(request, "random_seed"))

    def test_all_topics_selection_expands_ordered_taxonomy_topics(self) -> None:
        result = _build_request(self, _valid_payload())

        self.assertTrue(result["ok"], result)
        algebra_selection = _topic_selection(
            _normalized_request(result),
            "algebra",
        )
        self.assertEqual("all_topics", algebra_selection["mode"])
        self.assertEqual(
            ["factorizacion", "ecuaciones", "inecuaciones"],
            _selected_topics(algebra_selection),
        )

    def test_topic_range_selection_uses_topic_ranges_expectation(self) -> None:
        topic_selections = _all_topics_selections()
        topic_selections["algebra"] = {
            "mode": "topic_range",
            "from_topic": "factorizacion",
            "to_topic": "inecuaciones",
        }

        result = _build_request(
            self,
            _valid_payload(topic_selections=topic_selections),
        )

        self.assertTrue(result["ok"], result)
        algebra_selection = _topic_selection(
            _normalized_request(result),
            "algebra",
        )
        self.assertEqual("topic_range", algebra_selection["mode"])
        self.assertEqual("factorizacion", algebra_selection["from_topic"])
        self.assertEqual("inecuaciones", algebra_selection["to_topic"])
        self.assertEqual(
            ["factorizacion", "ecuaciones", "inecuaciones"],
            _selected_topics(algebra_selection),
        )

    def test_uni_matematica_quotas_are_derived_from_profile(self) -> None:
        result = _build_request(self, _valid_payload())

        self.assertTrue(result["ok"], result)
        request = _normalized_request(result)
        self.assertEqual(UNI_MATEMATICA_QUOTAS, _course_quota_map(request))
        self.assertEqual(40, _total_questions(request))

    def test_rejects_bank_question_id_field(self) -> None:
        result = _validate_request(
            self,
            _valid_payload(bank_question_id="internal-q001"),
        )

        self.assertFalse(result["ok"], result)
        self.assertIn("bank_question_id", all_bank_text(result["errors"]))

    def test_rejects_bank_question_ids_field(self) -> None:
        result = _validate_request(
            self,
            _valid_payload(bank_question_ids=["internal-q001"]),
        )

        self.assertFalse(result["ok"], result)
        self.assertIn("bank_question_ids", all_bank_text(result["errors"]))

    def test_rejects_question_ids_field(self) -> None:
        result = _validate_request(
            self,
            _valid_payload(question_ids=["q001"]),
        )

        self.assertFalse(result["ok"], result)
        self.assertIn("question_ids", all_bank_text(result["errors"]))

    def test_rejects_selected_questions_field(self) -> None:
        result = _validate_request(
            self,
            _valid_payload(selected_questions=["internal-q001"]),
        )

        self.assertFalse(result["ok"], result)
        self.assertIn("selected_questions", all_bank_text(result["errors"]))


def _build_request(
    test_case: unittest.TestCase,
    payload: dict[str, Any],
) -> dict[str, Any]:
    module = _load_dynamic_request_module(test_case)
    builder = getattr(module, "build_dynamic_exam_request", None)
    if builder is None:
        test_case.fail(
            "Expected admilab.exams.dynamic_request.build_dynamic_exam_request"
        )
    return _validation_result(
        builder(payload, _minimal_uni_profiles(), _minimal_uni_taxonomy())
    )


def _validate_request(
    test_case: unittest.TestCase,
    payload: dict[str, Any],
) -> dict[str, Any]:
    module = _load_dynamic_request_module(test_case)
    validator = getattr(module, "validate_dynamic_exam_request", None)
    if validator is None:
        test_case.fail(
            "Expected admilab.exams.dynamic_request.validate_dynamic_exam_request"
        )
    return _validation_result(
        validator(payload, _minimal_uni_profiles(), _minimal_uni_taxonomy())
    )


def _load_dynamic_request_module(test_case: unittest.TestCase) -> Any:
    try:
        return importlib.import_module("admilab.exams.dynamic_request")
    except ModuleNotFoundError as exc:
        if exc.name == "admilab.exams.dynamic_request":
            test_case.fail(
                "Expected admilab.exams.dynamic_request for 004d T006"
            )
        raise


def _validation_result(value: Any) -> dict[str, Any]:
    result = _to_json_ready(value)
    if not isinstance(result, dict):
        raise AssertionError(f"Expected JSON-ready result, got: {result!r}")
    for key in ["ok", "request", "errors", "warnings"]:
        if key not in result:
            raise AssertionError(f"Expected result with {key}: {result}")
    if not isinstance(result["errors"], list):
        raise AssertionError(f"Expected errors list in result: {result}")
    if not isinstance(result["warnings"], list):
        raise AssertionError(f"Expected warnings list in result: {result}")
    return result


def _normalized_request(result: dict[str, Any]) -> dict[str, Any]:
    request = result.get("request")
    if request is None:
        raise AssertionError(f"Expected normalized request in result: {result}")
    request_payload = _to_json_ready(request)
    if not isinstance(request_payload, dict):
        raise AssertionError(f"Expected request mapping, got: {request!r}")
    return request_payload


def _topic_selection(request: dict[str, Any], course: str) -> dict[str, Any]:
    selections = request.get("topic_selections")
    if isinstance(selections, dict):
        selection = selections.get(course)
    elif isinstance(selections, list):
        selection = next(
            (
                item
                for item in selections
                if isinstance(item, dict) and item.get("course") == course
            ),
            None,
        )
    else:
        selection = None
    if not isinstance(selection, dict):
        raise AssertionError(
            f"Expected topic selection for {course}: {request}"
        )
    return selection


def _selected_topics(selection: dict[str, Any]) -> list[str]:
    topics = selection.get("selected_topics")
    if not isinstance(topics, list):
        raise AssertionError(f"Expected selected_topics list: {selection}")
    return [_id_from_entry(topic) for topic in topics]


def _course_quota_map(request: dict[str, Any]) -> dict[str, int]:
    course_quotas = request.get("course_quotas")
    if isinstance(course_quotas, dict):
        return {
            str(course): _quota_value(payload)
            for course, payload in course_quotas.items()
        }
    if isinstance(course_quotas, list):
        return {
            str(entry["course"]): _quota_value(entry)
            for entry in course_quotas
            if isinstance(entry, dict) and "course" in entry
        }
    raise AssertionError(f"Expected course_quotas in request: {request}")


def _quota_value(payload: Any) -> int:
    if isinstance(payload, int) and not isinstance(payload, bool):
        return payload
    if isinstance(payload, dict):
        quota = payload.get("quota")
        if isinstance(quota, int) and not isinstance(quota, bool):
            return quota
    raise AssertionError(f"Expected positive quota payload, got: {payload!r}")


def _total_questions(request: dict[str, Any]) -> int:
    for key in ["total_quota", "total_questions"]:
        value = request.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            return value
    raise AssertionError(f"Expected total_quota or total_questions: {request}")


def _flag(request: dict[str, Any], name: str) -> Any:
    if name in request:
        return request[name]
    flags = request.get("flags")
    if isinstance(flags, dict) and name in flags:
        return flags[name]
    raise AssertionError(f"Expected {name} flag in request: {request}")


def _id_from_entry(entry: Any) -> str:
    item = _to_json_ready(entry)
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        for key in ["id", "topic", "topic_id", "slug"]:
            value = item.get(key)
            if isinstance(value, str) and value:
                return value
    raise AssertionError(f"Expected topic id, got: {entry!r}")


def _to_json_ready(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _to_json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_json_ready(item) for item in value]
    if hasattr(value, "to_dict"):
        return _to_json_ready(value.to_dict())
    if dataclasses.is_dataclass(value):
        return _to_json_ready(dataclasses.asdict(value))
    return value


def _valid_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "university": "uni",
        "exam_type": "matematica",
        "topic_selections": _all_topics_selections(),
        "include_answer_key": True,
        "random_seed": 123,
    }
    payload.update(overrides)
    return payload


def _all_topics_selections() -> dict[str, dict[str, str]]:
    return {course: {"mode": "all_topics"} for course in UNI_MATEMATICA_QUOTAS}


def _minimal_uni_profiles() -> dict[str, Any]:
    return {
        "version": 1,
        "universities": {
            "uni": {
                "label": "UNI",
                "exams": {
                    "aptitud_academica": _fixed_exam(
                        "Aptitud academica",
                        [
                            {"course": "razonamiento_matematico", "quota": 25},
                            {"course": "razonamiento_verbal", "quota": 25},
                            {
                                "course": "humanidades",
                                "allocation": "topic_quotas",
                                "topics": [
                                    {"topic": "comunicacion_y_lengua", "quota": 5},
                                    {"topic": "literatura", "quota": 5},
                                ],
                            },
                        ],
                    ),
                    "matematica": _fixed_exam(
                        "Matematica",
                        _quota_entries(UNI_MATEMATICA_QUOTAS),
                    ),
                    "ciencias": _fixed_exam(
                        "Ciencias",
                        _quota_entries({"fisica": 20, "quimica": 20}),
                    ),
                },
            }
        },
    }


def _minimal_uni_taxonomy() -> dict[str, Any]:
    return {
        "university": {
            "id": "uni",
            "name": "Universidad Nacional de Ingenieria",
        },
        "courses": {
            "razonamiento_matematico": _course("Razonamiento Matematico", "sucesiones_y_series"),
            "razonamiento_verbal": _course("Razonamiento Verbal", "comprension_lectora"),
            "humanidades": _course("Humanidades", "comunicacion_y_lengua", "literatura"),
            "aritmetica": _course("Aritmetica", "numeros_reales", "fracciones"),
            "algebra": _course("Algebra", "factorizacion", "ecuaciones", "inecuaciones"),
            "geometria": _course("Geometria", "triangulos"),
            "trigonometria": _course("Trigonometria", "identidades"),
            "fisica": _course("Fisica", "cinematica"),
            "quimica": _course("Quimica", "estequiometria"),
        },
    }


def _fixed_exam(label: str, courses: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "label": label,
        "exam_kind": "ordinario",
        "mode": "fixed_quotas",
        "courses": courses,
    }


def _quota_entries(quotas: dict[str, int]) -> list[dict[str, Any]]:
    return [
        {"course": course, "quota": quota}
        for course, quota in quotas.items()
    ]


def _course(name: str, *topics: str) -> dict[str, Any]:
    return {
        "name": name,
        "topics": {
            topic: {"name": topic.replace("_", " "), "order": order}
            for order, topic in enumerate(topics, start=10)
        },
    }


if __name__ == "__main__":
    unittest.main()
