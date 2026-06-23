from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures.package_factory import (
    TINY_PNG_BYTES,
    all_report_text,
    assert_no_approved_files,
    base_question,
    call_importer,
    load_candidates,
    report_to_dict,
    write_package,
    write_uni_taxonomy,
)


class ZipSafetyContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.taxonomy_path = write_uni_taxonomy(self.tmp_path)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_dangerous_zip_members_are_rejected_without_extracting_candidates(self) -> None:
        question = base_question("q001", "images/q001.png")
        zip_path = write_package(
            self.tmp_path,
            questions=[question],
            images={"images/q001.png": TINY_PNG_BYTES},
            extra_files={
                "../secret.png": b"outside",
                "/tmp/admilab-secret.png": b"absolute",
                "images/../../escape.png": b"normalized outside",
            },
        )

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=self.taxonomy_path)
        )

        self.assertEqual(0, report["summary"]["questions_imported"])
        self.assertGreaterEqual(report["summary"]["errors_total"], 1)
        self.assertEqual([], load_candidates(self.tmp_path))
        report_text = all_report_text(report)
        self.assertIn("../secret.png", report_text)
        self.assertIn("/tmp/admilab-secret.png", report_text)
        self.assertIn("images/../../escape.png", report_text)
        self.assertFalse((self.tmp_path / "secret.png").exists())
        self.assertFalse((self.tmp_path / "escape.png").exists())
        assert_no_approved_files(self, self.tmp_path)

    def test_backslash_zip_member_is_rejected_as_suspicious_path(self) -> None:
        zip_path = write_package(
            self.tmp_path,
            extra_files={"images\\q002.png": TINY_PNG_BYTES},
        )

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=self.taxonomy_path)
        )

        self.assertEqual(0, report["summary"]["questions_imported"])
        self.assertGreaterEqual(report["summary"]["errors_total"], 1)
        self.assertEqual([], load_candidates(self.tmp_path))
        self.assertIn("images\\\\q002.png", all_report_text(report))
        assert_no_approved_files(self, self.tmp_path)


if __name__ == "__main__":
    unittest.main()
