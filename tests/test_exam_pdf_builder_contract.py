from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import all_bank_text, object_to_dict
from tests.fixtures.package_factory import CORRUPT_IMAGE_BYTES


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

    def test_exams_exports_full_pdf_builder_api(self) -> None:
        import admilab.exams as exams

        self.assertTrue(hasattr(exams, "build_exam_pdf"))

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

    def test_full_pdf_renders_two_selected_questions_with_local_numbering(self) -> None:
        first_image = _write_png(
            self.tmp_path / "approved" / "images" / "q001-wide.png",
            size=(360, 140),
            color=(248, 252, 255),
        )
        second_image = _write_png(
            self.tmp_path / "approved" / "images" / "q002-tall.png",
            size=(180, 320),
            color=(255, 250, 240),
        )
        output = _prepare_output(self, output_dir=self.output_dir)
        request = _request(question_count=2)
        selected_questions = [
            _selected_question(
                position=1,
                bank_question_id="test-import:candidate-q001",
                bank_image_path=first_image,
                image_sha256="sha-q001",
            ),
            _selected_question(
                position=2,
                bank_question_id="test-import:candidate-q002",
                bank_image_path=second_image,
                image_sha256="sha-q002",
                correct_answer=None,
                has_correct_answer=False,
            ),
        ]

        result = _build_exam_pdf(
            self,
            generation_id=output["generation_id"],
            request=request,
            selected_questions=selected_questions,
            output_pdf_path=Path(str(output["output_pdf_path"])),
        )

        self.assertTrue(result["ok"], result)
        pdf_path = Path(str(result["output_pdf_path"]))
        self.assertTrue(pdf_path.is_file())
        self.assertGreaterEqual(_pdf_page_count(pdf_path), 2)
        pdf_text = _pdf_text(pdf_path)
        self.assertIn(str(output["generation_id"]), pdf_text)
        self.assertRegex(pdf_text, r"(Pregunta|Question)\s+1")
        self.assertRegex(pdf_text, r"(Pregunta|Question)\s+2")
        self.assertNotIn("test-import:candidate-q001", pdf_text)
        self.assertNotIn("test-import:candidate-q002", pdf_text)
        self.assertNotIn("bank_question_id", pdf_text)
        self.assertNotIn(str(first_image), pdf_text)
        self.assertNotIn(str(second_image), pdf_text)

    def test_full_pdf_rejects_missing_or_corrupt_images_without_partial_pdf(self) -> None:
        corrupt_image = self.tmp_path / "approved" / "images" / "corrupt.png"
        corrupt_image.parent.mkdir(parents=True, exist_ok=True)
        corrupt_image.write_bytes(CORRUPT_IMAGE_BYTES)
        cases = [
            (
                "missing",
                self.tmp_path / "approved" / "images" / "missing.png",
                "not",
            ),
            ("corrupt", corrupt_image, "invalid"),
        ]

        for label, image_path, expected_error_hint in cases:
            with self.subTest(label=label):
                output = _prepare_output(
                    self,
                    output_dir=self.output_dir / label,
                )

                result = _build_exam_pdf(
                    self,
                    generation_id=output["generation_id"],
                    request=_request(question_count=1),
                    selected_questions=[
                        _selected_question(
                            position=1,
                            bank_question_id=f"test-import:candidate-{label}",
                            bank_image_path=image_path,
                        )
                    ],
                    output_pdf_path=Path(str(output["output_pdf_path"])),
                )

                self.assertFalse(result["ok"], result)
                error_text = all_bank_text(result["errors"])
                self.assertIn("image", error_text)
                self.assertIn(expected_error_hint, error_text)
                self.assertFalse(Path(str(output["output_pdf_path"])).exists())

    def test_full_pdf_includes_answer_key_when_requested(self) -> None:
        first_image = _write_png(
            self.tmp_path / "approved" / "images" / "key-q001.png",
            size=(320, 180),
            color=(245, 250, 255),
        )
        second_image = _write_png(
            self.tmp_path / "approved" / "images" / "key-q002.png",
            size=(260, 220),
            color=(255, 248, 242),
        )
        output = _prepare_output(self, output_dir=self.output_dir)
        selected_questions = [
            _selected_question(
                position=1,
                bank_question_id="test-import:candidate-q001",
                bank_image_path=first_image,
                correct_answer="A",
            ),
            _selected_question(
                position=2,
                bank_question_id="test-import:candidate-q002",
                bank_image_path=second_image,
                correct_answer=None,
                has_correct_answer=False,
            ),
        ]

        result = _build_exam_pdf(
            self,
            generation_id=output["generation_id"],
            request=_request(question_count=2, include_answer_key=True),
            selected_questions=selected_questions,
            output_pdf_path=Path(str(output["output_pdf_path"])),
        )

        self.assertTrue(result["ok"], result)
        pdf_text = _pdf_text(Path(str(result["output_pdf_path"])))
        normalized_text = pdf_text.lower()
        normalized_with_edges = f"\n{normalized_text}\n"
        self.assertTrue(
            "clave de respuestas" in normalized_text
            or "\nanswer key\n" in normalized_with_edges,
            pdf_text,
        )
        self.assertRegex(pdf_text, r"(?s)\b1\b.*A")
        self.assertRegex(normalized_text, r"(?s)\b2\b.*sin clave")
        self.assertNotIn("test-import:candidate-q001", pdf_text)
        self.assertNotIn("test-import:candidate-q002", pdf_text)
        self.assertNotIn("bank_question_id", normalized_text)
        self.assertNotIn(str(first_image), pdf_text)
        self.assertNotIn(str(second_image), pdf_text)

    def test_full_pdf_answer_key_renders_forty_questions(self) -> None:
        image_path = _write_png(
            self.tmp_path / "approved" / "images" / "key-forty.png",
            size=(120, 80),
            color=(245, 250, 255),
        )
        output = _prepare_output(self, output_dir=self.output_dir)
        answer_cycle = ["A", "B", "C", "D", "E"]
        selected_questions = [
            _selected_question(
                position=position,
                bank_question_id=f"test-import:candidate-q{position:03d}",
                bank_image_path=image_path,
                correct_answer=answer_cycle[(position - 1) % len(answer_cycle)],
            )
            for position in range(1, 41)
        ]

        result = _build_exam_pdf(
            self,
            generation_id=output["generation_id"],
            request=_request(question_count=40, include_answer_key=True),
            selected_questions=selected_questions,
            output_pdf_path=Path(str(output["output_pdf_path"])),
        )

        self.assertTrue(result["ok"], result)
        pdf_text = _pdf_text(Path(str(result["output_pdf_path"])))

        self.assertIn("Clave de respuestas", pdf_text)
        self.assertRegex(pdf_text, r"(?s)\b1\.\s*A")
        self.assertRegex(pdf_text, r"(?s)\b40\.\s*E")
        self.assertNotIn("test-import:candidate-q001", pdf_text)

    def test_full_pdf_omits_answer_key_when_not_requested(self) -> None:
        image_path = _write_png(
            self.tmp_path / "approved" / "images" / "no-key-q001.png",
            size=(320, 180),
            color=(250, 252, 245),
        )
        output = _prepare_output(self, output_dir=self.output_dir)

        result = _build_exam_pdf(
            self,
            generation_id=output["generation_id"],
            request=_request(question_count=1, include_answer_key=False),
            selected_questions=[
                _selected_question(
                    position=1,
                    bank_question_id="test-import:candidate-q001",
                    bank_image_path=image_path,
                    correct_answer="B",
                )
            ],
            output_pdf_path=Path(str(output["output_pdf_path"])),
        )

        self.assertTrue(result["ok"], result)
        normalized_text = _pdf_text(Path(str(result["output_pdf_path"]))).lower()
        self.assertNotIn("clave de respuestas", normalized_text)
        self.assertNotRegex(normalized_text, r"(?m)^answer key\s*$")
        self.assertNotIn("sin clave", normalized_text)
        self.assertNotIn("bank_question_id", normalized_text)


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


def _build_exam_pdf(
    test_case: unittest.TestCase,
    *,
    generation_id: str,
    request: Any,
    selected_questions: list[Any],
    output_pdf_path: Path,
) -> dict[str, Any]:
    import admilab.exams as exams

    build_pdf = getattr(exams, "build_exam_pdf", None)
    if build_pdf is None:
        test_case.skipTest("Expected admilab.exams.build_exam_pdf")
    return object_to_dict(
        build_pdf(
            generation_id=generation_id,
            request=request,
            selected_questions=selected_questions,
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


def _selected_question(
    *,
    position: int,
    bank_question_id: str,
    bank_image_path: Path,
    image_sha256: str = "sha",
    correct_answer: str | None = "A",
    has_correct_answer: bool = True,
) -> Any:
    from admilab.exams import SelectedQuestion

    return SelectedQuestion(
        position=position,
        bank_question_id=bank_question_id,
        source_name="UNI 2024-I",
        university="UNI",
        course="matematica",
        topic="algebra",
        subtopic="ecuaciones",
        difficulty="intermedio",
        question_year=2024,
        exam_period="2024-I",
        has_correct_answer=has_correct_answer,
        correct_answer=correct_answer,
        bank_image_path=str(bank_image_path),
        image_sha256=image_sha256,
    )


def _write_png(
    path: Path,
    *,
    size: tuple[int, int],
    color: tuple[int, int, int],
) -> Path:
    try:
        from PIL import Image, ImageDraw
    except ModuleNotFoundError as exc:
        raise AssertionError("Pillow must be importable for image fixtures") from exc

    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", size, color)
    draw = ImageDraw.Draw(image)
    draw.rectangle((8, 8, size[0] - 8, size[1] - 8), outline=(30, 30, 30), width=3)
    draw.line((16, size[1] // 2, size[0] - 16, size[1] // 2), fill=(80, 80, 80), width=2)
    image.save(path, format="PNG")
    return path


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
