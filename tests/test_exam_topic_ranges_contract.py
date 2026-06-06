from __future__ import annotations

import copy
import dataclasses
import importlib
import unittest
from typing import Any

from tests.fixtures.bank_factory import all_bank_text


class ExamTopicRangesContractTests(unittest.TestCase):
    def test_loads_topics_ordered_by_order(self) -> None:
        result = _call(
            self,
            "get_ordered_topics",
            _minimal_uni_taxonomy(),
            "algebra",
        )

        self.assertEqual(
            ["factorizacion", "ecuaciones", "inecuaciones"],
            _ids_from_payload(
                result,
                payload_keys=("topics", "ordered_topics", "items", "data"),
            ),
        )

    def test_rejects_duplicate_topic_order_inside_course(self) -> None:
        taxonomy = _minimal_uni_taxonomy()
        taxonomy["courses"]["algebra"]["topics"]["ecuaciones"]["order"] = 10

        result = _validation_result(
            _call(self, "validate_topic_orders", taxonomy, courses=["algebra"])
        )

        self.assertFalse(result["ok"], result)
        error_text = all_bank_text(result["errors"])
        self.assertIn("algebra", error_text)
        self.assertIn("order", error_text)
        self.assertIn("duplicate", error_text)

    def test_reports_topic_without_order_when_course_uses_ranges(self) -> None:
        taxonomy = _minimal_uni_taxonomy()
        taxonomy["courses"]["algebra"]["topics"]["ecuaciones"].pop("order")

        result = _validation_result(
            _call(self, "validate_topic_orders", taxonomy, courses=["algebra"])
        )

        self.assertFalse(result["ok"], result)
        error_text = all_bank_text(result["errors"])
        self.assertIn("ecuaciones", error_text)
        self.assertIn("order", error_text)

    def test_builds_topic_range_from_and_to_topic(self) -> None:
        result = _call(
            self,
            "build_topic_range",
            _minimal_uni_taxonomy(),
            "algebra",
            "factorizacion",
            "ecuaciones",
        )

        self.assertEqual(
            ["factorizacion", "ecuaciones"],
            _ids_from_payload(
                result,
                payload_keys=("topics", "selected_topics", "range", "data"),
            ),
        )

    def test_rejects_topic_range_when_from_order_is_after_to_order(self) -> None:
        result = _validation_result(
            _call(
                self,
                "build_topic_range",
                _minimal_uni_taxonomy(),
                "algebra",
                "inecuaciones",
                "factorizacion",
            )
        )

        self.assertFalse(result["ok"], result)
        error_text = all_bank_text(result["errors"])
        self.assertIn("from", error_text)
        self.assertIn("to", error_text)
        self.assertIn("order", error_text)

    def test_rejects_topic_range_with_topics_from_different_courses(self) -> None:
        result = _validation_result(
            _call(
                self,
                "build_topic_range",
                _minimal_uni_taxonomy(),
                "algebra",
                "factorizacion",
                "fracciones",
            )
        )

        self.assertFalse(result["ok"], result)
        error_text = all_bank_text(result["errors"])
        self.assertIn("fracciones", error_text)
        self.assertIn("course", error_text)

    def test_loads_humanidades_subtopics_ordered_by_order(self) -> None:
        result = _call(
            self,
            "get_ordered_subtopics",
            _minimal_uni_taxonomy(),
            "humanidades",
            "comunicacion_y_lengua",
        )

        self.assertEqual(
            ["comunicacion", "semantica", "morfologia"],
            _ids_from_payload(
                result,
                payload_keys=("subtopics", "ordered_subtopics", "items", "data"),
            ),
        )

    def test_builds_humanidades_subtopic_range_inside_topic(self) -> None:
        result = _call(
            self,
            "build_subtopic_range",
            _minimal_uni_taxonomy(),
            "humanidades",
            "comunicacion_y_lengua",
            "semantica",
            "morfologia",
        )

        self.assertEqual(
            ["semantica", "morfologia"],
            _ids_from_payload(
                result,
                payload_keys=("subtopics", "selected_subtopics", "range", "data"),
            ),
        )

    def test_rejects_duplicate_subtopic_order_inside_same_topic(self) -> None:
        taxonomy = _minimal_uni_taxonomy()
        subtopics = taxonomy["courses"]["humanidades"]["topics"][
            "comunicacion_y_lengua"
        ]["subtopics"]
        subtopics["semantica"]["order"] = 10

        result = _validation_result(
            _call(
                self,
                "validate_subtopic_orders",
                taxonomy,
                "humanidades",
                "comunicacion_y_lengua",
            )
        )

        self.assertFalse(result["ok"], result)
        error_text = all_bank_text(result["errors"])
        self.assertIn("comunicacion_y_lengua", error_text)
        self.assertIn("order", error_text)
        self.assertIn("duplicate", error_text)


def _call(
    test_case: unittest.TestCase,
    function_name: str,
    *args: Any,
    **kwargs: Any,
) -> Any:
    topic_ranges = _load_topic_ranges_module(test_case)
    function = getattr(topic_ranges, function_name, None)
    if function is None:
        test_case.fail(f"Expected admilab.exams.topic_ranges.{function_name}")
    return function(*args, **kwargs)


def _load_topic_ranges_module(test_case: unittest.TestCase) -> Any:
    try:
        return importlib.import_module("admilab.exams.topic_ranges")
    except ModuleNotFoundError as exc:
        if exc.name == "admilab.exams.topic_ranges":
            test_case.fail("Expected admilab.exams.topic_ranges for 004d T004")
        raise


def _validation_result(value: Any) -> dict[str, Any]:
    result = _to_json_ready(value)
    if not isinstance(result, dict):
        raise AssertionError(f"Expected JSON-ready validation result, got: {result!r}")
    for key in ["ok", "errors", "warnings"]:
        if key not in result:
            raise AssertionError(f"Expected validation result with {key}: {result}")
    if not isinstance(result["errors"], list):
        raise AssertionError(f"Expected errors list in validation result: {result}")
    if not isinstance(result["warnings"], list):
        raise AssertionError(f"Expected warnings list in validation result: {result}")
    return result


def _ids_from_payload(value: Any, *, payload_keys: tuple[str, ...]) -> list[str]:
    payload = _to_json_ready(value)
    if isinstance(payload, dict):
        if "ok" in payload:
            if not payload["ok"]:
                raise AssertionError(f"Expected ok result, got: {payload}")
            payload = _first_present(payload, payload_keys)
        elif any(key in payload for key in payload_keys):
            payload = _first_present(payload, payload_keys)
    if not isinstance(payload, list):
        raise AssertionError(f"Expected list payload, got: {payload!r}")
    return [_id_from_entry(entry) for entry in payload]


def _first_present(payload: dict[str, Any], keys: tuple[str, ...]) -> Any:
    for key in keys:
        if key in payload:
            return _to_json_ready(payload[key])
    raise AssertionError(f"Expected one of {keys} in payload: {payload}")


def _id_from_entry(entry: Any) -> str:
    item = _to_json_ready(entry)
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        for key in ["id", "topic", "subtopic", "topic_id", "subtopic_id", "slug"]:
            value = item.get(key)
            if isinstance(value, str) and value:
                return value
    raise AssertionError(f"Expected topic or subtopic id, got: {entry!r}")


def _to_json_ready(value: Any) -> Any:
    if isinstance(value, dict):
        return {key: _to_json_ready(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_to_json_ready(item) for item in value]
    if hasattr(value, "to_dict"):
        return _to_json_ready(value.to_dict())
    if dataclasses.is_dataclass(value):
        return _to_json_ready(dataclasses.asdict(value))
    return value


def _minimal_uni_taxonomy() -> dict[str, Any]:
    return copy.deepcopy(
        {
            "university": {
                "id": "uni",
                "name": "Universidad Nacional de Ingenieria",
            },
            "courses": {
                "algebra": {
                    "name": "Algebra",
                    "topics": {
                        "ecuaciones": {"name": "Ecuaciones", "order": 20},
                        "factorizacion": {"name": "Factorizacion", "order": 10},
                        "inecuaciones": {"name": "Inecuaciones", "order": 30},
                    },
                },
                "aritmetica": {
                    "name": "Aritmetica",
                    "topics": {
                        "fracciones": {"name": "Fracciones", "order": 10},
                    },
                },
                "humanidades": {
                    "name": "Humanidades",
                    "topics": {
                        "comunicacion_y_lengua": {
                            "name": "Comunicacion y Lengua",
                            "order": 10,
                            "subtopics": {
                                "morfologia": {
                                    "name": "Morfologia",
                                    "order": 30,
                                },
                                "comunicacion": {
                                    "name": "Comunicacion",
                                    "order": 10,
                                },
                                "semantica": {
                                    "name": "Semantica",
                                    "order": 20,
                                },
                            },
                        },
                        "literatura": {
                            "name": "Literatura",
                            "order": 20,
                            "subtopics": {
                                "teoria_literaria": {
                                    "name": "Teoria literaria",
                                    "order": 10,
                                },
                            },
                        },
                    },
                },
            },
        }
    )


if __name__ == "__main__":
    unittest.main()
