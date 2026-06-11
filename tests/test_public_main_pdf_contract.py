from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import object_to_dict


GENERATION_ID = "exam_20260606T074728Z_8836cd"


class PublicMainPdfContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.output_pdf_path = self.tmp_path / "generated" / "AdmiLab_UNI_main.pdf"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_generates_openable_public_main_pdf_with_cover_and_questions(self) -> None:
        result = self._build_public_main_pdf()

        self.assertTrue(result["ok"], result)
        pdf_path = Path(str(result["output_pdf_path"]))
        self.assertEqual(self.output_pdf_path, pdf_path)
        self.assertTrue(pdf_path.is_file())
        self.assertGreaterEqual(_pdf_page_count(pdf_path), 2)

        pdf_text = _pdf_text(pdf_path)
        self.assertIn("AdmiLab", pdf_text)
        self.assertIn("UNI", pdf_text)
        self.assertRegex(
            pdf_text,
            r"(?s)\b1\.\s*Aritmetica.*Expresiones algebraicas.*UNI 2024-I",
        )
        self.assertRegex(
            pdf_text,
            r"(?s)\b2\.\s*Algebra.*Funciones.*UNI 2023-II",
        )

    def test_public_main_pdf_never_includes_answer_key_or_solution_content(
        self,
    ) -> None:
        result = self._build_public_main_pdf(
            request=_request(include_answer_key=True),
        )

        self.assertTrue(result["ok"], result)
        pdf_text = _pdf_text(Path(str(result["output_pdf_path"])))
        normalized_text = pdf_text.lower()

        self.assertNotIn("clave de respuestas", normalized_text)
        self.assertNotRegex(normalized_text, r"(?m)^\s*answer key\s*$")
        self.assertNotIn("sin clave", normalized_text)
        self.assertNotRegex(pdf_text, r"(?m)^\s*1[.)]\s*A\s*$")
        self.assertNotRegex(pdf_text, r"(?m)^\s*2[.)]\s*D\s*$")
        self.assertNotIn("SOLUCION_PRIVADA_Q1", pdf_text)
        self.assertNotIn("SOLUCION_PRIVADA_Q2", pdf_text)
        self.assertNotIn("solution", normalized_text)

    def test_public_main_pdf_ignores_watermark_text_from_request(self) -> None:
        result = self._build_public_main_pdf(
            request=_request(watermark_text="MARCA_PRIVADA_NO_VISIBLE"),
        )

        self.assertTrue(result["ok"], result)
        pdf_text = _pdf_text(Path(str(result["output_pdf_path"])))

        self.assertNotIn("MARCA_PRIVADA_NO_VISIBLE", pdf_text)
        self.assertNotIn("watermark_text", pdf_text)

    def test_public_main_pdf_hides_original_question_numbers(self) -> None:
        result = self._build_public_main_pdf()

        self.assertTrue(result["ok"], result)
        pdf_text = _pdf_text(Path(str(result["output_pdf_path"])))

        self.assertNotRegex(pdf_text, r"\b97\b")
        self.assertNotRegex(pdf_text, r"\b124\b")
        self.assertNotIn("question_number", pdf_text)
        self.assertNotIn("numero original", pdf_text.lower())

    def test_public_main_pdf_hides_internal_paths_and_ids(self) -> None:
        selected_questions = self._selected_questions()

        result = self._build_public_main_pdf(selected_questions=selected_questions)

        self.assertTrue(result["ok"], result)
        pdf_text = _pdf_text(Path(str(result["output_pdf_path"])))
        forbidden_fragments = [
            str(self.tmp_path),
            "data/",
            "approved/images",
            "bank_question_id",
            "internal-bank-q097",
            "internal-bank-q124",
            "bank_image_path",
            "image_sha256",
            "sha-q097",
            "sha-q124",
            str(selected_questions[0]["bank_image_path"]),
            str(selected_questions[1]["bank_image_path"]),
        ]

        for forbidden_fragment in forbidden_fragments:
            with self.subTest(fragment=forbidden_fragment):
                self.assertNotIn(forbidden_fragment, pdf_text)

    def test_public_main_pdf_compresses_inserted_image_streams(self) -> None:
        first_image = _write_png(
            self.tmp_path / "approved" / "images" / "large_q001.png",
            size=(1300, 1500),
            color=(248, 252, 255),
        )
        second_image = _write_png(
            self.tmp_path / "approved" / "images" / "large_q002.png",
            size=(1300, 1500),
            color=(255, 250, 240),
        )
        selected_questions = self._selected_questions()
        selected_questions[0]["bank_image_path"] = str(first_image)
        selected_questions[1]["bank_image_path"] = str(second_image)

        result = self._build_public_main_pdf(selected_questions=selected_questions)

        self.assertTrue(result["ok"], result)
        pdf_path = Path(str(result["output_pdf_path"]))
        raw_rgb_bytes = (1300 * 1500 * 3) * 2
        self.assertLess(
            pdf_path.stat().st_size,
            raw_rgb_bytes // 5,
            "PDF should compress inserted image streams instead of storing raw RGB pixels.",
        )

    def _build_public_main_pdf(
        self,
        *,
        request: dict[str, Any] | None = None,
        selected_questions: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        try:
            from admilab.exams.public_pdf_builder import build_public_exam_pdf
        except ModuleNotFoundError as exc:
            if exc.name == "admilab.exams.public_pdf_builder":
                raise AssertionError(
                    "Expected T014 API: "
                    "admilab.exams.public_pdf_builder.build_public_exam_pdf"
                ) from exc
            raise

        return object_to_dict(
            build_public_exam_pdf(
                output_pdf_path=self.output_pdf_path,
                generation_id=GENERATION_ID,
                generated_at="2026-06-06",
                request=request or _request(),
                selected_questions=selected_questions or self._selected_questions(),
                taxonomy=_mini_taxonomy(),
                content_dir=self._content_dir(),
            )
        )

    def _selected_questions(self) -> list[dict[str, Any]]:
        first_image = _write_png(
            self.tmp_path / "approved" / "images" / "internal_q097.png",
            size=(220, 140),
            color=(248, 252, 255),
        )
        second_image = _write_png(
            self.tmp_path / "approved" / "images" / "internal_q124.png",
            size=(180, 180),
            color=(255, 250, 240),
        )
        return [
            {
                "bank_question_id": "internal-bank-q097",
                "question_number": 97,
                "bank_image_path": str(first_image),
                "image_sha256": "sha-q097",
                "course": "aritmetica",
                "topic": "expresiones_algebraicas",
                "subtopic": "polinomios",
                "university": "UNI",
                "question_year": 2024,
                "exam_period": "2024-I",
                "correct_answer": "A",
                "solution": "SOLUCION_PRIVADA_Q1",
            },
            {
                "bank_question_id": "internal-bank-q124",
                "question_number": 124,
                "bank_image_path": str(second_image),
                "image_sha256": "sha-q124",
                "course": "algebra",
                "topic": "funciones",
                "subtopic": "lineales",
                "university": "UNI",
                "question_year": 2023,
                "exam_period": "2023-II",
                "correct_answer": "D",
                "solution": "SOLUCION_PRIVADA_Q2",
            },
        ]

    def _content_dir(self) -> Path:
        content_dir = self.tmp_path / "content"
        content_dir.mkdir(parents=True, exist_ok=True)
        (content_dir / "pdf_cover_message.md").write_text(
            "AdmiLab ayuda a practicar por temas con simulacros imprimibles.\n",
            encoding="utf-8",
        )
        (content_dir / "pdf_motivational_phrases.yaml").write_text(
            "phrases: []\n",
            encoding="utf-8",
        )
        return content_dir


def _request(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "university": "UNI",
        "exam_type": "Simulacro personalizado",
        "course": ["Aritmetica", "Algebra"],
        "topic_summary": (
            "Aritmetica: Expresiones algebraicas; Algebra: Funciones"
        ),
        "question_count": 2,
        "include_answer_key": False,
        "alias": "Grupo publico",
        "watermark_text": None,
        "random_seed": 123,
    }
    data.update(overrides)
    return data


def _mini_taxonomy() -> dict[str, Any]:
    return {
        "universities": {
            "UNI": {"label": "UNI"},
        },
        "courses": {
            "aritmetica": {
                "label": "Aritmetica",
                "topics": {
                    "expresiones_algebraicas": {
                        "label": "Expresiones algebraicas",
                        "subtopics": {
                            "polinomios": {"label": "Polinomios"},
                        },
                    },
                },
            },
            "algebra": {
                "label": "Algebra",
                "topics": {
                    "funciones": {
                        "label": "Funciones",
                        "subtopics": {
                            "lineales": {"label": "Lineales"},
                        },
                    },
                },
            },
        },
    }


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
    draw.line(
        (16, size[1] // 2, size[0] - 16, size[1] // 2),
        fill=(80, 80, 80),
        width=2,
    )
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
