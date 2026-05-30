from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures.package_factory import (
    CORRUPT_IMAGE_BYTES,
    all_report_text,
    assert_no_approved_files,
    base_question,
    call_importer,
    load_candidates,
    report_to_dict,
    write_package,
    write_uni_taxonomy,
)


class ImageAndTaxonomyContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_corrupt_image_marks_question_invalid_without_candidate(self) -> None:
        zip_path = write_package(
            self.tmp_path,
            questions=[base_question()],
            images={"images/q001.png": CORRUPT_IMAGE_BYTES},
        )
        taxonomy_path = write_uni_taxonomy(self.tmp_path)

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=taxonomy_path)
        )

        self.assertEqual(1, report["summary"]["questions_total"])
        self.assertEqual(0, report["summary"]["questions_imported"])
        self.assertEqual(1, report["summary"]["questions_invalid"])
        self.assertGreaterEqual(report["summary"]["errors_total"], 1)
        self.assertEqual([], load_candidates(self.tmp_path))
        self.assertIn("image", all_report_text(report))
        assert_no_approved_files(self, self.tmp_path)

    def test_missing_taxonomy_file_warns_without_inventing_categories(self) -> None:
        zip_path = write_package(self.tmp_path)
        missing_taxonomy = self.tmp_path / "taxonomy" / "uni.yaml"

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=missing_taxonomy)
        )

        candidates = load_candidates(self.tmp_path)
        self.assertEqual(1, len(candidates))
        self.assertEqual("pending", candidates[0]["review_status"])
        self.assertGreaterEqual(report["summary"]["warnings_total"], 1)
        self.assertIn("taxonomy", all_report_text(report))
        assert_no_approved_files(self, self.tmp_path)

    def test_valid_taxonomy_classification_imports_without_classification_warning(self) -> None:
        zip_path = write_package(self.tmp_path)
        taxonomy_path = write_uni_taxonomy(self.tmp_path)

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=taxonomy_path)
        )

        self.assertEqual(1, report["summary"]["questions_imported"])
        self.assertEqual(0, report["summary"]["questions_invalid"])
        self.assertEqual(0, report["summary"]["warnings_total"])
        assert_no_approved_files(self, self.tmp_path)

    def test_unknown_taxonomy_classification_imports_with_warning_and_flag(self) -> None:
        unknown_question = base_question(
            course="Historia",
            topic="Virreinato",
            subtopic="Reformas",
        )
        zip_path = write_package(self.tmp_path, questions=[unknown_question])
        taxonomy_path = write_uni_taxonomy(self.tmp_path)

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=taxonomy_path)
        )

        candidates = load_candidates(self.tmp_path)
        self.assertEqual(1, len(candidates))
        self.assertEqual("pending", candidates[0]["review_status"])
        self.assertGreaterEqual(report["summary"]["warnings_total"], 1)
        self.assertIn("classification", all_report_text(report))
        self.assertTrue(
            any("classification" in flag for flag in candidates[0].get("flags", [])),
            candidates[0].get("flags", []),
        )
        assert_no_approved_files(self, self.tmp_path)


if __name__ == "__main__":
    unittest.main()
