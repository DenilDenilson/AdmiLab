from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures.package_factory import (
    all_report_text,
    assert_no_approved_files,
    base_question,
    call_importer,
    load_candidates,
    questions_payload,
    report_to_dict,
    write_package,
    write_uni_taxonomy,
)


class QuestionsSchemaContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.taxonomy_path = write_uni_taxonomy(self.tmp_path)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_missing_questions_json_is_package_error_without_candidates(self) -> None:
        zip_path = write_package(self.tmp_path, questions_json=None)

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=self.taxonomy_path)
        )

        self.assertEqual(0, report["summary"]["questions_imported"])
        self.assertGreaterEqual(report["summary"]["errors_total"], 1)
        self.assertEqual([], load_candidates(self.tmp_path))
        self.assertIn("questions.json", all_report_text(report))
        assert_no_approved_files(self, self.tmp_path)

    def test_invalid_questions_json_is_package_error_without_candidates(self) -> None:
        zip_path = write_package(self.tmp_path, questions_json="{not valid json")

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=self.taxonomy_path)
        )

        self.assertEqual(0, report["summary"]["questions_imported"])
        self.assertGreaterEqual(report["summary"]["errors_total"], 1)
        self.assertEqual([], load_candidates(self.tmp_path))
        self.assertIn("json", all_report_text(report))
        assert_no_approved_files(self, self.tmp_path)

    def test_questions_must_be_a_non_empty_list(self) -> None:
        payload = questions_payload(questions=[])
        zip_path = write_package(self.tmp_path, questions_json=payload)

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=self.taxonomy_path)
        )

        self.assertEqual(0, report["summary"]["questions_imported"])
        self.assertGreaterEqual(report["summary"]["errors_total"], 1)
        self.assertEqual([], load_candidates(self.tmp_path))
        self.assertIn("questions", all_report_text(report))
        assert_no_approved_files(self, self.tmp_path)

    def test_duplicate_external_id_does_not_create_duplicate_candidates(self) -> None:
        questions = [
            base_question("q001", "images/q001.png", question_number=1),
            base_question("q001", "images/q002.png", question_number=2),
        ]
        zip_path = write_package(self.tmp_path, questions=questions)

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=self.taxonomy_path)
        )

        candidates = load_candidates(self.tmp_path)
        external_ids = [candidate["external_id"] for candidate in candidates]
        self.assertEqual(len(set(external_ids)), len(external_ids))
        self.assertLess(report["summary"]["questions_imported"], 2)
        self.assertGreaterEqual(report["summary"]["errors_total"], 1)
        self.assertIn("external_id", all_report_text(report))
        assert_no_approved_files(self, self.tmp_path)

    def test_external_id_and_image_filename_are_required_per_question(self) -> None:
        missing_external_id = base_question()
        missing_external_id.pop("external_id")
        missing_image_filename = base_question("q002", "images/q002.png", question_number=2)
        missing_image_filename.pop("image_filename")
        zip_path = write_package(
            self.tmp_path,
            questions=[missing_external_id, missing_image_filename],
            images={},
        )

        report = report_to_dict(
            call_importer(zip_path, self.tmp_path, taxonomy_path=self.taxonomy_path)
        )

        self.assertEqual(0, report["summary"]["questions_imported"])
        self.assertEqual(2, report["summary"]["questions_invalid"])
        self.assertGreaterEqual(report["summary"]["errors_total"], 2)
        self.assertIn("external_id", all_report_text(report))
        self.assertIn("image_filename", all_report_text(report))
        assert_no_approved_files(self, self.tmp_path)


if __name__ == "__main__":
    unittest.main()
