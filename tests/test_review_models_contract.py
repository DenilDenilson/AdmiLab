from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures.review_factory import (
    REVIEWER_ALIAS,
    TEST_IMPORT_ID,
    as_reviewed_candidate,
    candidate_record,
    object_to_dict,
    sha256_hex,
)


class ReviewModelsContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.imported_candidate = candidate_record(self.tmp_path)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_reviewed_candidate_serializes_pending_review_without_human_decision(self) -> None:
        from admilab.review.review_models import VALID_REVIEW_STATUSES, ReviewedCandidate

        reviewed_data = as_reviewed_candidate(self.imported_candidate)
        reviewed_data.pop("validation_errors")
        reviewed_data.pop("validation_warnings")
        reviewed = object_to_dict(ReviewedCandidate(**reviewed_data))

        self.assertEqual(
            {"pending", "approved", "rejected", "needs_fix"},
            set(VALID_REVIEW_STATUSES),
        )
        for key in [
            "candidate_id",
            "import_id",
            "external_id",
            "course",
            "topic",
            "subtopic",
            "difficulty",
            "correct_answer",
            "image_path",
            "original_image_path",
            "current_image_path",
            "current_image_sha256",
            "review_status",
            "review_notes",
            "review_errors",
            "review_warnings",
            "reviewed_at",
            "reviewed_by",
        ]:
            self.assertIn(key, reviewed)

        self.assertEqual("pending", reviewed["review_status"])
        self.assertEqual(self.imported_candidate["image_path"], reviewed["image_path"])
        self.assertEqual(self.imported_candidate["image_path"], reviewed["original_image_path"])
        self.assertEqual(self.imported_candidate["image_path"], reviewed["current_image_path"])
        self.assertIsNone(reviewed["reviewed_at"])
        self.assertIsNone(reviewed["reviewed_by"])

    def test_image_replacement_event_serializes_traceability_fields(self) -> None:
        from admilab.review.review_models import ImageReplacementEvent

        new_image_path = self.tmp_path / "data" / "reviewed" / TEST_IMPORT_ID / "images" / "new.png"
        event = object_to_dict(
            ImageReplacementEvent(
                replaced_at="2026-05-30T12:30:00+00:00",
                replaced_by=REVIEWER_ALIAS,
                original_image_path=self.imported_candidate["image_path"],
                previous_image_path=self.imported_candidate["image_path"],
                new_image_path=str(new_image_path),
                new_image_sha256=sha256_hex(b"new image bytes"),
                replacement_reason="El recorte original estaba incompleto.",
            )
        )

        self.assertEqual(REVIEWER_ALIAS, event["replaced_by"])
        self.assertEqual(self.imported_candidate["image_path"], event["original_image_path"])
        self.assertEqual(self.imported_candidate["image_path"], event["previous_image_path"])
        self.assertEqual(str(new_image_path), event["new_image_path"])
        self.assertIn("recorte", event["replacement_reason"].lower())
        self.assertTrue(event["replaced_at"])

    def test_review_report_model_serializes_summary_and_status(self) -> None:
        from admilab.review.review_models import ReviewReport, ReviewSummary

        report = object_to_dict(
            ReviewReport(
                import_id=TEST_IMPORT_ID,
                started_at="2026-05-30T12:00:00+00:00",
                updated_at="2026-05-30T12:45:00+00:00",
                status="in_progress",
                summary=ReviewSummary(
                    questions_total=2,
                    questions_pending=1,
                    questions_approved=1,
                    questions_rejected=0,
                    questions_needs_fix=0,
                    questions_with_replaced_image=0,
                ),
                errors=[],
                warnings=[],
            )
        )

        self.assertEqual(TEST_IMPORT_ID, report["import_id"])
        self.assertEqual("in_progress", report["status"])
        self.assertEqual(2, report["summary"]["questions_total"])
        self.assertEqual(1, report["summary"]["questions_pending"])
        self.assertEqual(1, report["summary"]["questions_approved"])
        self.assertEqual([], report["errors"])
        self.assertEqual([], report["warnings"])


if __name__ == "__main__":
    unittest.main()
