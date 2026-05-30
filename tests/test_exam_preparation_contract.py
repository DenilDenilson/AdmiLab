from __future__ import annotations

import importlib
import unittest
from pathlib import Path


class ExamPreparationContractTests(unittest.TestCase):
    def test_exams_package_is_importable(self) -> None:
        exams = importlib.import_module("admilab.exams")

        self.assertEqual("admilab.exams", exams.__name__)

    def test_t001_package_does_not_export_generation_or_cli_api_yet(self) -> None:
        exams = importlib.import_module("admilab.exams")
        unexpected_exports = [
            "generate_exam",
            "generate_exam_pdf",
            "generate_pdf",
            "main",
        ]

        for export_name in unexpected_exports:
            with self.subTest(export_name=export_name):
                self.assertFalse(hasattr(exams, export_name))

    def test_requirements_declares_pymupdf_dependency(self) -> None:
        requirements_path = Path(__file__).resolve().parents[1] / "requirements.txt"
        requirement_lines = [
            line.partition("#")[0].strip()
            for line in requirements_path.read_text(encoding="utf-8").splitlines()
        ]

        self.assertTrue(
            any(line.lower().startswith("pymupdf") for line in requirement_lines),
            requirement_lines,
        )


if __name__ == "__main__":
    unittest.main()
