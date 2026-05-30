from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import all_bank_text, object_to_dict


class ExamManifestContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_exams_exports_manifest_writer_api(self) -> None:
        import admilab.exams as exams

        self.assertTrue(hasattr(exams, "write_exam_manifest"))

    def test_write_manifest_creates_stable_json_with_internal_traceability(self) -> None:
        generation_id = "exam_20260530T120000Z_manifest"
        generation_dir = self.tmp_path / "data" / "generated" / generation_id
        manifest_path = generation_dir / "manifest.json"
        output_pdf_path = generation_dir / "exam.pdf"
        manifest = _manifest(
            generation_id=generation_id,
            manifest_path=manifest_path,
            output_pdf_path=output_pdf_path,
        )

        result = _write_manifest(
            self,
            manifest=manifest,
            manifest_path=manifest_path,
        )

        self.assertTrue(result["ok"], result)
        self.assertEqual(str(manifest_path), result["manifest_path"])
        self.assertTrue(manifest_path.is_file())
        self.assertFalse(output_pdf_path.exists())

        manifest_text = manifest_path.read_text(encoding="utf-8")
        self.assertTrue(manifest_text.endswith("\n"))
        payload = json.loads(manifest_text)
        expected_payload = object_to_dict(manifest)
        expected_text = (
            json.dumps(expected_payload, ensure_ascii=True, indent=2, sort_keys=True)
            + "\n"
        )
        self.assertEqual(expected_text, manifest_text)

        for key in [
            "generation_id",
            "request",
            "filters",
            "random_seed",
            "question_count_requested",
            "question_count_available",
            "question_count_selected",
            "output_pdf_path",
            "selected_questions",
            "warnings",
            "errors",
            "status",
        ]:
            self.assertIn(key, payload)

        self.assertEqual(generation_id, payload["generation_id"])
        self.assertEqual("success", payload["status"])
        self.assertEqual(987, payload["random_seed"])
        self.assertEqual(2, payload["question_count_requested"])
        self.assertEqual(5, payload["question_count_available"])
        self.assertEqual(2, payload["question_count_selected"])
        self.assertEqual(str(output_pdf_path), payload["output_pdf_path"])
        self.assertEqual("UNI", payload["request"]["university"])
        self.assertEqual("algebra", payload["filters"]["topic"])
        self.assertEqual(2, len(payload["selected_questions"]))
        self.assertEqual(
            "test-import:candidate-q001",
            payload["selected_questions"][0]["bank_question_id"],
        )
        self.assertEqual(
            "test-import:candidate-q002",
            payload["selected_questions"][1]["bank_question_id"],
        )
        self.assertEqual("demo_warning", payload["warnings"][0]["code"])
        self.assertEqual("demo_error", payload["errors"][0]["code"])

    def test_write_manifest_without_manifest_path_returns_clear_error(self) -> None:
        result = _write_manifest(
            self,
            manifest=_manifest(
                generation_id="exam_20260530T120000Z_missing_path",
                manifest_path=None,
                output_pdf_path=self.tmp_path / "exam.pdf",
            ),
            manifest_path=None,
        )

        self.assertFalse(result["ok"], result)
        self.assertIn("manifest_path", all_bank_text(result["errors"]))
        self.assertEqual([], list(self.tmp_path.rglob("manifest.json")))
        self.assertEqual([], list(self.tmp_path.rglob("exam.pdf")))


def _write_manifest(
    test_case: unittest.TestCase,
    *,
    manifest: Any,
    manifest_path: Path | None,
) -> dict[str, Any]:
    import admilab.exams as exams

    writer = getattr(exams, "write_exam_manifest", None)
    if writer is None:
        test_case.skipTest("Expected admilab.exams.write_exam_manifest")
    return object_to_dict(writer(manifest=manifest, manifest_path=manifest_path))


def _manifest(
    *,
    generation_id: str,
    manifest_path: Path | None,
    output_pdf_path: Path,
) -> Any:
    from admilab.exams import (
        ExamFilters,
        ExamGenerationRequest,
        ExamManifest,
        ExamMessage,
        SelectedQuestion,
    )

    request = ExamGenerationRequest(
        university="UNI",
        question_count=2,
        course="matematica",
        topic="algebra",
        include_answer_key=True,
        alias="Grupo A",
        watermark_text="AdmiLab demo",
        random_seed=987,
        output_dir=str(output_pdf_path.parent),
    )
    filters = ExamFilters(
        university="UNI",
        course="matematica",
        topic="algebra",
        subtopic="ecuaciones",
        difficulty="intermedio",
        has_correct_answer=None,
    )
    return ExamManifest(
        generation_id=generation_id,
        created_at="2026-05-30T12:00:00+00:00",
        started_at="2026-05-30T12:00:00+00:00",
        finished_at="2026-05-30T12:00:01+00:00",
        status="success",
        request=request,
        filters=filters,
        random_seed=987,
        question_count_requested=2,
        question_count_available=5,
        question_count_selected=2,
        include_answer_key=True,
        watermark_text="AdmiLab demo",
        alias="Grupo A",
        output_pdf_path=str(output_pdf_path),
        manifest_path=str(manifest_path) if manifest_path is not None else None,
        selected_questions=[
            SelectedQuestion(
                position=1,
                bank_question_id="test-import:candidate-q001",
                source_name="UNI 2024-I",
                university="UNI",
                course="matematica",
                topic="algebra",
                subtopic="ecuaciones",
                difficulty="intermedio",
                question_year=2024,
                exam_period="2024-I",
                has_correct_answer=True,
                correct_answer="A",
                bank_image_path="data/approved/images/sha_q001.png",
                image_sha256="sha-q001",
            ),
            SelectedQuestion(
                position=2,
                bank_question_id="test-import:candidate-q002",
                source_name="UNI 2024-I",
                university="UNI",
                course="matematica",
                topic="algebra",
                subtopic="inecuaciones",
                difficulty="basico",
                question_year=2024,
                exam_period="2024-I",
                has_correct_answer=False,
                correct_answer=None,
                bank_image_path="data/approved/images/sha_q002.png",
                image_sha256="sha-q002",
            ),
        ],
        warnings=[
            ExamMessage(
                severity="warning",
                code="demo_warning",
                message="example warning serialized in manifest",
            )
        ],
        errors=[
            ExamMessage(
                severity="error",
                code="demo_error",
                message="example error serialized in manifest",
            )
        ],
    )


if __name__ == "__main__":
    unittest.main()
