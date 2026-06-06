from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import object_to_dict


GENERATION_ID = "exam_20260606T074728Z_8836cd"


class PublicAnswerKeyPdfContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.output_pdf_path = (
            self.tmp_path / "generated" / "AdmiLab_UNI_Clave_8836cd.pdf"
        )

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_generates_answer_key_pdf_even_when_request_disables_embedded_key(
        self,
    ) -> None:
        result = self._build_public_answer_key_pdf(
            request=_request(include_answer_key=False),
        )

        self.assertTrue(result["ok"], result)
        pdf_path = Path(str(result["output_pdf_path"]))
        self.assertEqual(self.output_pdf_path, pdf_path)
        self.assertTrue(pdf_path.is_file())
        self.assertGreaterEqual(_pdf_page_count(pdf_path), 1)

        normalized_text = _pdf_text(pdf_path).lower()
        self.assertIn("admilab", normalized_text)
        self.assertIn("clave", normalized_text)

    def test_shares_generation_id_and_uses_question_local_numbering(
        self,
    ) -> None:
        result = self._build_public_answer_key_pdf()

        self.assertTrue(result["ok"], result)
        pdf_text = _pdf_text(Path(str(result["output_pdf_path"])))

        self.assertIn(GENERATION_ID, pdf_text)
        self.assertTrue(_has_answer_pair(pdf_text, 1, "A"), pdf_text)
        self.assertTrue(_has_answer_pair(pdf_text, 2, "sin clave"), pdf_text)
        self.assertTrue(_has_answer_pair(pdf_text, 3, "E"), pdf_text)

    def test_missing_answer_is_rendered_as_sin_clave(self) -> None:
        result = self._build_public_answer_key_pdf()

        self.assertTrue(result["ok"], result)
        normalized_text = _pdf_text(Path(str(result["output_pdf_path"]))).lower()

        self.assertRegex(normalized_text, r"(?s)\b2\b.*sin clave")

    def test_answer_key_pdf_never_includes_solutions(self) -> None:
        result = self._build_public_answer_key_pdf()

        self.assertTrue(result["ok"], result)
        pdf_text = _pdf_text(Path(str(result["output_pdf_path"])))
        normalized_text = pdf_text.lower()

        self.assertNotIn("SOLUCION_PRIVADA_Q1", pdf_text)
        self.assertNotIn("SOLUCION_PRIVADA_Q2", pdf_text)
        self.assertNotIn("SOLUCION_PRIVADA_Q3", pdf_text)
        self.assertNotIn("solution", normalized_text)

    def test_answer_key_pdf_hides_internal_paths_and_ids(self) -> None:
        selected_questions = self._selected_questions()

        result = self._build_public_answer_key_pdf(
            selected_questions=selected_questions,
        )

        self.assertTrue(result["ok"], result)
        pdf_text = _pdf_text(Path(str(result["output_pdf_path"])))
        normalized_text = pdf_text.lower()
        forbidden_fragments = [
            str(self.tmp_path),
            "data/",
            "approved/images",
            "bank_question_id",
            "bank-question-internal-q001",
            "bank-question-internal-q002",
            "bank-question-internal-q003",
            "candidate_id",
            "candidate-internal-q001",
            "external_id",
            "external-internal-q001",
            "bank_image_path",
            "original_image_path",
            "review_current_image_path",
            "image_sha256",
            "sha-internal-key-q001",
            str(selected_questions[0]["bank_image_path"]),
            str(selected_questions[1]["bank_image_path"]),
            str(selected_questions[2]["bank_image_path"]),
        ]

        for forbidden_fragment in forbidden_fragments:
            with self.subTest(fragment=forbidden_fragment):
                self.assertNotIn(forbidden_fragment.lower(), normalized_text)

    def _build_public_answer_key_pdf(
        self,
        *,
        request: dict[str, Any] | None = None,
        selected_questions: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        try:
            from admilab.exams.answer_key_pdf import build_public_answer_key_pdf
        except ModuleNotFoundError as exc:
            if exc.name == "admilab.exams.answer_key_pdf":
                raise AssertionError(
                    "Expected T015 API: "
                    "admilab.exams.answer_key_pdf.build_public_answer_key_pdf"
                ) from exc
            raise

        return object_to_dict(
            build_public_answer_key_pdf(
                output_pdf_path=self.output_pdf_path,
                generation_id=GENERATION_ID,
                generated_at="2026-06-06",
                request=request or _request(),
                selected_questions=selected_questions or self._selected_questions(),
                taxonomy=_mini_taxonomy(),
            )
        )

    def _selected_questions(self) -> list[dict[str, Any]]:
        first_image = _write_png(
            self.tmp_path / "approved" / "images" / "internal_key_q001.png",
            size=(220, 140),
            color=(248, 252, 255),
        )
        second_image = _write_png(
            self.tmp_path / "approved" / "images" / "internal_key_q002.png",
            size=(180, 180),
            color=(255, 250, 240),
        )
        third_image = _write_png(
            self.tmp_path / "approved" / "images" / "internal_key_q003.png",
            size=(200, 160),
            color=(248, 255, 246),
        )
        return [
            {
                "bank_question_id": "bank-question-internal-q001",
                "candidate_id": "candidate-internal-q001",
                "external_id": "external-internal-q001",
                "question_number": 317,
                "bank_image_path": str(first_image),
                "original_image_path": "data/candidates/internal-original-q001.png",
                "review_current_image_path": (
                    "data/reviewed/internal-current-q001.png"
                ),
                "image_sha256": "sha-internal-key-q001",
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
                "bank_question_id": "bank-question-internal-q002",
                "question_number": 426,
                "bank_image_path": str(second_image),
                "image_sha256": "sha-internal-key-q002",
                "course": "algebra",
                "topic": "funciones",
                "subtopic": "lineales",
                "university": "UNI",
                "question_year": 2023,
                "exam_period": "2023-II",
                "correct_answer": None,
                "solution": "SOLUCION_PRIVADA_Q2",
            },
            {
                "bank_question_id": "bank-question-internal-q003",
                "question_number": 509,
                "bank_image_path": str(third_image),
                "image_sha256": "sha-internal-key-q003",
                "course": "geometria",
                "topic": "triangulos",
                "subtopic": "congruencia",
                "university": "UNI",
                "question_year": 2022,
                "exam_period": "2022-I",
                "correct_answer": "E",
                "solution": "SOLUCION_PRIVADA_Q3",
            },
        ]


def _request(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "university": "UNI",
        "exam_type": "Simulacro personalizado",
        "course": ["Aritmetica", "Algebra", "Geometria"],
        "topic_summary": (
            "Aritmetica: Expresiones algebraicas; "
            "Algebra: Funciones; Geometria: Triangulos"
        ),
        "question_count": 3,
        "include_answer_key": True,
        "alias": "Grupo publico",
        "watermark_text": "MARCA_PRIVADA_NO_VISIBLE",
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
            "geometria": {
                "label": "Geometria",
                "topics": {
                    "triangulos": {
                        "label": "Triangulos",
                        "subtopics": {
                            "congruencia": {"label": "Congruencia"},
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


def _has_answer_pair(pdf_text: str, position: int, answer: str) -> bool:
    pattern = (
        rf"(?is)(?:^|\s){re.escape(str(position))}"
        rf"\s*(?:[.)-]\s*)?{re.escape(answer)}(?:\s|$)"
    )
    return re.search(pattern, pdf_text) is not None


if __name__ == "__main__":
    unittest.main()
