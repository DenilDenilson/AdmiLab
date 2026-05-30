from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import (
    TEST_IMPORT_ID,
    approved_images_dir,
    bank_db_path,
    data_dir,
    object_to_dict,
    reviewed_candidate,
    write_bank_image,
    write_bank_taxonomy,
    write_reviewed_candidates,
)


class BankImporterIdempotencyContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.taxonomy_path = write_bank_taxonomy(self.tmp_path)
        self.db_path = bank_db_path(self.tmp_path)
        self.image_path = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/q001.png",
        )

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_resync_same_approved_question_updates_existing_row_without_duplicates(self) -> None:
        first_candidate = reviewed_candidate(
            "q001",
            current_image_path=str(self.image_path),
            image_path=str(self.image_path),
            original_image_path=str(self.image_path),
            source_name="UNI original source",
            difficulty="intermedio",
            correct_answer="A",
            license_status="authorized",
        )
        write_reviewed_candidates(self.tmp_path, [first_candidate])

        from admilab.bank import sync_reviewed_import_to_bank

        first_report = object_to_dict(
            sync_reviewed_import_to_bank(
                import_id=TEST_IMPORT_ID,
                data_dir=data_dir(self.tmp_path),
                taxonomy_path=self.taxonomy_path,
                db_path=self.db_path,
            )
        )
        first_row = _single_question_row(self.db_path)
        first_created_at = first_row["created_at"]
        first_updated_at = first_row["updated_at"]
        first_synced_at = first_row["synced_at"]

        second_candidate = dict(first_candidate)
        second_candidate.update(
            {
                "source_name": "UNI updated source",
                "difficulty": "avanzado",
                "correct_answer": None,
            }
        )
        write_reviewed_candidates(self.tmp_path, [second_candidate])

        second_report = object_to_dict(
            sync_reviewed_import_to_bank(
                import_id=TEST_IMPORT_ID,
                data_dir=data_dir(self.tmp_path),
                taxonomy_path=self.taxonomy_path,
                db_path=self.db_path,
            )
        )

        self.assertEqual(1, first_report["summary"]["questions_imported"])
        self.assertEqual(1, second_report["summary"]["questions_seen"])
        self.assertEqual(0, second_report["summary"]["questions_imported"])
        self.assertEqual(1, second_report["summary"]["questions_updated"])
        result = second_report["question_results"][0]
        self.assertEqual("updated", result["result"])

        rows = _question_rows(self.db_path)
        self.assertEqual(1, len(rows))
        row = rows[0]
        self.assertEqual(f"{TEST_IMPORT_ID}:candidate-q001", row["bank_question_id"])
        self.assertEqual("UNI updated source", row["source_name"])
        self.assertEqual("avanzado", row["difficulty"])
        self.assertIsNone(row["correct_answer"])
        self.assertEqual(0, row["has_correct_answer"])
        self.assertEqual(first_created_at, row["created_at"])
        self.assertTrue(row["updated_at"])
        self.assertTrue(row["synced_at"])
        self.assertTrue(
            row["updated_at"] != first_updated_at
            or row["synced_at"] != first_synced_at,
            (first_updated_at, first_synced_at, row["updated_at"], row["synced_at"]),
        )
        self.assertTrue(Path(row["bank_image_path"]).is_file())

    def test_resync_non_approved_review_deactivates_existing_row_without_deleting_it(self) -> None:
        approved_candidate = reviewed_candidate(
            "q001",
            current_image_path=str(self.image_path),
            image_path=str(self.image_path),
            original_image_path=str(self.image_path),
            license_status="authorized",
        )
        write_reviewed_candidates(self.tmp_path, [approved_candidate])

        from admilab.bank import sync_reviewed_import_to_bank

        sync_reviewed_import_to_bank(
            import_id=TEST_IMPORT_ID,
            data_dir=data_dir(self.tmp_path),
            taxonomy_path=self.taxonomy_path,
            db_path=self.db_path,
        )
        first_row = _single_question_row(self.db_path)
        first_created_at = first_row["created_at"]
        first_bank_image_path = first_row["bank_image_path"]

        rejected_candidate = dict(approved_candidate)
        rejected_candidate["review_status"] = "rejected"
        write_reviewed_candidates(self.tmp_path, [rejected_candidate])

        report = object_to_dict(
            sync_reviewed_import_to_bank(
                import_id=TEST_IMPORT_ID,
                data_dir=data_dir(self.tmp_path),
                taxonomy_path=self.taxonomy_path,
                db_path=self.db_path,
            )
        )

        self.assertEqual(1, report["summary"]["questions_seen"])
        self.assertEqual(0, report["summary"]["questions_imported"])
        self.assertEqual(0, report["summary"]["questions_updated"])
        self.assertEqual(1, report["summary"]["questions_skipped"])
        self.assertEqual(1, report["summary"]["questions_deactivated"])
        results = {result["external_id"]: result for result in report["question_results"]}
        self.assertEqual("deactivated", results["q001"]["result"])

        rows = _question_rows(self.db_path)
        self.assertEqual(1, len(rows))
        row = rows[0]
        self.assertEqual("inactive", row["bank_status"])
        self.assertEqual("approved", row["review_status"])
        self.assertEqual(first_created_at, row["created_at"])
        self.assertEqual(first_bank_image_path, row["bank_image_path"])
        self.assertTrue(Path(row["bank_image_path"]).is_file())
        approved_copies = [path for path in approved_images_dir(self.tmp_path).iterdir() if path.is_file()]
        self.assertEqual(1, len(approved_copies))


def _question_rows(db_path: Path) -> list[dict[str, Any]]:
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.execute(
            "SELECT * FROM questions ORDER BY external_id"
        )
        return [dict(row) for row in cursor.fetchall()]


def _single_question_row(db_path: Path) -> dict[str, Any]:
    rows = _question_rows(db_path)
    if len(rows) != 1:
        raise AssertionError(f"Expected one question row, got {len(rows)}")
    return rows[0]


if __name__ == "__main__":
    unittest.main()
