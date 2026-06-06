from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import object_to_dict


FORBIDDEN_EXACT_SELECTOR_FIELDS = {
    "bank_question_id",
    "bank_question_ids",
    "question_ids",
    "selected_questions",
}


class WorkbenchExamActionsContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.data_dir = self.tmp_path / "data"
        self.taxonomy_path = self.tmp_path / "taxonomy" / "uni.yaml"
        self.db_path = self.data_dir / "approved" / "question_bank.sqlite"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_build_exam_request_from_form_uses_safe_whitelist(self) -> None:
        actions = _load_actions(self, required="build_exam_request_from_form")

        request = object_to_dict(
            actions.build_exam_request_from_form(
                {
                    "university": " UNI ",
                    "question_count": 12,
                    "course": " matematica ",
                    "topic": " algebra ",
                    "subtopic": " ecuaciones ",
                    "difficulty": " intermedio ",
                    "source_name": " UNI 2024-I ",
                    "question_year": 2024,
                    "exam_period": " 2024-I ",
                    "has_correct_answer": True,
                    "include_answer_key": False,
                    "alias": " Grupo A ",
                    "watermark_text": " AdmiLab ",
                    "random_seed": 42,
                    "bank_question_id": "test-import:candidate-q001",
                    "bank_question_ids": ["test-import:candidate-q001"],
                    "question_ids": ["q001"],
                    "selected_questions": ["test-import:candidate-q001"],
                    "course_label": "Matematica",
                    "show_bank_table": True,
                    "output_dir": "/tmp/should-not-come-from-ui",
                }
            )
        )

        self.assertEqual("UNI", request["university"])
        self.assertEqual(12, request["question_count"])
        self.assertEqual("matematica", request["course"])
        self.assertEqual("algebra", request["topic"])
        self.assertEqual("ecuaciones", request["subtopic"])
        self.assertEqual("intermedio", request["difficulty"])
        self.assertEqual("UNI 2024-I", request["source_name"])
        self.assertEqual(2024, request["question_year"])
        self.assertEqual("2024-I", request["exam_period"])
        self.assertTrue(request["has_correct_answer"])
        self.assertFalse(request["include_answer_key"])
        self.assertEqual("Grupo A", request["alias"])
        self.assertEqual("AdmiLab", request["watermark_text"])
        self.assertEqual(42, request["random_seed"])

        for field_name in FORBIDDEN_EXACT_SELECTOR_FIELDS:
            self.assertNotIn(field_name, request)
        self.assertNotIn("course_label", request)
        self.assertNotIn("show_bank_table", request)
        self.assertNotIn("output_dir", request)

    def test_build_exam_request_from_form_accepts_selected_filter_lists(self) -> None:
        actions = _load_actions(self, required="build_exam_request_from_form")

        request = object_to_dict(
            actions.build_exam_request_from_form(
                {
                    "university": ["UNI", "UNMSM"],
                    "question_count": 8,
                    "course": ["matematica", "fisica"],
                    "topic": ["algebra", "cinematica"],
                    "include_answer_key": True,
                }
            )
        )

        self.assertEqual(["UNI", "UNMSM"], request["university"])
        self.assertEqual(["matematica", "fisica"], request["course"])
        self.assertEqual(["algebra", "cinematica"], request["topic"])
        self.assertEqual(8, request["question_count"])
        self.assertTrue(request["include_answer_key"])

    def test_build_exam_request_from_form_treats_empty_lists_as_unrestricted(self) -> None:
        actions = _load_actions(self, required="build_exam_request_from_form")

        request = object_to_dict(
            actions.build_exam_request_from_form(
                {
                    "university": [],
                    "question_count": 5,
                    "course": [],
                    "topic": [],
                }
            )
        )

        self.assertIsNone(request["university"])
        self.assertIsNone(request["course"])
        self.assertIsNone(request["topic"])

    def test_build_exam_request_from_form_cleans_blank_and_duplicate_list_values(
        self,
    ) -> None:
        actions = _load_actions(self, required="build_exam_request_from_form")

        request = object_to_dict(
            actions.build_exam_request_from_form(
                {
                    "university": [" UNI ", "", "UNI", "UNMSM", "   ", "UNMSM"],
                    "question_count": 5,
                    "course": [" matematica ", "matematica", "", "fisica"],
                    "topic": [" algebra ", "cinematica", "algebra"],
                }
            )
        )

        self.assertEqual(["UNI", "UNMSM"], request["university"])
        self.assertEqual(["matematica", "fisica"], request["course"])
        self.assertEqual(["algebra", "cinematica"], request["topic"])

    def test_build_exam_request_from_form_never_includes_exact_ids(self) -> None:
        actions = _load_actions(self, required="build_exam_request_from_form")

        request = object_to_dict(
            actions.build_exam_request_from_form(
                {
                    "university": ["UNI"],
                    "question_count": 5,
                    "bank_question_id": "test-import:candidate-q001",
                    "bank_question_ids": ["test-import:candidate-q001"],
                    "question_ids": ["q001"],
                    "selected_questions": ["test-import:candidate-q001"],
                }
            )
        )

        for field_name in FORBIDDEN_EXACT_SELECTOR_FIELDS:
            self.assertNotIn(field_name, request)

    def test_build_exam_request_from_form_normalizes_blank_filters_to_none(self) -> None:
        actions = _load_actions(self, required="build_exam_request_from_form")

        request = object_to_dict(
            actions.build_exam_request_from_form(
                {
                    "university": "UNI",
                    "question_count": 5,
                    "course": "",
                    "topic": "   ",
                    "subtopic": "",
                    "difficulty": "   ",
                    "source_name": "",
                    "exam_period": "   ",
                    "alias": "",
                    "watermark_text": "   ",
                }
            )
        )

        for field_name in [
            "course",
            "topic",
            "subtopic",
            "difficulty",
            "source_name",
            "exam_period",
            "alias",
            "watermark_text",
        ]:
            self.assertIsNone(request[field_name], field_name)

    def test_generate_exam_from_workbench_delegates_with_settings_paths(self) -> None:
        actions = _load_actions(self, required="generate_exam_from_workbench")
        calls: dict[str, Any] = {}

        def fake_generate_exam_pdf(
            request: Any,
            *,
            db_path: str | Path,
            output_dir: str | Path,
            **_: Any,
        ) -> dict[str, Any]:
            calls["request"] = object_to_dict(request)
            calls["db_path"] = Path(db_path)
            calls["output_dir"] = Path(output_dir)
            return {
                "status": "success",
                "generation_id": "exam_20260530T120000Z",
                "output_pdf_path": str(Path(output_dir) / "exam.pdf"),
                "request": calls["request"],
            }

        report = object_to_dict(
            actions.generate_exam_from_workbench(
                {
                    "university": "UNI",
                    "question_count": 5,
                    "course": "matematica",
                    "topic": "algebra",
                    "include_answer_key": True,
                    "output_dir": "/tmp/ignored",
                },
                settings=_settings(
                    actions,
                    data_dir=self.data_dir,
                    taxonomy_path=self.taxonomy_path,
                    db_path=self.db_path,
                ),
                generate_pdf_func=fake_generate_exam_pdf,
            )
        )

        self.assertEqual(self.db_path, calls["db_path"])
        self.assertEqual(self.data_dir / "generated", calls["output_dir"])
        self.assertEqual("UNI", calls["request"]["university"])
        self.assertEqual(5, calls["request"]["question_count"])
        self.assertTrue(calls["request"]["include_answer_key"])
        self.assertNotIn("output_dir", calls["request"])
        self.assertEqual("success", report["status"])
        self.assertEqual("exam_20260530T120000Z", report["generation_id"])

    def test_generate_exam_from_workbench_never_passes_exact_ids_to_generator(
        self,
    ) -> None:
        actions = _load_actions(self, required="generate_exam_from_workbench")

        def fake_generate_exam_pdf(
            request: Any,
            *,
            db_path: str | Path,
            output_dir: str | Path,
            **_: Any,
        ) -> dict[str, Any]:
            request_dict = object_to_dict(request)
            leaked_fields = FORBIDDEN_EXACT_SELECTOR_FIELDS.intersection(request_dict)
            if leaked_fields:
                raise AssertionError(
                    f"Exact question selectors reached generator: {leaked_fields}"
                )
            return {
                "status": "success",
                "request": request_dict,
                "db_path": str(db_path),
                "output_dir": str(output_dir),
            }

        report = object_to_dict(
            actions.generate_exam_from_workbench(
                {
                    "university": "UNI",
                    "question_count": 3,
                    "course": "matematica",
                    "bank_question_id": "test-import:candidate-q001",
                    "bank_question_ids": ["test-import:candidate-q001"],
                    "question_ids": ["q001"],
                    "selected_questions": ["test-import:candidate-q001"],
                },
                settings=_settings(
                    actions,
                    data_dir=self.data_dir,
                    taxonomy_path=self.taxonomy_path,
                    db_path=self.db_path,
                ),
                generate_pdf_func=fake_generate_exam_pdf,
            )
        )

        request = object_to_dict(report["request"])
        for field_name in FORBIDDEN_EXACT_SELECTOR_FIELDS:
            self.assertNotIn(field_name, request)


def _load_actions(test_case: unittest.TestCase, *, required: str) -> Any:
    try:
        from admilab.workbench import actions
    except ModuleNotFoundError as exc:
        test_case.fail("Expected admilab.workbench.actions for 004b T010-T012 helpers")
        raise exc

    if getattr(actions, required, None) is None:
        test_case.fail(f"Expected admilab.workbench.actions.{required}")
    return actions


def _settings(
    actions: Any,
    *,
    data_dir: Path,
    taxonomy_path: Path,
    db_path: Path,
) -> Any:
    return actions.WorkbenchSettings(
        data_dir=data_dir,
        taxonomy_path=taxonomy_path,
        db_path=db_path,
        reviewed_by="mary",
    )


if __name__ == "__main__":
    unittest.main()
