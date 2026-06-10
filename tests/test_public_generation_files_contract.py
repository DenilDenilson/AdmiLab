from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path


class PublicGenerationFilesContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.generated_dir = self.tmp_path / "generated"
        self.generation_id = "exam_20260609T120000Z_files"
        self.generation_dir = self.generated_dir / self.generation_id
        self.generation_dir.mkdir(parents=True)
        self.main_pdf_path = self.generation_dir / "AdmiLab_UNI.pdf"
        self.answer_key_pdf_path = self.generation_dir / "AdmiLab_UNI_Clave.pdf"
        self.main_pdf_path.write_bytes(b"%PDF-1.7\n")
        self.answer_key_pdf_path.write_bytes(b"%PDF-1.7\n")
        self._write_manifest(
            {
                "generation_id": self.generation_id,
                "main_pdf_path": str(self.main_pdf_path),
                "answer_key_pdf_path": str(self.answer_key_pdf_path),
            }
        )

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_resolves_registered_main_and_answer_key_files(self) -> None:
        from admilab.public_generations import resolve_generated_file

        self.assertEqual(
            self.main_pdf_path.resolve(),
            resolve_generated_file(
                self.generation_id,
                file_kind="main",
                generated_dir=self.generated_dir,
            ),
        )
        self.assertEqual(
            self.answer_key_pdf_path.resolve(),
            resolve_generated_file(
                self.generation_id,
                file_kind="answer-key",
                generated_dir=self.generated_dir,
            ),
        )

    def test_rejects_path_traversal_generation_id(self) -> None:
        from admilab.public_generations import resolve_generated_file

        with self.assertRaises(ValueError):
            resolve_generated_file(
                "../secret",
                file_kind="main",
                generated_dir=self.generated_dir,
            )

    def test_rejects_registered_file_outside_generated_dir(self) -> None:
        from admilab.public_generations import resolve_generated_file

        outside = self.tmp_path / "outside.pdf"
        outside.write_bytes(b"%PDF-1.7\n")
        self._write_manifest(
            {
                "generation_id": self.generation_id,
                "main_pdf_path": str(outside),
                "answer_key_pdf_path": str(self.answer_key_pdf_path),
            }
        )

        with self.assertRaises(ValueError):
            resolve_generated_file(
                self.generation_id,
                file_kind="main",
                generated_dir=self.generated_dir,
            )

    def test_rejects_missing_registered_file(self) -> None:
        from admilab.public_generations import resolve_generated_file

        self.answer_key_pdf_path.unlink()

        with self.assertRaises(FileNotFoundError):
            resolve_generated_file(
                self.generation_id,
                file_kind="answer-key",
                generated_dir=self.generated_dir,
            )

    def _write_manifest(self, payload: dict[str, object]) -> None:
        (self.generation_dir / "manifest.json").write_text(
            json.dumps(payload, ensure_ascii=True, indent=2),
            encoding="utf-8",
        )
