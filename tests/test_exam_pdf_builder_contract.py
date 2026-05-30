from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import all_bank_text, object_to_dict


class ExamPdfBuilderContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.output_dir = self.tmp_path / "generated"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_exams_exports_base_pdf_builder_api(self) -> None:
        import admilab.exams as exams

        self.assertTrue(hasattr(exams, "build_base_exam_pdf"))

    def test_base_pdf_is_created_and_openable_with_minimum_cover_content(self) -> None:
        output = _prepare_output(self, output_dir=self.output_dir)
        request = _request()

        result = _build_base_pdf(
            self,
            generation_id=output["generation_id"],
            request=request,
            output_pdf_path=Path(str(output["output_pdf_path"])),
        )

        self.assertTrue(result["ok"], result)
        pdf_path = Path(str(result["output_pdf_path"]))
        self.assertEqual(Path(str(output["output_pdf_path"])), pdf_path)
        self.assertTrue(pdf_path.is_file())

        pdf_text = _pdf_text(pdf_path)
        self.assertGreaterEqual(_pdf_page_count(pdf_path), 1)
        self.assertIn(str(output["generation_id"]), pdf_text)
        self.assertIn("UNI", pdf_text)
        self.assertIn("matematica", pdf_text)

    def test_base_pdf_supports_alias_and_watermark_without_internal_leaks(self) -> None:
        output = _prepare_output(self, output_dir=self.output_dir)
        request = _request(
            alias="Grupo A",
            watermark_text="AdmiLab demo",
        )

        result = _build_base_pdf(
            self,
            generation_id=output["generation_id"],
            request=request,
            output_pdf_path=Path(str(output["output_pdf_path"])),
        )

        self.assertTrue(result["ok"], result)
        pdf_text = _pdf_text(Path(str(result["output_pdf_path"])))
        self.assertIn("Grupo A", pdf_text)
        self.assertIn("AdmiLab demo", pdf_text)
        self.assertNotIn("data/generated", pdf_text)
        self.assertNotIn("exam.pdf", pdf_text)
        self.assertNotIn("test-import:candidate-q001", pdf_text)
        self.assertNotIn("bank_question_id", pdf_text)


def _prepare_output(
    test_case: unittest.TestCase,
    *,
    output_dir: Path,
) -> dict[str, Any]:
    from admilab.exams import prepare_exam_output

    result = object_to_dict(prepare_exam_output(output_dir=output_dir))
    test_case.assertTrue(result["ok"], result)
    return result


def _build_base_pdf(
    test_case: unittest.TestCase,
    *,
    generation_id: str,
    request: Any,
    output_pdf_path: Path,
) -> dict[str, Any]:
    import admilab.exams as exams

    build_base_pdf = getattr(exams, "build_base_exam_pdf", None)
    if build_base_pdf is None:
        test_case.skipTest("Expected admilab.exams.build_base_exam_pdf")
    return object_to_dict(
        build_base_pdf(
            generation_id=generation_id,
            request=request,
            output_pdf_path=output_pdf_path,
        )
    )


def _request(**overrides: Any) -> Any:
    from admilab.exams import ExamGenerationRequest

    data: dict[str, Any] = {
        "university": "UNI",
        "question_count": 3,
        "course": "matematica",
        "topic": "algebra",
        "subtopic": "ecuaciones",
        "difficulty": "intermedio",
        "source_name": "UNI 2024-I",
        "question_year": 2024,
        "exam_period": "2024-I",
        "has_correct_answer": True,
        "include_answer_key": False,
        "alias": None,
        "watermark_text": None,
        "random_seed": 123,
        "output_dir": "data/generated",
    }
    data.update(overrides)
    return ExamGenerationRequest(**data)


def _pdf_page_count(pdf_path: Path) -> int:
    try:
        import fitz
    except ModuleNotFoundError as exc:
        raise AssertionError("PyMuPDF must be importable as fitz") from exc

    with fitz.open(pdf_path) as document:
        return int(document.page_count)


def _pdf_text(pdf_path: Path) -> str:
    try:
        import fitz
    except ModuleNotFoundError as exc:
        raise AssertionError("PyMuPDF must be importable as fitz") from exc

    with fitz.open(pdf_path) as document:
        return "\n".join(page.get_text() for page in document)


if __name__ == "__main__":
    unittest.main()
