from __future__ import annotations

import re
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import bank_db_path, object_to_dict
from tests.test_dynamic_exam_generation_e2e_contract import (
    _dynamic_uni_matematica_request,
    _insert_question,
    _read_json,
    _sufficient_uni_matematica_rows,
)


GENERATION_ID = "exam_20260606T120000Z_public_e2e_t021"


class PublicDynamicExamEndToEndContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = bank_db_path(self.tmp_path)
        self.output_dir = self.tmp_path / "data" / "generated"
        self.content_dir = self.tmp_path / "content"
        self._write_public_content()
        self._initialize_bank(_sufficient_uni_matematica_rows(self.tmp_path))

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_dynamic_uni_profile_generates_public_main_key_and_manifest(
        self,
    ) -> None:
        report = _generate_dynamic_exam_pdf(
            self,
            request=_public_dynamic_request(content_dir=self.content_dir),
            db_path=self.db_path,
            output_dir=self.output_dir,
            generation_id=GENERATION_ID,
        )

        self.assertEqual("success", report["status"], report)
        self.assertEqual(GENERATION_ID, report["generation_id"])
        self.assertEqual(40, report["question_count_selected"], report)

        generation_dir = self.output_dir / GENERATION_ID
        manifest_path = _required_existing_path(self, report, "manifest_path")
        main_pdf_path = _required_existing_path(self, report, "main_pdf_path")
        answer_key_pdf_path = _required_existing_path(
            self,
            report,
            "answer_key_pdf_path",
        )

        self.assertEqual(generation_dir / "manifest.json", manifest_path)
        self.assertEqual(generation_dir, main_pdf_path.parent)
        self.assertEqual(generation_dir, answer_key_pdf_path.parent)
        self.assertEqual(main_pdf_path, Path(str(report["output_pdf_path"])))
        self.assertNotEqual(main_pdf_path, answer_key_pdf_path)

        _assert_openable_pdf(self, main_pdf_path)
        _assert_openable_pdf(self, answer_key_pdf_path)

        manifest = _read_json(manifest_path)
        self.assertEqual("success", manifest["status"])
        self.assertEqual(GENERATION_ID, manifest["generation_id"])
        self.assertEqual(str(manifest_path), manifest["manifest_path"])
        self.assertEqual(str(main_pdf_path), manifest["main_pdf_path"])
        self.assertEqual(str(answer_key_pdf_path), manifest["answer_key_pdf_path"])
        self.assertEqual(str(main_pdf_path), manifest["output_pdf_path"])
        self.assertEqual(
            main_pdf_path.name,
            manifest["main_pdf_public_filename"],
        )
        self.assertEqual(
            answer_key_pdf_path.name,
            manifest["answer_key_pdf_public_filename"],
        )
        self.assertIn("Clave", str(manifest["answer_key_pdf_public_filename"]))

        selected_questions = _selected_questions(manifest)
        self.assertEqual(40, len(selected_questions), manifest)

        main_text = _pdf_text(main_pdf_path)
        answer_key_text = _pdf_text(answer_key_pdf_path)
        self.assertIn(GENERATION_ID, main_text)
        self.assertIn(GENERATION_ID, answer_key_text)

        _assert_main_numbering_matches_answer_key(
            self,
            main_text=main_text,
            answer_key_text=answer_key_text,
            selected_questions=selected_questions,
        )
        _assert_main_pdf_has_no_embedded_answers(self, main_text, selected_questions)
        _assert_main_pdf_hides_internal_details(
            self,
            main_text,
            selected_questions,
        )

    def _initialize_bank(self, rows: list[dict[str, Any]]) -> None:
        from admilab.bank import initialize_question_bank

        result = object_to_dict(initialize_question_bank(self.db_path))
        self.assertTrue(result["ok"], result)
        with closing(sqlite3.connect(self.db_path)) as connection:
            for row in rows:
                _insert_question(connection, row)
            connection.commit()

    def _write_public_content(self) -> None:
        self.content_dir.mkdir(parents=True, exist_ok=True)
        (self.content_dir / "pdf_cover_message.md").write_text(
            "AdmiLab genera simulacros imprimibles por temas aprobados.\n",
            encoding="utf-8",
        )
        (self.content_dir / "pdf_motivational_phrases.yaml").write_text(
            "phrases: []\n",
            encoding="utf-8",
        )


def _public_dynamic_request(*, content_dir: Path) -> dict[str, Any]:
    request = _dynamic_uni_matematica_request()
    request.update(
        {
            "alias": "Grupo T021",
            "content_dir": str(content_dir),
            "include_answer_key": True,
            "random_seed": 21021,
            "watermark_text": "MARCA_INTERNA_T021_NO_VISIBLE",
        }
    )
    return request


def _generate_dynamic_exam_pdf(
    test_case: unittest.TestCase,
    *,
    request: dict[str, Any],
    db_path: Path,
    output_dir: Path,
    generation_id: str,
) -> dict[str, Any]:
    import admilab.exams as exams

    generator = getattr(exams, "generate_dynamic_exam_pdf", None)
    if generator is None:
        test_case.fail(
            "Expected admilab.exams.generate_dynamic_exam_pdf for 004e T021"
        )

    result = object_to_dict(
        generator(
            request=request,
            db_path=db_path,
            output_dir=output_dir,
            generation_id=generation_id,
        )
    )
    if not isinstance(result, dict):
        test_case.fail(f"Expected JSON-ready generation report, got: {result!r}")
    return result


def _required_existing_path(
    test_case: unittest.TestCase,
    payload: dict[str, Any],
    field_name: str,
) -> Path:
    test_case.assertIn(field_name, payload)
    value = payload.get(field_name)
    if not isinstance(value, str) or not value.strip():
        test_case.fail(f"Expected non-empty {field_name} in generation report")
    path = Path(str(value))
    test_case.assertTrue(path.is_file(), f"Expected existing {field_name}: {path}")
    return path


def _assert_openable_pdf(test_case: unittest.TestCase, pdf_path: Path) -> None:
    try:
        import fitz
    except ModuleNotFoundError as exc:
        raise AssertionError("PyMuPDF must be importable as fitz") from exc

    with fitz.open(pdf_path) as document:
        test_case.assertGreater(document.page_count, 0, str(pdf_path))


def _selected_questions(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    selected_questions = manifest.get("selected_questions")
    if not isinstance(selected_questions, list):
        raise AssertionError(f"Expected selected_questions list: {manifest!r}")
    normalized: list[dict[str, Any]] = []
    for question in selected_questions:
        if not isinstance(question, dict):
            raise AssertionError(f"Expected selected question dict: {question!r}")
        normalized.append(question)
    return normalized


def _assert_main_numbering_matches_answer_key(
    test_case: unittest.TestCase,
    *,
    main_text: str,
    answer_key_text: str,
    selected_questions: list[dict[str, Any]],
) -> None:
    expected_positions = list(range(1, len(selected_questions) + 1))
    actual_positions = [int(question["position"]) for question in selected_questions]
    test_case.assertEqual(expected_positions, actual_positions)

    for question in selected_questions:
        position = int(question["position"])
        with test_case.subTest(position=position):
            test_case.assertTrue(
                _has_public_question_label(main_text, position),
                main_text,
            )
            test_case.assertTrue(
                _has_answer_pair(
                    answer_key_text,
                    position,
                    _answer_text(question.get("correct_answer")),
                ),
                answer_key_text,
            )


def _assert_main_pdf_has_no_embedded_answers(
    test_case: unittest.TestCase,
    main_text: str,
    selected_questions: list[dict[str, Any]],
) -> None:
    normalized_text = main_text.lower()
    for forbidden in [
        "clave de respuestas",
        "hoja de respuestas",
        "answer key",
        "sin clave",
        "solution",
        "solucion",
        "marca_interna_t021_no_visible",
    ]:
        with test_case.subTest(forbidden=forbidden):
            test_case.assertNotIn(forbidden, normalized_text)

    for question in selected_questions:
        position = int(question["position"])
        answer = _answer_text(question.get("correct_answer"))
        with test_case.subTest(answer_position=position):
            test_case.assertFalse(
                _has_answer_pair(main_text, position, answer),
                main_text,
            )


def _assert_main_pdf_hides_internal_details(
    test_case: unittest.TestCase,
    main_text: str,
    selected_questions: list[dict[str, Any]],
) -> None:
    normalized_text = main_text.lower()
    forbidden_fragments = [
        "bank_question_id",
        "candidate_id",
        "external_id",
        "bank_image_path",
        "source_path",
        "original_image_path",
        "review_current_image_path",
        "image_sha256",
        "data/",
        "/data/",
        "approved/images",
        "candidates/",
        str(Path.home()).lower(),
    ]
    for question in selected_questions:
        forbidden_fragments.extend(
            [
                str(question.get("bank_question_id", "")).lower(),
                str(question.get("candidate_id", "")).lower(),
                str(question.get("external_id", "")).lower(),
                str(question.get("bank_image_path", "")).lower(),
                str(question.get("original_image_path", "")).lower(),
                str(question.get("review_current_image_path", "")).lower(),
                str(question.get("image_sha256", "")).lower(),
            ]
        )

    for forbidden in {item for item in forbidden_fragments if item}:
        with test_case.subTest(forbidden=forbidden):
            test_case.assertNotIn(forbidden, normalized_text)


def _pdf_text(pdf_path: Path) -> str:
    try:
        import fitz
    except ModuleNotFoundError as exc:
        raise AssertionError("PyMuPDF must be importable as fitz") from exc

    with fitz.open(pdf_path) as document:
        return "\n".join(page.get_text() for page in document)


def _has_public_question_label(pdf_text: str, position: int) -> bool:
    pattern = rf"(?im)(?:^|\n)\s*{re.escape(str(position))}\.\s+\S"
    return re.search(pattern, pdf_text) is not None


def _has_answer_pair(pdf_text: str, position: int, answer: str) -> bool:
    pattern = (
        rf"(?is)(?:^|\s){re.escape(str(position))}"
        rf"\s*(?:[.)-]\s*)?{re.escape(answer)}(?:\s|$)"
    )
    return re.search(pattern, pdf_text) is not None


def _answer_text(value: Any) -> str:
    text = "" if value is None else str(value).strip()
    return text or "sin clave"


if __name__ == "__main__":
    unittest.main()
