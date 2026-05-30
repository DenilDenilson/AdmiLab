from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import all_bank_text, object_to_dict
from tests.fixtures.package_factory import CORRUPT_IMAGE_BYTES, TINY_PNG_BYTES


class ExamImageValidatorContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_exams_exports_selected_image_validator_api(self) -> None:
        import admilab.exams as exams

        self.assertTrue(hasattr(exams, "validate_selected_question_images"))

    def test_valid_png_image_returns_ok(self) -> None:
        image_path = _write_image(self.tmp_path, "approved/q001.png", TINY_PNG_BYTES)

        result = _validate_images(self, [_selected_question(image_path)])

        self.assertTrue(result["ok"], result)
        self.assertEqual([], result["errors"])
        self.assert_no_exam_pdf_created()

    def test_missing_bank_image_path_returns_clear_error(self) -> None:
        question = _selected_question(None)

        result = _validate_images(self, [question])

        self.assertFalse(result["ok"], result)
        self.assertIn("bank_image_path", all_bank_text(result["errors"]))
        self.assert_no_exam_pdf_created()

    def test_nonexistent_image_path_returns_clear_error(self) -> None:
        missing_path = self.tmp_path / "approved" / "missing.png"

        result = _validate_images(self, [_selected_question(missing_path)])

        self.assertFalse(result["ok"], result)
        error_text = all_bank_text(result["errors"])
        self.assertIn("bank_image_path", error_text)
        self.assertTrue("missing" in error_text or "not_found" in error_text)
        self.assert_no_exam_pdf_created()

    def test_corrupt_image_returns_clear_error(self) -> None:
        image_path = _write_image(
            self.tmp_path,
            "approved/corrupt.png",
            CORRUPT_IMAGE_BYTES,
        )

        result = _validate_images(self, [_selected_question(image_path)])

        self.assertFalse(result["ok"], result)
        error_text = all_bank_text(result["errors"])
        self.assertIn("bank_image_path", error_text)
        self.assertTrue("invalid" in error_text or "open" in error_text)
        self.assert_no_exam_pdf_created()

    def assert_no_exam_pdf_created(self) -> None:
        self.assertEqual([], list(self.tmp_path.rglob("exam.pdf")))


def _validate_images(
    test_case: unittest.TestCase,
    selected_questions: list[Any],
) -> dict[str, Any]:
    import admilab.exams as exams

    validator = getattr(exams, "validate_selected_question_images", None)
    if validator is None:
        test_case.skipTest(
            "Expected admilab.exams.validate_selected_question_images"
        )
    return object_to_dict(validator(selected_questions))


def _selected_question(image_path: Path | None) -> Any:
    from admilab.exams import SelectedQuestion

    return SelectedQuestion(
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
        bank_image_path=str(image_path) if image_path is not None else None,
        image_sha256="sha-q001",
    )


def _write_image(tmp_path: Path, relative_path: str, contents: bytes) -> Path:
    path = tmp_path / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(contents)
    return path


if __name__ == "__main__":
    unittest.main()
