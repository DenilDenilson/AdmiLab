from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import (
    TINY_PNG_BYTES,
    all_bank_text,
    bank_db_path,
    object_to_dict,
    sha256_hex,
    sqlite_question_row,
    write_bank_image,
)


GENERATION_ID = "exam_20260606T074728Z_manifestt017"
RANDOM_SEED = 17017
COVER_MESSAGE = "AdmiLab practica por temas con simulacros imprimibles."
MOTIVATIONAL_PHRASES = [
    "Entrena con calma: una pregunta a la vez suma.",
    "La constancia vuelve familiar lo dificil.",
]
INTERNAL_BANK_QUESTION_IDS = {
    "test-import:candidate-manifest-q001",
    "test-import:candidate-manifest-q002",
}


class PublicPdfManifestContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = bank_db_path(self.tmp_path)
        self.output_dir = self.tmp_path / "data" / "generated"
        self.content_dir = self.tmp_path / "content"
        self.cover_message_path = self.content_dir / "pdf_cover_message.md"
        self.motivational_phrases_path = (
            self.content_dir / "pdf_motivational_phrases.yaml"
        )
        self._write_editable_pdf_content()
        self._initialize_bank(_bank_rows(self.tmp_path))

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_manifest_records_public_pdf_paths_and_output_pdf_alias(self) -> None:
        report, manifest = self._generate_manifest()

        self.assertEqual("success", report["status"], report)
        self.assertEqual("success", manifest["status"], manifest)

        for field_name in [
            "main_pdf_path",
            "answer_key_pdf_path",
            "output_pdf_path",
        ]:
            with self.subTest(field_name=field_name):
                self.assertIn(field_name, manifest)
                self.assertIsInstance(manifest[field_name], str)
                self.assertTrue(manifest[field_name].strip())

        main_pdf_path = Path(str(manifest["main_pdf_path"]))
        answer_key_pdf_path = Path(str(manifest["answer_key_pdf_path"]))

        self.assertEqual(str(main_pdf_path), manifest["output_pdf_path"])
        self.assertEqual(str(main_pdf_path), report["output_pdf_path"])
        self.assertTrue(main_pdf_path.is_file(), manifest)
        self.assertTrue(answer_key_pdf_path.is_file(), manifest)
        self.assertNotEqual(main_pdf_path, answer_key_pdf_path)

    def test_manifest_records_public_names_editorial_sources_and_layout(self) -> None:
        _report, manifest = self._generate_manifest()

        for field_name in [
            "main_pdf_public_filename",
            "answer_key_pdf_public_filename",
            "cover_message_source",
            "motivational_phrase_source",
            "motivational_phrase_selected",
            "layout_version",
        ]:
            with self.subTest(field_name=field_name):
                self.assertIn(field_name, manifest)

        main_pdf_path = Path(str(manifest["main_pdf_path"]))
        answer_key_pdf_path = Path(str(manifest["answer_key_pdf_path"]))

        self.assertEqual(
            main_pdf_path.name,
            manifest["main_pdf_public_filename"],
        )
        self.assertEqual(
            answer_key_pdf_path.name,
            manifest["answer_key_pdf_public_filename"],
        )
        self.assertTrue(str(manifest["main_pdf_public_filename"]).endswith(".pdf"))
        self.assertTrue(
            str(manifest["answer_key_pdf_public_filename"]).endswith(".pdf")
        )
        self.assertIn("Clave", str(manifest["answer_key_pdf_public_filename"]))

        self.assertEqual(str(self.cover_message_path), manifest["cover_message_source"])
        self.assertEqual(
            str(self.motivational_phrases_path),
            manifest["motivational_phrase_source"],
        )
        self.assertEqual(
            _expected_motivational_phrase(),
            manifest["motivational_phrase_selected"],
        )

        from admilab.exams import LAYOUT_VERSION

        self.assertEqual(LAYOUT_VERSION, manifest["layout_version"])

    def test_manifest_keeps_internal_ids_only_inside_selected_questions(self) -> None:
        _report, manifest = self._generate_manifest()

        selected_questions = _selected_questions(manifest)
        self.assertEqual(2, len(selected_questions), manifest)
        self.assertEqual(
            INTERNAL_BANK_QUESTION_IDS,
            {str(question["bank_question_id"]) for question in selected_questions},
        )

        top_level_manifest = dict(manifest)
        top_level_manifest.pop("selected_questions", None)
        top_level_text = all_bank_text(top_level_manifest)

        for internal_id in INTERNAL_BANK_QUESTION_IDS:
            with self.subTest(internal_id=internal_id):
                self.assertNotIn(internal_id.lower(), top_level_text)
        for internal_field_name in ["bank_question_id", "candidate_id"]:
            with self.subTest(internal_field_name=internal_field_name):
                self.assertNotIn(internal_field_name, top_level_text)

    def test_manifest_links_main_pdf_and_answer_key_by_generation_id(self) -> None:
        report, manifest = self._generate_manifest()

        self.assertEqual(GENERATION_ID, report["generation_id"])
        self.assertEqual(GENERATION_ID, manifest["generation_id"])

        main_pdf_path = Path(str(manifest["main_pdf_path"]))
        answer_key_pdf_path = Path(str(manifest["answer_key_pdf_path"]))

        self.assertEqual(main_pdf_path.parent, answer_key_pdf_path.parent)
        self.assertEqual(GENERATION_ID, main_pdf_path.parent.name)
        self.assertEqual(GENERATION_ID, answer_key_pdf_path.parent.name)
        self.assertIn("manifestt017", main_pdf_path.name)
        self.assertIn("manifestt017", answer_key_pdf_path.name)

    def _generate_manifest(self) -> tuple[dict[str, Any], dict[str, Any]]:
        report = _generate_exam_pdf(
            self,
            request=_request(
                output_dir=self.output_dir,
                content_dir=self.content_dir,
            ),
            db_path=self.db_path,
            generation_id=GENERATION_ID,
        )
        manifest_path = Path(str(report["manifest_path"]))
        self.assertTrue(manifest_path.is_file(), report)
        return report, _read_json(manifest_path)

    def _initialize_bank(self, rows: list[dict[str, Any]]) -> None:
        from admilab.bank import initialize_question_bank

        result = object_to_dict(initialize_question_bank(self.db_path))
        self.assertTrue(result["ok"], result)
        with closing(sqlite3.connect(self.db_path)) as connection:
            for row in rows:
                _insert_question(connection, row)
            connection.commit()

    def _write_editable_pdf_content(self) -> None:
        self.content_dir.mkdir(parents=True, exist_ok=True)
        self.cover_message_path.write_text(f"{COVER_MESSAGE}\n", encoding="utf-8")
        self.motivational_phrases_path.write_text(
            "\n".join(
                [
                    "phrases:",
                    *[f'  - "{phrase}"' for phrase in MOTIVATIONAL_PHRASES],
                    "",
                ]
            ),
            encoding="utf-8",
        )


def _generate_exam_pdf(
    test_case: unittest.TestCase,
    *,
    request: dict[str, Any],
    db_path: Path,
    generation_id: str,
) -> dict[str, Any]:
    import admilab.exams as exams

    generator = getattr(exams, "generate_exam_pdf", None)
    if generator is None:
        test_case.fail("Expected admilab.exams.generate_exam_pdf")

    result = object_to_dict(
        generator(
            request=request,
            db_path=db_path,
            generation_id=generation_id,
        )
    )
    if not isinstance(result, dict):
        test_case.fail(f"Expected generation report dict, got: {result!r}")
    return result


def _request(*, output_dir: Path, content_dir: Path) -> dict[str, Any]:
    return {
        "university": "UNI",
        "exam_type": "Matematica",
        "question_count": 2,
        "course": "matematica",
        "topic": "algebra",
        "topic_summary": "Algebra: Ecuaciones",
        "subtopic": "ecuaciones",
        "difficulty": "intermedio",
        "include_answer_key": True,
        "alias": "Grupo T017",
        "watermark_text": "AdmiLab T017",
        "random_seed": RANDOM_SEED,
        "output_dir": str(output_dir),
        "content_dir": str(content_dir),
    }


def _bank_rows(tmp_path: Path) -> list[dict[str, Any]]:
    first_image = write_bank_image(
        tmp_path,
        "data/approved/images/manifest_q001.png",
        contents=TINY_PNG_BYTES,
    )
    second_image = write_bank_image(
        tmp_path,
        "data/approved/images/manifest_q002.png",
        contents=TINY_PNG_BYTES,
    )
    return [
        _question_row(
            "manifest-q001",
            bank_question_id="test-import:candidate-manifest-q001",
            bank_image_path=first_image,
            correct_answer="A",
        ),
        _question_row(
            "manifest-q002",
            bank_question_id="test-import:candidate-manifest-q002",
            bank_image_path=second_image,
            correct_answer="D",
        ),
    ]


def _question_row(
    external_id: str,
    *,
    bank_question_id: str,
    bank_image_path: Path,
    correct_answer: str,
) -> dict[str, Any]:
    candidate_id = f"candidate-{external_id}"
    return sqlite_question_row(
        bank_question_id=bank_question_id,
        candidate_id=candidate_id,
        external_id=external_id,
        source_name="UNI 2024-I",
        source_type="exam",
        university="UNI",
        question_number=external_id.removeprefix("manifest-q"),
        question_year=2024,
        exam_period="2024-I",
        course="matematica",
        topic="algebra",
        subtopic="ecuaciones",
        difficulty="intermedio",
        correct_answer=correct_answer,
        has_correct_answer=1,
        bank_image_path=str(bank_image_path),
        image_sha256=sha256_hex(TINY_PNG_BYTES),
        review_status="approved",
        bank_status="active",
        license_status="authorized",
    )


def _insert_question(connection: sqlite3.Connection, row: dict[str, Any]) -> None:
    columns = list(row)
    placeholders = ", ".join("?" for _column in columns)
    column_sql = ", ".join(columns)
    values = [row[column] for column in columns]
    connection.execute(
        f"INSERT INTO questions ({column_sql}) VALUES ({placeholders})",
        values,
    )


def _read_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _selected_questions(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    selected_questions = manifest.get("selected_questions")
    if not isinstance(selected_questions, list):
        raise AssertionError(f"Expected selected_questions list: {manifest}")
    return [
        question
        for question in selected_questions
        if isinstance(question, dict)
    ]


def _expected_motivational_phrase() -> str | None:
    from admilab.exams.pdf_content import select_motivational_phrase

    result = object_to_dict(
        select_motivational_phrase(
            MOTIVATIONAL_PHRASES,
            generation_id=GENERATION_ID,
            random_seed=RANDOM_SEED,
        )
    )
    return result["phrase"]


if __name__ == "__main__":
    unittest.main()
