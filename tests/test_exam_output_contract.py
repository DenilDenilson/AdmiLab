from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import all_bank_text, object_to_dict


class ExamOutputContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.output_dir = self.tmp_path / "generated"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_exams_exports_output_preparation_api(self) -> None:
        import admilab.exams as exams

        self.assertTrue(hasattr(exams, "prepare_exam_output"))

    def test_prepare_output_generates_id_paths_and_folder_without_files(self) -> None:
        result = _prepare_output(self, output_dir=self.output_dir)

        self.assertTrue(result["ok"], result)
        self.assertTrue(str(result["generation_id"]).startswith("exam_"))
        generation_dir = Path(str(result["generation_dir"]))
        self.assertEqual(self.output_dir, Path(str(result["output_dir"])))
        self.assertEqual(self.output_dir / result["generation_id"], generation_dir)
        self.assertTrue(generation_dir.is_dir())
        self.assertEqual(generation_dir / "exam.pdf", Path(str(result["output_pdf_path"])))
        self.assertEqual(generation_dir / "manifest.json", Path(str(result["manifest_path"])))
        self.assertFalse(Path(str(result["output_pdf_path"])).exists())
        self.assertFalse(Path(str(result["manifest_path"])).exists())

    def test_two_generated_outputs_do_not_collide(self) -> None:
        first = _prepare_output(self, output_dir=self.output_dir)
        second = _prepare_output(self, output_dir=self.output_dir)

        self.assertTrue(first["ok"], first)
        self.assertTrue(second["ok"], second)
        self.assertNotEqual(first["generation_id"], second["generation_id"])
        self.assertNotEqual(first["generation_dir"], second["generation_dir"])
        self.assertTrue(Path(str(first["generation_dir"])).is_dir())
        self.assertTrue(Path(str(second["generation_dir"])).is_dir())

    def test_explicit_existing_generation_id_returns_error_without_overwrite(self) -> None:
        generation_id = "exam_existing_id"
        existing_dir = self.output_dir / generation_id
        existing_dir.mkdir(parents=True)
        sentinel = existing_dir / "sentinel.txt"
        sentinel.write_text("keep me", encoding="utf-8")

        result = _prepare_output(
            self,
            output_dir=self.output_dir,
            generation_id=generation_id,
        )

        self.assertFalse(result["ok"], result)
        self.assertEqual(generation_id, result["generation_id"])
        self.assertIn("exists", all_bank_text(result["errors"]))
        self.assertEqual("keep me", sentinel.read_text(encoding="utf-8"))
        self.assertFalse((existing_dir / "exam.pdf").exists())
        self.assertFalse((existing_dir / "manifest.json").exists())


def _prepare_output(
    test_case: unittest.TestCase,
    *,
    output_dir: Path,
    generation_id: str | None = None,
) -> dict[str, Any]:
    import admilab.exams as exams

    prepare_output = getattr(exams, "prepare_exam_output", None)
    if prepare_output is None:
        test_case.skipTest("Expected admilab.exams.prepare_exam_output")
    return object_to_dict(
        prepare_output(output_dir=output_dir, generation_id=generation_id)
    )


if __name__ == "__main__":
    unittest.main()
