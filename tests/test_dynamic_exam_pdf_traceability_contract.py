from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import object_to_dict


class DynamicExamPdfTraceabilityContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.output_pdf_path = self.tmp_path / "generated" / "exam.pdf"
        self.generation_id = "exam_20260606T120000Z_dynamic_traceability"
        self.selected_questions = [
            _selected_question(
                self.tmp_path,
                position=1,
                image_name="dynamic-q001.png",
                bank_question_id="bank-question-internal-q001",
                candidate_id="candidate-internal-q001",
                external_id="external-internal-q001",
                source_name="UNI 2024-I",
                course="algebra",
                topic="factorizacion",
                subtopic="polinomios",
                question_year=2024,
                exam_period="2024-I",
                question_number="17",
                correct_answer="A",
            ),
            _selected_question(
                self.tmp_path,
                position=2,
                image_name="dynamic-q002.png",
                bank_question_id="bank-question-internal-q002",
                candidate_id="candidate-internal-q002",
                external_id="external-internal-q002",
                source_name="UNI 2023-II",
                course="geometria",
                topic="triangulos",
                subtopic="congruencia",
                question_year=2023,
                exam_period="2023-II",
                question_number="42",
                correct_answer=None,
                has_correct_answer=False,
            ),
        ]

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_pdf_includes_university_and_exam_type(self) -> None:
        pdf_text = self._build_and_extract_text()

        self.assertIn("UNI", pdf_text)
        self.assertIn("matematica", pdf_text.lower())

    def test_pdf_includes_generation_id(self) -> None:
        pdf_text = self._build_and_extract_text()

        self.assertIn(self.generation_id, pdf_text)

    def test_pdf_includes_dynamic_quota_or_filter_summary(self) -> None:
        pdf_text = self._build_and_extract_text()
        normalized_text = pdf_text.lower()

        self.assertTrue(
            any(
                label in normalized_text
                for label in [
                    "cuotas",
                    "quotas",
                    "filtros principales",
                    "main filters",
                    "resumen",
                ]
            ),
            pdf_text,
        )
        self.assertIn("algebra", normalized_text)
        self.assertIn("geometria", normalized_text)
        self.assertRegex(normalized_text, r"\b1\b")
        self.assertIn("factorizacion", normalized_text)
        self.assertIn("triangulos", normalized_text)

    def test_visible_traceability_includes_course_and_topic(self) -> None:
        pdf_text = self._build_and_extract_text()
        normalized_text = pdf_text.lower()

        self.assertIn("algebra", normalized_text)
        self.assertIn("factorizacion", normalized_text)
        self.assertIn("geometria", normalized_text)
        self.assertIn("triangulos", normalized_text)

    def test_visible_traceability_includes_source_year_period_or_original_number(
        self,
    ) -> None:
        pdf_text = self._build_and_extract_text()

        self.assertIn("UNI 2024-I", pdf_text)
        self.assertIn("2024", pdf_text)
        self.assertIn("2024-I", pdf_text)
        self.assertRegex(pdf_text, r"(?i)(numero|nro|number|original).*17")

    def test_pdf_does_not_include_bank_question_id(self) -> None:
        pdf_text = self._build_and_extract_text()
        normalized_text = pdf_text.lower()

        self.assertNotIn("bank_question_id", normalized_text)
        self.assertNotIn("bank-question-internal-q001", pdf_text)
        self.assertNotIn("bank-question-internal-q002", pdf_text)
        self.assertNotIn("candidate-internal-q001", pdf_text)
        self.assertNotIn("external-internal-q001", pdf_text)

    def test_pdf_does_not_include_internal_paths(self) -> None:
        pdf_text = self._build_and_extract_text()

        forbidden_paths = [
            "bank_image_path",
            "source_path",
            "original_image_path",
            "data/",
            "/data/",
            "/approved/images/",
            str(self.tmp_path),
            str(Path.home()),
        ]
        for forbidden_path in forbidden_paths:
            with self.subTest(forbidden_path=forbidden_path):
                self.assertNotIn(forbidden_path, pdf_text)

    def test_pdf_adds_final_printable_answer_sheet(self) -> None:
        self._build_pdf(include_answer_key=True)

        pages = _pdf_page_texts(self.output_pdf_path)
        self.assertGreaterEqual(len(pages), 4)
        answer_sheet = pages[-1]
        normalized_answer_sheet = answer_sheet.lower()

        self.assertTrue(
            "hoja de respuestas" in normalized_answer_sheet
            or "clave de respuestas" in normalized_answer_sheet
            or "answer key" in normalized_answer_sheet,
            answer_sheet,
        )
        self.assertIn(self.generation_id, answer_sheet)
        self.assertRegex(answer_sheet, r"(?s)\b1\b.*A")
        self.assertRegex(normalized_answer_sheet, r"(?s)\b2\b.*sin clave")
        self.assertNotIn("Pregunta 1", answer_sheet)
        self.assertNotIn("Pregunta 2", answer_sheet)

    def _build_and_extract_text(self) -> str:
        self._build_pdf(include_answer_key=True)
        return "\n".join(_pdf_page_texts(self.output_pdf_path))

    def _build_pdf(self, *, include_answer_key: bool) -> None:
        import admilab.exams as exams

        build_pdf = getattr(exams, "build_exam_pdf", None)
        if build_pdf is None:
            self.skipTest("Expected admilab.exams.build_exam_pdf")

        result = object_to_dict(
            build_pdf(
                generation_id=self.generation_id,
                generated_at="2026-06-06 12:00 UTC",
                request=_dynamic_request(include_answer_key=include_answer_key),
                selected_questions=self.selected_questions,
                output_pdf_path=self.output_pdf_path,
            )
        )

        self.assertTrue(result["ok"], result)
        self.assertTrue(self.output_pdf_path.is_file(), result)


def _dynamic_request(*, include_answer_key: bool) -> dict[str, Any]:
    return {
        "university": "UNI",
        "exam_type": "matematica",
        "exam_kind": "ordinario",
        "profile_mode": "fixed_quotas",
        "course_quotas": [
            {"course": "algebra", "quota": 1},
            {"course": "geometria", "quota": 1},
        ],
        "topic_selections": [
            {
                "course": "algebra",
                "mode": "topic_range",
                "from_topic": "factorizacion",
                "to_topic": "factorizacion",
                "quota": 1,
                "selected_topics": [
                    {"id": "factorizacion", "topic": "factorizacion", "order": 10}
                ],
            },
            {
                "course": "geometria",
                "mode": "all_topics",
                "quota": 1,
                "selected_topics": [
                    {"id": "triangulos", "topic": "triangulos", "order": 10}
                ],
            },
        ],
        "availability": {
            "total_required": 2,
            "total_available": 6,
            "can_generate": True,
            "courses": [
                {
                    "course": "algebra",
                    "quota": 1,
                    "available": 3,
                    "topics": [
                        {
                            "topic": "factorizacion",
                            "available": 3,
                            "quota_required": 1,
                        }
                    ],
                },
                {
                    "course": "geometria",
                    "quota": 1,
                    "available": 3,
                    "topics": [
                        {
                            "topic": "triangulos",
                            "available": 3,
                            "quota_required": 1,
                        }
                    ],
                },
            ],
        },
        "total_quota": 2,
        "total_questions": 2,
        "include_answer_key": include_answer_key,
        "alias": "Grupo T016",
        "watermark_text": "AdmiLab T016",
        "random_seed": 616,
    }


def _selected_question(
    tmp_path: Path,
    *,
    position: int,
    image_name: str,
    bank_question_id: str,
    candidate_id: str,
    external_id: str,
    source_name: str,
    course: str,
    topic: str,
    subtopic: str,
    question_year: int,
    exam_period: str,
    question_number: str,
    correct_answer: str | None,
    has_correct_answer: bool = True,
) -> dict[str, Any]:
    image_path = _write_png(
        tmp_path / "data" / "approved" / "images" / image_name,
        size=(340, 180),
        color=(245, 249, 255),
    )
    return {
        "position": position,
        "bank_question_id": bank_question_id,
        "candidate_id": candidate_id,
        "external_id": external_id,
        "source_name": source_name,
        "source_path": "data/raw/internal-source.pdf",
        "university": "UNI",
        "course": course,
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": "intermedio",
        "question_year": question_year,
        "exam_period": exam_period,
        "question_number": question_number,
        "has_correct_answer": has_correct_answer,
        "correct_answer": correct_answer,
        "bank_image_path": str(image_path),
        "original_image_path": "data/candidates/internal-original.png",
        "image_sha256": f"sha-{external_id}",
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


def _pdf_page_texts(pdf_path: Path) -> list[str]:
    try:
        import fitz
    except ModuleNotFoundError as exc:
        raise AssertionError("PyMuPDF must be importable as fitz") from exc

    with fitz.open(pdf_path) as document:
        return [page.get_text() for page in document]


if __name__ == "__main__":
    unittest.main()
