from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures.package_factory import (
    TEST_IMPORT_ID,
    assert_no_approved_files,
    call_importer,
    load_json,
    report_file,
    report_to_dict,
    write_package,
    write_uni_taxonomy,
)


class ReportAndStorageContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_report_json_contains_required_summary_and_question_result_fields(self) -> None:
        zip_path = write_package(
            self.tmp_path,
            extra_files={"source.pdf": b"%PDF-1.4\n", "notes.md": "Notas internas."},
        )
        taxonomy_path = write_uni_taxonomy(self.tmp_path)

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=taxonomy_path)
        )
        persisted_report = load_json(report_file(self.tmp_path))

        self.assertEqual(report, persisted_report)
        for key in [
            "import_id",
            "started_at",
            "finished_at",
            "package_filename",
            "package_sha256",
            "status",
            "summary",
            "package_errors",
            "package_warnings",
            "question_results",
        ]:
            self.assertIn(key, persisted_report)

        for key in [
            "questions_total",
            "questions_imported",
            "questions_invalid",
            "errors_total",
            "warnings_total",
        ]:
            self.assertIn(key, persisted_report["summary"])

        self.assertEqual(1, len(persisted_report["question_results"]))
        result = persisted_report["question_results"][0]
        for key in [
            "external_id",
            "question_number",
            "image_filename",
            "status",
            "candidate_id",
            "errors",
            "warnings",
        ]:
            self.assertIn(key, result)

    def test_import_storage_layout_keeps_package_extracted_files_and_candidates_separate(self) -> None:
        zip_path = write_package(
            self.tmp_path,
            extra_files={"source.pdf": b"%PDF-1.4\n", "notes.md": "Notas internas."},
        )
        taxonomy_path = write_uni_taxonomy(self.tmp_path)

        call_importer(zip_path, self.tmp_path, taxonomy_path=taxonomy_path)

        data_dir = self.tmp_path / "data"
        extracted_dir = data_dir / "imports" / "extracted" / TEST_IMPORT_ID
        candidates_dir = data_dir / "candidates" / TEST_IMPORT_ID

        self.assertTrue((data_dir / "imports" / "packages" / f"{TEST_IMPORT_ID}.zip").exists())
        self.assertTrue((extracted_dir / "questions.json").exists())
        self.assertTrue((extracted_dir / "import_report.json").exists())
        self.assertTrue((extracted_dir / "source.pdf").exists())
        self.assertTrue((extracted_dir / "notes.md").exists())
        self.assertTrue((candidates_dir / "candidates.json").exists())
        self.assertTrue((candidates_dir / "images").is_dir())
        assert_no_approved_files(self, self.tmp_path)


if __name__ == "__main__":
    unittest.main()
