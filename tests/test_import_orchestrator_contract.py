from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures.package_factory import (
    TEST_IMPORT_ID,
    TINY_PNG_BYTES,
    assert_no_approved_files,
    base_question,
    call_importer,
    candidates_file,
    load_candidates,
    load_json,
    report_file,
    report_to_dict,
    sha256_hex,
    write_package,
    write_uni_taxonomy,
)


class ImportOrchestratorContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_valid_package_imports_two_pending_candidates_and_report_json(self) -> None:
        questions = [
            base_question("q001", "images/q001.png", question_number=1),
            base_question("q002", "images/q002.png", question_number=2),
        ]
        zip_path = write_package(self.tmp_path, questions=questions)
        taxonomy_path = write_uni_taxonomy(self.tmp_path)

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=taxonomy_path)
        )

        self.assertEqual(TEST_IMPORT_ID, report["import_id"])
        self.assertEqual(2, report["summary"]["questions_total"])
        self.assertEqual(2, report["summary"]["questions_imported"])
        self.assertEqual(0, report["summary"]["questions_invalid"])
        self.assertEqual(0, report["summary"]["errors_total"])

        candidates = load_candidates(self.tmp_path)
        self.assertEqual(2, len(candidates))
        self.assertTrue(all(candidate["review_status"] == "pending" for candidate in candidates))

        expected_hash = sha256_hex(TINY_PNG_BYTES)
        self.assertTrue(all(candidate["image_sha256"] == expected_hash for candidate in candidates))
        copied_images = list(
            (self.tmp_path / "data" / "candidates" / TEST_IMPORT_ID / "images").glob(
                f"{expected_hash}_*"
            )
        )
        self.assertEqual(2, len(copied_images))

        self.assertTrue(
            (self.tmp_path / "data" / "imports" / "packages" / f"{TEST_IMPORT_ID}.zip").exists()
        )
        self.assertTrue(candidates_file(self.tmp_path).exists())
        self.assertTrue(report_file(self.tmp_path).exists())
        self.assertEqual(report["summary"], load_json(report_file(self.tmp_path))["summary"])
        assert_no_approved_files(self, self.tmp_path)

    def test_input_review_status_approved_is_forced_to_pending_with_warning(self) -> None:
        question = base_question(review_status="approved")
        zip_path = write_package(self.tmp_path, questions=[question])
        taxonomy_path = write_uni_taxonomy(self.tmp_path)

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=taxonomy_path)
        )

        candidates = load_candidates(self.tmp_path)
        self.assertEqual(1, len(candidates))
        self.assertEqual("pending", candidates[0]["review_status"])
        self.assertGreaterEqual(report["summary"]["warnings_total"], 1)
        self.assertIn("review_status", str(report).lower())
        self.assertIn("approved", str(report).lower())
        assert_no_approved_files(self, self.tmp_path)

    def test_invalid_question_does_not_destroy_valid_question(self) -> None:
        valid_question = base_question("q001", "images/q001.png", question_number=1)
        missing_image_question = base_question("q002", "images/missing.png", question_number=2)
        zip_path = write_package(
            self.tmp_path,
            questions=[valid_question, missing_image_question],
            images={"images/q001.png": TINY_PNG_BYTES},
        )
        taxonomy_path = write_uni_taxonomy(self.tmp_path)

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=taxonomy_path)
        )

        self.assertEqual(2, report["summary"]["questions_total"])
        self.assertEqual(1, report["summary"]["questions_imported"])
        self.assertEqual(1, report["summary"]["questions_invalid"])

        candidates = load_candidates(self.tmp_path)
        self.assertEqual(["q001"], [candidate["external_id"] for candidate in candidates])

        results_by_external_id = {
            result["external_id"]: result for result in report["question_results"]
        }
        self.assertEqual("imported", results_by_external_id["q001"]["status"])
        self.assertEqual("invalid", results_by_external_id["q002"]["status"])
        self.assertIn("image", str(results_by_external_id["q002"]).lower())
        assert_no_approved_files(self, self.tmp_path)


if __name__ == "__main__":
    unittest.main()
