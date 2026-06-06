from __future__ import annotations

import dataclasses
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any


FORBIDDEN_EXACT_SELECTOR_FIELDS = {
    "bank_question_id",
    "bank_question_ids",
    "question_ids",
    "selected_questions",
}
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


class WorkbenchDynamicExamWizardContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.data_dir = self.tmp_path / "data"
        self.taxonomy_path = self.tmp_path / "taxonomy" / "uni.yaml"
        self.db_path = self.data_dir / "approved" / "question_bank.sqlite"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_changing_university_resets_incompatible_exam_type(self) -> None:
        state = {
            "university": "uni",
            "exam_type": "pregrado_general",
            "topic_selections": {
                "algebra": {
                    "mode": "topic_range",
                    "from_topic": "factorizacion",
                    "to_topic": "ecuaciones",
                },
            },
            "include_answer_key": True,
        }

        normalized = _normalize_wizard_state(self, state)

        self.assertEqual("uni", normalized["university"])
        self.assertIsNone(normalized.get("exam_type"))
        self.assertEqual({}, _selection_map(normalized.get("topic_selections")))
        self.assertTrue(normalized["include_answer_key"])

    def test_changing_exam_resets_topic_selections_for_incompatible_courses(
        self,
    ) -> None:
        state = _wizard_state(
            exam_type="ciencias",
            topic_selections={
                "algebra": {
                    "mode": "topic_range",
                    "from_topic": "factorizacion",
                    "to_topic": "ecuaciones",
                },
                "fisica": {
                    "mode": "topic_range",
                    "from_topic": "cinematica",
                    "to_topic": "dinamica",
                },
            },
        )

        normalized = _normalize_wizard_state(self, state)

        selections = _selection_map(normalized.get("topic_selections"))
        self.assertNotIn("algebra", selections)
        self.assertIn("fisica", selections)
        self.assertEqual("topic_range", selections["fisica"]["mode"])
        self.assertLessEqual(set(selections), set(UNI_CIENCIAS_QUOTAS))

    def test_builds_dynamic_request_from_wizard_steps(self) -> None:
        result = _build_request_from_wizard(
            self,
            _wizard_state(
                topic_selections={
                    "aritmetica": {"mode": "all_topics"},
                    "algebra": {
                        "mode": "topic_range",
                        "from_topic": "factorizacion",
                        "to_topic": "ecuaciones",
                    },
                    "geometria": {"mode": "all_topics"},
                    "trigonometria": {"mode": "all_topics"},
                },
                alias="Salon A",
                watermark_text="AdmiLab UNI",
                random_seed=123,
            ),
        )

        self.assertTrue(result["ok"], result)
        self.assertEqual([], result["errors"])
        request = _request_payload(result)
        self.assertEqual("uni", request["university"])
        self.assertEqual("matematica", request["exam_type"])
        self.assertEqual("fixed_quotas", request["profile_mode"])
        self.assertEqual(40, _total_questions(request))
        self.assertTrue(request["include_answer_key"])
        self.assertEqual("Salon A", request["alias"])
        self.assertEqual("AdmiLab UNI", request["watermark_text"])
        self.assertEqual(123, request["random_seed"])

        algebra_selection = _topic_selection(request, "algebra")
        self.assertEqual("topic_range", algebra_selection["mode"])
        self.assertEqual("factorizacion", algebra_selection["from_topic"])
        self.assertEqual("ecuaciones", algebra_selection["to_topic"])
        self.assertEqual(
            ["factorizacion", "ecuaciones"],
            _selected_topic_ids(algebra_selection),
        )

    def test_build_request_includes_quotas_derived_from_profile(self) -> None:
        result = _build_request_from_wizard(self, _wizard_state())

        self.assertTrue(result["ok"], result)
        request = _request_payload(result)
        self.assertEqual(UNI_MATEMATICA_QUOTAS, _course_quota_map(request))
        self.assertEqual(40, _total_questions(request))

    def test_generation_preview_disables_generation_when_can_generate_is_false(
        self,
    ) -> None:
        actions = _load_actions(self, required="WorkbenchSettings")
        calls: dict[str, Any] = {}

        def fake_availability_func(
            request: Any,
            *,
            db_path: str | Path,
        ) -> dict[str, Any]:
            calls["request"] = _to_json_ready(request)
            calls["db_path"] = Path(db_path)
            return {
                "can_generate": False,
                "total_required": 40,
                "total_available": 35,
                "courses": [
                    {
                        "course": "algebra",
                        "quota": 10,
                        "available": 5,
                        "can_fill_quota": False,
                        "topics": [],
                    },
                ],
                "errors": [
                    {
                        "severity": "error",
                        "code": "course_quota_insufficient",
                        "field": "course_quotas.algebra",
                        "message": "course algebra is below the required quota",
                    }
                ],
                "warnings": [],
            }

        preview = _build_generation_preview(
            self,
            _wizard_state(),
            settings=actions.WorkbenchSettings(
                data_dir=self.data_dir,
                taxonomy_path=self.taxonomy_path,
                db_path=self.db_path,
                reviewed_by="mary",
            ),
            availability_func=fake_availability_func,
        )

        self.assertFalse(preview["can_generate"], preview)
        self.assertTrue(preview["generation_disabled"], preview)
        self.assertEqual(self.db_path, calls["db_path"])
        self.assertEqual("matematica", calls["request"]["exam_type"])
        self.assertEqual("matematica", preview["request"]["exam_type"])
        self.assertFalse(preview["availability"]["can_generate"])
        self.assertEqual(
            "course_quota_insufficient",
            preview["availability"]["errors"][0]["code"],
        )

    def test_build_request_uses_allowed_wizard_field_whitelist(self) -> None:
        result = _build_request_from_wizard(
            self,
            _wizard_state(
                question_count=1,
                course="algebra",
                topic="factorizacion",
                subtopic="producto_notable",
                difficulty="facil",
                source_name="UI-only source",
                question_year=2024,
                exam_period="2024-I",
                has_correct_answer=True,
                exam_label="Matematica UI label",
                course_label="Algebra UI label",
                output_dir="/tmp/should-not-enter-request",
                show_bank_table=True,
                availability_rows=[{"course": "algebra", "available": 99}],
            ),
        )

        self.assertTrue(result["ok"], result)
        request = _request_payload(result)
        for field_name in [
            "question_count",
            "course",
            "topic",
            "subtopic",
            "difficulty",
            "source_name",
            "question_year",
            "exam_period",
            "has_correct_answer",
            "exam_label",
            "course_label",
            "output_dir",
            "show_bank_table",
            "availability_rows",
        ]:
            self.assertNotIn(field_name, request)

        serialized = _json_text(request)
        self.assertNotIn("/tmp/should-not-enter-request", serialized)
        self.assertNotIn("ui-only source", serialized)
        self.assertEqual(UNI_MATEMATICA_QUOTAS, _course_quota_map(request))

    def test_exact_question_ids_are_dropped_before_request_validation(self) -> None:
        state = _wizard_state(
            bank_question_id="internal-q001",
            bank_question_ids=["internal-q001", "internal-q002"],
            question_ids=["q001"],
            selected_questions=["internal-q001"],
            topic_selections={
                "aritmetica": {"mode": "all_topics"},
                "algebra": {
                    "mode": "topic_range",
                    "from_topic": "factorizacion",
                    "to_topic": "ecuaciones",
                    "bank_question_ids": ["nested-internal-q001"],
                    "selected_questions": ["nested-internal-q001"],
                },
                "geometria": {"mode": "all_topics"},
                "trigonometria": {"mode": "all_topics"},
            },
        )

        result = _build_request_from_wizard(self, state)

        self.assertTrue(result["ok"], result)
        self.assertEqual([], result["errors"])
        serialized = _json_text(result)
        for field_name in FORBIDDEN_EXACT_SELECTOR_FIELDS:
            self.assertNotIn(field_name, serialized)
        self.assertNotIn("internal-q001", serialized)
        self.assertNotIn("nested-internal-q001", serialized)

    def test_workbench_option_index_handles_blank_and_trimmed_values(self) -> None:
        try:
            from admilab.workbench import app
        except ModuleNotFoundError as exc:
            self.fail("Expected admilab.workbench.app for dynamic exam wizard")
            raise exc

        options = ["uni", "san_marcos", "callao"]

        self.assertEqual(0, app._option_index(options, None))
        self.assertEqual(0, app._option_index(options, ""))
        self.assertEqual(0, app._option_index(options, " unknown "))
        self.assertEqual(1, app._option_index(options, " san_marcos "))
        self.assertEqual(2, app._option_index(options, "missing", default_last=True))

    def test_generate_dynamic_exam_from_workbench_delegates_to_dynamic_generator(
        self,
    ) -> None:
        actions = _load_actions(
            self,
            required="generate_dynamic_exam_from_workbench",
        )
        settings = actions.WorkbenchSettings(
            data_dir=self.data_dir,
            taxonomy_path=self.taxonomy_path,
            db_path=self.db_path,
            reviewed_by="mary",
        )
        generator_calls: list[dict[str, Any]] = []
        availability_calls: list[dict[str, Any]] = []

        def fake_availability_func(
            request: Any,
            *,
            db_path: str | Path,
        ) -> dict[str, Any]:
            availability_calls.append(
                {
                    "request": _to_json_ready(request),
                    "db_path": Path(db_path),
                }
            )
            return _available_dynamic_exam_report()

        def fake_generate_pdf_func(
            request: Any,
            *,
            db_path: str | Path,
            output_dir: str | Path,
        ) -> dict[str, Any]:
            generator_calls.append(
                {
                    "request": _to_json_ready(request),
                    "db_path": Path(db_path),
                    "output_dir": Path(output_dir),
                }
            )
            return {
                "ok": True,
                "status": "success",
                "generation_id": "dyn-test-001",
                "output_pdf_path": str(Path(output_dir) / "dyn-test-001.pdf"),
            }

        report = _to_json_ready(
            actions.generate_dynamic_exam_from_workbench(
                _wizard_state(
                    selected_questions=["internal-q001"],
                    bank_question_ids=["internal-q001"],
                    topic_selections={
                        "aritmetica": {"mode": "all_topics"},
                        "algebra": {
                            "mode": "topic_range",
                            "from_topic": "factorizacion",
                            "to_topic": "ecuaciones",
                            "selected_questions": ["nested-internal-q001"],
                        },
                        "geometria": {"mode": "all_topics"},
                        "trigonometria": {"mode": "all_topics"},
                    },
                ),
                settings,
                _minimal_uni_profiles(),
                _minimal_uni_taxonomy(),
                availability_func=fake_availability_func,
                generate_pdf_func=fake_generate_pdf_func,
            )
        )

        self.assertEqual(
            {
                "ok": True,
                "status": "success",
                "generation_id": "dyn-test-001",
                "output_pdf_path": str(self.data_dir / "generated" / "dyn-test-001.pdf"),
            },
            report,
        )
        self.assertEqual(1, len(availability_calls))
        self.assertEqual(1, len(generator_calls))
        self.assertEqual(self.db_path, availability_calls[0]["db_path"])
        self.assertEqual(self.db_path, generator_calls[0]["db_path"])
        self.assertEqual(self.data_dir / "generated", generator_calls[0]["output_dir"])
        self.assertEqual("matematica", generator_calls[0]["request"]["exam_type"])
        self.assertEqual(UNI_MATEMATICA_QUOTAS, _course_quota_map(generator_calls[0]["request"]))

        serialized_request = _json_text(generator_calls[0]["request"])
        for field_name in FORBIDDEN_EXACT_SELECTOR_FIELDS:
            self.assertNotIn(field_name, serialized_request)
        self.assertNotIn("internal-q001", serialized_request)
        self.assertNotIn("nested-internal-q001", serialized_request)

    def test_generate_dynamic_exam_from_workbench_stops_when_unavailable(
        self,
    ) -> None:
        actions = _load_actions(
            self,
            required="generate_dynamic_exam_from_workbench",
        )
        settings = actions.WorkbenchSettings(
            data_dir=self.data_dir,
            taxonomy_path=self.taxonomy_path,
            db_path=self.db_path,
            reviewed_by="mary",
        )
        generator_calls: list[dict[str, Any]] = []

        def fake_availability_func(
            request: Any,
            *,
            db_path: str | Path,
        ) -> dict[str, Any]:
            return {
                "can_generate": False,
                "total_required": 40,
                "total_available": 35,
                "courses": [
                    {
                        "course": "algebra",
                        "quota": 10,
                        "available": 5,
                        "can_fill_quota": False,
                        "topics": [],
                    },
                ],
                "errors": [
                    {
                        "severity": "error",
                        "code": "course_quota_insufficient",
                        "field": "course_quotas.algebra",
                        "message": "course algebra is below the required quota",
                    }
                ],
                "warnings": [],
            }

        def fake_generate_pdf_func(
            request: Any,
            *,
            db_path: str | Path,
            output_dir: str | Path,
        ) -> dict[str, Any]:
            generator_calls.append(
                {
                    "request": _to_json_ready(request),
                    "db_path": Path(db_path),
                    "output_dir": Path(output_dir),
                }
            )
            return {"ok": True, "status": "success"}

        report = _to_json_ready(
            actions.generate_dynamic_exam_from_workbench(
                _wizard_state(),
                settings,
                _minimal_uni_profiles(),
                _minimal_uni_taxonomy(),
                availability_func=fake_availability_func,
                generate_pdf_func=fake_generate_pdf_func,
            )
        )

        self.assertEqual([], generator_calls)
        self.assertIsInstance(report, dict)
        self.assertFalse(report["ok"], report)
        self.assertFalse(report["can_generate"], report)
        self.assertTrue(report["generation_disabled"], report)
        self.assertEqual("matematica", report["request"]["exam_type"])
        self.assertFalse(report["availability"]["can_generate"])
        self.assertEqual(
            "course_quota_insufficient",
            report["errors"][0]["code"],
        )


def _normalize_wizard_state(
    test_case: unittest.TestCase,
    state: dict[str, Any],
) -> dict[str, Any]:
    actions = _load_actions(
        test_case,
        required="normalize_dynamic_exam_wizard_state",
    )
    normalized = _to_json_ready(
        actions.normalize_dynamic_exam_wizard_state(
            state,
            _minimal_uni_profiles(),
        )
    )
    if not isinstance(normalized, dict):
        test_case.fail(f"Expected normalized wizard state mapping, got: {normalized!r}")
    return normalized


def _build_request_from_wizard(
    test_case: unittest.TestCase,
    state: dict[str, Any],
) -> dict[str, Any]:
    actions = _load_actions(
        test_case,
        required="build_dynamic_exam_request_from_wizard",
    )
    result = _to_json_ready(
        actions.build_dynamic_exam_request_from_wizard(
            state,
            _minimal_uni_profiles(),
            _minimal_uni_taxonomy(),
        )
    )
    _assert_request_result_contract(test_case, result)
    return result


def _build_generation_preview(
    test_case: unittest.TestCase,
    state: dict[str, Any],
    *,
    settings: Any,
    availability_func: Any,
) -> dict[str, Any]:
    actions = _load_actions(
        test_case,
        required="build_dynamic_exam_generation_preview",
    )
    preview = _to_json_ready(
        actions.build_dynamic_exam_generation_preview(
            state,
            settings,
            _minimal_uni_profiles(),
            _minimal_uni_taxonomy(),
            availability_func=availability_func,
        )
    )
    if not isinstance(preview, dict):
        test_case.fail(f"Expected generation preview mapping, got: {preview!r}")
    for key in [
        "request",
        "availability",
        "can_generate",
        "generation_disabled",
        "errors",
        "warnings",
    ]:
        test_case.assertIn(key, preview)
    test_case.assertIsInstance(preview["can_generate"], bool)
    test_case.assertIsInstance(preview["generation_disabled"], bool)
    return preview


def _available_dynamic_exam_report() -> dict[str, Any]:
    return {
        "can_generate": True,
        "total_required": 40,
        "total_available": 80,
        "courses": [
            {
                "course": course,
                "quota": quota,
                "available": quota * 2,
                "can_fill_quota": True,
                "topics": [],
            }
            for course, quota in UNI_MATEMATICA_QUOTAS.items()
        ],
        "errors": [],
        "warnings": [],
    }


def _load_actions(test_case: unittest.TestCase, *, required: str) -> Any:
    try:
        from admilab.workbench import actions
    except ModuleNotFoundError as exc:
        test_case.fail("Expected admilab.workbench.actions for 004d T012")
        raise exc

    if getattr(actions, required, None) is None:
        test_case.fail(f"Expected admilab.workbench.actions.{required}")
    return actions


def _assert_request_result_contract(
    test_case: unittest.TestCase,
    result: Any,
) -> None:
    if not isinstance(result, dict):
        test_case.fail(f"Expected JSON-ready request result, got: {result!r}")
    for key in ["ok", "request", "errors", "warnings"]:
        test_case.assertIn(key, result)
    test_case.assertIsInstance(result["ok"], bool)
    test_case.assertIsInstance(result["errors"], list)
    test_case.assertIsInstance(result["warnings"], list)


def _request_payload(result: dict[str, Any]) -> dict[str, Any]:
    request = _to_json_ready(result.get("request"))
    if not isinstance(request, dict):
        raise AssertionError(f"Expected request mapping in result: {result}")
    return request


def _topic_selection(request: dict[str, Any], course: str) -> dict[str, Any]:
    selection = _selection_map(request.get("topic_selections")).get(course)
    if not isinstance(selection, dict):
        raise AssertionError(f"Expected topic selection for {course}: {request}")
    return selection


def _selection_map(value: Any) -> dict[str, dict[str, Any]]:
    payload = _to_json_ready(value)
    if payload in (None, ""):
        return {}
    if isinstance(payload, dict):
        return {
            str(course): selection
            for course, selection in payload.items()
            if isinstance(selection, dict)
        }
    if isinstance(payload, list):
        selections: dict[str, dict[str, Any]] = {}
        for selection in payload:
            if not isinstance(selection, dict):
                continue
            course = selection.get("course")
            if isinstance(course, str) and course:
                selections[course] = selection
        return selections
    raise AssertionError(f"Expected topic selections mapping or list, got: {payload!r}")


def _selected_topic_ids(selection: dict[str, Any]) -> list[str]:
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
    raise AssertionError(f"Expected quota payload, got: {payload!r}")


def _total_questions(request: dict[str, Any]) -> int:
    for key in ["total_quota", "total_questions"]:
        value = request.get(key)
        if isinstance(value, int) and not isinstance(value, bool):
            return value
    raise AssertionError(f"Expected total_quota or total_questions: {request}")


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


def _json_text(value: Any) -> str:
    return json.dumps(_to_json_ready(value), ensure_ascii=True, sort_keys=True).lower()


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


def _wizard_state(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "university": "uni",
        "exam_type": "matematica",
        "topic_selections": {
            course: {"mode": "all_topics"} for course in UNI_MATEMATICA_QUOTAS
        },
        "include_answer_key": True,
        "alias": None,
        "watermark_text": None,
        "random_seed": None,
    }
    payload.update(overrides)
    return payload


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
                        _quota_entries(UNI_CIENCIAS_QUOTAS),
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
            "razonamiento_matematico": _course(
                "Razonamiento Matematico",
                "sucesiones_y_series",
            ),
            "razonamiento_verbal": _course(
                "Razonamiento Verbal",
                "comprension_lectora",
            ),
            "humanidades": _course(
                "Humanidades",
                "comunicacion_y_lengua",
                "literatura",
            ),
            "aritmetica": _course(
                "Aritmetica",
                "numeros_reales",
                "fracciones",
            ),
            "algebra": _course(
                "Algebra",
                "factorizacion",
                "ecuaciones",
                "inecuaciones",
            ),
            "geometria": _course(
                "Geometria",
                "triangulos",
                "cuadrilateros",
            ),
            "trigonometria": _course(
                "Trigonometria",
                "identidades",
                "ecuaciones_trigonometricas",
            ),
            "fisica": _course(
                "Fisica",
                "cinematica",
                "dinamica",
            ),
            "quimica": _course(
                "Quimica",
                "estequiometria",
                "enlaces_quimicos",
            ),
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
            topic: {"name": topic.replace("_", " "), "order": order * 10}
            for order, topic in enumerate(topics, start=1)
        },
    }


if __name__ == "__main__":
    unittest.main()
