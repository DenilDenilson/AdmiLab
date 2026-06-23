from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures.review_factory import (
    all_review_text,
    as_reviewed_candidate,
    call_validate_review,
    candidate_record,
    write_review_taxonomy,
)


class ReviewValidationContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.taxonomy_path = write_review_taxonomy(self.tmp_path)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_approved_candidate_requires_valid_taxonomy_and_readable_image(self) -> None:
        candidate = as_reviewed_candidate(
            candidate_record(self.tmp_path),
            review_status="approved",
        )

        result = call_validate_review(candidate, self.taxonomy_path)

        self.assertTrue(result["ok"])
        self.assertEqual([], result["errors"])

    def test_approved_candidate_with_null_answer_is_allowed_but_visible(self) -> None:
        candidate = as_reviewed_candidate(
            candidate_record(self.tmp_path, correct_answer=None),
            review_status="approved",
        )

        result = call_validate_review(candidate, self.taxonomy_path)

        self.assertTrue(result["ok"])
        self.assertEqual([], result["errors"])
        self.assertIsNone(candidate["correct_answer"])
        self.assertIn("correct_answer", all_review_text(result))

    def test_approved_candidate_without_subtopic_is_allowed_when_core_fields_are_valid(self) -> None:
        candidate = as_reviewed_candidate(
            candidate_record(self.tmp_path, subtopic=None),
            review_status="approved",
            reviewed_by="mary",
        )

        result = call_validate_review(candidate, self.taxonomy_path)

        self.assertTrue(result["ok"], result)
        self.assertEqual([], result["errors"])

    def test_approved_candidate_with_unknown_subtopic_is_rejected(self) -> None:
        candidate = as_reviewed_candidate(
            candidate_record(self.tmp_path, subtopic="inecuaciones"),
            review_status="approved",
            reviewed_by="mary",
        )

        result = call_validate_review(candidate, self.taxonomy_path)

        self.assertFalse(result["ok"])
        self.assertGreaterEqual(len(result["errors"]), 1)
        self.assertIn("subtopic", all_review_text(result))

    def test_approved_candidate_outside_taxonomy_is_rejected(self) -> None:
        candidate = as_reviewed_candidate(
            candidate_record(
                self.tmp_path,
                course="historia",
                topic="virreinato",
                subtopic="reformas",
            ),
            review_status="approved",
        )

        result = call_validate_review(candidate, self.taxonomy_path)

        self.assertFalse(result["ok"])
        self.assertGreaterEqual(len(result["errors"]), 1)
        self.assertIn("taxonomy", all_review_text(result))
        self.assertIn("course", all_review_text(result))

    def test_approved_candidate_with_missing_image_is_rejected(self) -> None:
        candidate = as_reviewed_candidate(
            candidate_record(self.tmp_path, include_image=False),
            review_status="approved",
        )

        result = call_validate_review(candidate, self.taxonomy_path)

        self.assertFalse(result["ok"])
        self.assertGreaterEqual(len(result["errors"]), 1)
        self.assertIn("image", all_review_text(result))

    def test_approved_candidate_missing_required_fields_is_rejected(self) -> None:
        candidate = as_reviewed_candidate(
            candidate_record(
                self.tmp_path,
                course=None,
                topic=None,
                subtopic=None,
                difficulty=None,
            ),
            review_status="approved",
        )

        result = call_validate_review(candidate, self.taxonomy_path)

        self.assertFalse(result["ok"])
        self.assertGreaterEqual(len(result["errors"]), 1)
        self.assertIn("course", all_review_text(result))
        self.assertIn("difficulty", all_review_text(result))
        self.assertNotIn("subtopic is required to approve", all_review_text(result))

    def test_rejected_and_needs_fix_allow_incomplete_classification(self) -> None:
        for review_status in ["rejected", "needs_fix"]:
            with self.subTest(review_status=review_status):
                candidate = as_reviewed_candidate(
                    candidate_record(
                        self.tmp_path,
                        external_id=f"q-{review_status}",
                        course=None,
                        topic=None,
                        subtopic=None,
                        difficulty=None,
                    ),
                    review_status=review_status,
                    review_notes="No se puede aprobar todavia.",
                )

                result = call_validate_review(candidate, self.taxonomy_path)

                self.assertTrue(result["ok"])
                self.assertEqual([], result["errors"])

    def test_invalid_review_status_is_rejected(self) -> None:
        candidate = as_reviewed_candidate(
            candidate_record(self.tmp_path),
            review_status="auto_approved",
        )

        result = call_validate_review(candidate, self.taxonomy_path)

        self.assertFalse(result["ok"])
        self.assertGreaterEqual(len(result["errors"]), 1)
        self.assertIn("review_status", all_review_text(result))


if __name__ == "__main__":
    unittest.main()
