from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures.review_factory import (
    CORRUPT_IMAGE_BYTES,
    REVIEWER_ALIAS,
    TEST_IMPORT_ID,
    TINY_PNG_BYTES,
    all_review_text,
    as_reviewed_candidate,
    assert_no_approved_files,
    call_build_review_report,
    call_load_reviewed_candidates,
    call_replace_candidate_image,
    call_save_reviewed_candidates,
    candidate_record,
    candidates_file,
    data_dir,
    load_json,
    review_images_dir,
    review_report_file,
    reviewed_candidates_file,
    sha256_hex,
    write_candidate_workspace,
    write_replacement_upload,
)


class ReviewReportContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_report_counts_statuses_and_replaced_images(self) -> None:
        approved = as_reviewed_candidate(
            candidate_record(self.tmp_path, external_id="q001"),
            review_status="approved",
            extra={"image_replacements": [{"new_image_path": "reviewed/q001.png"}]},
        )
        rejected = as_reviewed_candidate(
            candidate_record(self.tmp_path, external_id="q002"),
            review_status="rejected",
        )
        needs_fix = as_reviewed_candidate(
            candidate_record(self.tmp_path, external_id="q003"),
            review_status="needs_fix",
        )

        report = call_build_review_report([approved, rejected, needs_fix])

        self.assertEqual(TEST_IMPORT_ID, report["import_id"])
        self.assertEqual("completed", report["status"])
        self.assertEqual(3, report["summary"]["questions_total"])
        self.assertEqual(0, report["summary"]["questions_pending"])
        self.assertEqual(1, report["summary"]["questions_approved"])
        self.assertEqual(1, report["summary"]["questions_rejected"])
        self.assertEqual(1, report["summary"]["questions_needs_fix"])
        self.assertEqual(1, report["summary"]["questions_with_replaced_image"])

    def test_report_is_in_progress_when_any_candidate_is_pending(self) -> None:
        approved = as_reviewed_candidate(
            candidate_record(self.tmp_path, external_id="q001"),
            review_status="approved",
        )
        pending = as_reviewed_candidate(
            candidate_record(self.tmp_path, external_id="q002"),
            review_status="pending",
        )

        report = call_build_review_report([approved, pending])

        self.assertEqual("in_progress", report["status"])
        self.assertEqual(1, report["summary"]["questions_pending"])
        self.assertEqual(1, report["summary"]["questions_approved"])

    def test_report_is_not_started_without_reviewed_candidates(self) -> None:
        report = call_build_review_report([])

        self.assertEqual("not_started", report["status"])
        self.assertEqual(0, report["summary"]["questions_total"])
        self.assertEqual(0, report["summary"]["questions_pending"])
        self.assertEqual(0, report["summary"]["questions_approved"])


class ReviewStorageContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_save_writes_reviewed_artifacts_without_touching_candidates_or_approved(self) -> None:
        imported = [
            candidate_record(self.tmp_path, external_id="q001", question_number=1),
            candidate_record(self.tmp_path, external_id="q002", question_number=2),
            candidate_record(self.tmp_path, external_id="q003", question_number=3),
            candidate_record(self.tmp_path, external_id="q004", question_number=4),
        ]
        write_candidate_workspace(self.tmp_path, candidates=imported)
        original_candidates_json = candidates_file(self.tmp_path).read_text(encoding="utf-8")
        reviewed = [
            as_reviewed_candidate(imported[0], review_status="approved", reviewed_by=None),
            as_reviewed_candidate(
                imported[1],
                review_status="rejected",
                review_notes="Pregunta ilegible.",
                reviewed_by=None,
            ),
            as_reviewed_candidate(
                imported[2],
                review_status="needs_fix",
                review_notes="Reemplazar imagen.",
                reviewed_by=None,
            ),
            as_reviewed_candidate(imported[3], review_status="pending"),
        ]

        result = call_save_reviewed_candidates(
            reviewed,
            data_root=data_dir(self.tmp_path),
            reviewed_by=REVIEWER_ALIAS,
        )

        self.assertTrue(result["ok"])
        self.assertTrue(reviewed_candidates_file(self.tmp_path).exists())
        self.assertTrue(review_report_file(self.tmp_path).exists())
        self.assertEqual(
            original_candidates_json,
            candidates_file(self.tmp_path).read_text(encoding="utf-8"),
        )
        assert_no_approved_files(self, self.tmp_path)

        persisted = load_json(reviewed_candidates_file(self.tmp_path))
        self.assertEqual(4, len(persisted))
        by_external_id = {item["external_id"]: item for item in persisted}
        self.assertEqual("approved", by_external_id["q001"]["review_status"])
        self.assertTrue(by_external_id["q001"]["reviewed_at"])
        self.assertEqual(REVIEWER_ALIAS, by_external_id["q001"]["reviewed_by"])
        self.assertIsNone(by_external_id["q004"]["reviewed_at"])

        report = load_json(review_report_file(self.tmp_path))
        self.assertEqual("in_progress", report["status"])
        self.assertEqual(4, report["summary"]["questions_total"])
        self.assertEqual(1, report["summary"]["questions_pending"])
        self.assertEqual(1, report["summary"]["questions_approved"])
        self.assertEqual(1, report["summary"]["questions_rejected"])
        self.assertEqual(1, report["summary"]["questions_needs_fix"])

    def test_load_reviewed_candidates_reads_persisted_review_state(self) -> None:
        imported = candidate_record(self.tmp_path)
        reviewed = [
            as_reviewed_candidate(
                imported,
                review_status="needs_fix",
                review_notes="Falta razon de reemplazo.",
            )
        ]
        call_save_reviewed_candidates(
            reviewed,
            data_root=data_dir(self.tmp_path),
            reviewed_by=REVIEWER_ALIAS,
        )

        loaded = call_load_reviewed_candidates(data_root=data_dir(self.tmp_path))

        self.assertEqual(1, len(loaded))
        self.assertEqual("needs_fix", loaded[0]["review_status"])
        self.assertEqual("Falta razon de reemplazo.", loaded[0]["review_notes"])


class ImageReplacementContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.imported = candidate_record(self.tmp_path)
        self.reviewed = as_reviewed_candidate(self.imported)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_valid_replacement_copies_image_and_records_traceability(self) -> None:
        replacement_path = write_replacement_upload(
            self.tmp_path,
            filename="fixed crop.png",
            contents=TINY_PNG_BYTES,
        )

        result = call_replace_candidate_image(
            self.reviewed,
            replacement_path,
            data_root=data_dir(self.tmp_path),
            replacement_reason="El recorte original no incluia alternativas.",
            replaced_by=REVIEWER_ALIAS,
        )

        self.assertTrue(result["ok"])
        updated = result["candidate"]
        new_image_path = Path(updated["current_image_path"])
        self.assertTrue(new_image_path.exists())
        self.assertTrue(str(new_image_path).startswith(str(review_images_dir(self.tmp_path))))
        self.assertEqual(sha256_hex(TINY_PNG_BYTES), updated["current_image_sha256"])
        self.assertTrue(Path(self.imported["image_path"]).exists())

        event = updated["image_replacements"][-1]
        self.assertEqual(REVIEWER_ALIAS, event["replaced_by"])
        self.assertEqual(self.imported["image_path"], event["original_image_path"])
        self.assertEqual(self.imported["image_path"], event["previous_image_path"])
        self.assertEqual(str(new_image_path), event["new_image_path"])
        self.assertIn("alternativas", event["replacement_reason"])
        self.assertTrue(event["replaced_at"])

    def test_invalid_replacement_is_rejected_without_changing_current_image(self) -> None:
        replacement_path = write_replacement_upload(
            self.tmp_path,
            filename="not-image.png",
            contents=CORRUPT_IMAGE_BYTES,
        )

        result = call_replace_candidate_image(
            self.reviewed,
            replacement_path,
            data_root=data_dir(self.tmp_path),
            replacement_reason="Intento invalido.",
            replaced_by=REVIEWER_ALIAS,
        )

        self.assertFalse(result["ok"])
        self.assertIn("image", all_review_text(result))
        self.assertEqual(self.imported["image_path"], result["candidate"]["current_image_path"])
        if review_images_dir(self.tmp_path).exists():
            self.assertEqual([], list(review_images_dir(self.tmp_path).iterdir()))


if __name__ == "__main__":
    unittest.main()
