from __future__ import annotations

import unittest

from tests.fixtures.bank_factory import object_to_dict


class PublicPdfFilenamesContractTests(unittest.TestCase):
    def test_builds_public_main_pdf_filename(self) -> None:
        filenames = _build_public_pdf_filenames(
            university_label="UNI",
            exam_label="Matemática",
            generated_at="2026-06-06T07:47:28Z",
            generation_id="exam_20260606T074728Z_8836cd",
        )

        self.assertEqual(
            "AdmiLab_UNI_Matematica_2026-06-06_8836cd.pdf",
            filenames["main_pdf_filename"],
        )

    def test_builds_public_answer_key_pdf_filename(self) -> None:
        filenames = _build_public_pdf_filenames(
            university_label="UNI",
            exam_label="Matemática",
            generated_at="2026-06-06T07:47:28Z",
            generation_id="exam_20260606T074728Z_8836cd",
        )

        self.assertEqual(
            "AdmiLab_UNI_Matematica_Clave_2026-06-06_8836cd.pdf",
            filenames["answer_key_pdf_filename"],
        )

    def test_public_filenames_include_iso_date_and_short_generation_suffix(self) -> None:
        filenames = _build_public_pdf_filenames(
            university_label="UNI",
            exam_label="Matemática",
            generated_at="2026-06-06T07:47:28Z",
            generation_id="exam_20260606T074728Z_8836cd",
        )

        for filename in _public_filename_values(filenames):
            self.assertIn("2026-06-06", filename)
            self.assertIn("8836cd", filename)
            self.assertNotIn("20260606T074728Z", filename)
            self.assertNotIn("exam_20260606T074728Z_8836cd", filename)

    def test_public_filenames_normalize_accents_spaces_and_unsafe_characters(
        self,
    ) -> None:
        filenames = _build_public_pdf_filenames(
            university_label="  U/N\\I .. ",
            exam_label="  Matemática Avanzada: Álgebra & Geometría  ",
            generated_at="2026-06-06T07:47:28Z",
            generation_id="exam_20260606T074728Z_8836cd",
        )

        self.assertEqual(
            "AdmiLab_U_N_I_Matematica_Avanzada_Algebra_Geometria_2026-06-06_8836cd.pdf",
            filenames["main_pdf_filename"],
        )
        self.assertEqual(
            "AdmiLab_U_N_I_Matematica_Avanzada_Algebra_Geometria_Clave_2026-06-06_8836cd.pdf",
            filenames["answer_key_pdf_filename"],
        )

    def test_public_filenames_do_not_leak_paths_or_internal_bank_ids(self) -> None:
        filenames = _build_public_pdf_filenames(
            university_label="UNI data/approved/images",
            exam_label="Matemática test-import:candidate-q001",
            generated_at="2026-06-06T07:47:28Z",
            generation_id="exam_20260606T074728Z_8836cd",
            bank_question_id="test-import:candidate-q001",
            candidate_id="candidate-q001",
            bank_image_path="data/approved/images/q001.png",
            output_dir="data/generated/exam_20260606T074728Z_8836cd",
        )

        forbidden_fragments = [
            "/",
            "\\",
            "..",
            "bank_question_id",
            "candidate_id",
            "data/",
            "approved/images",
            "test-import:candidate-q001",
        ]
        for filename in _public_filename_values(filenames):
            for fragment in forbidden_fragments:
                self.assertNotIn(fragment, filename)


def _build_public_pdf_filenames(**kwargs: object) -> dict[str, object]:
    from admilab.exams.pdf_filenames import build_public_pdf_filenames

    return object_to_dict(build_public_pdf_filenames(**kwargs))


def _public_filename_values(filenames: dict[str, object]) -> list[str]:
    return [
        str(filenames["main_pdf_filename"]),
        str(filenames["answer_key_pdf_filename"]),
    ]


if __name__ == "__main__":
    unittest.main()
