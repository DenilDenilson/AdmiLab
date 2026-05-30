from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import (
    TEST_IMPORT_ID,
    bank_db_path,
    data_dir,
    object_to_dict,
    reviewed_candidate,
    write_bank_image,
    write_bank_taxonomy,
    write_reviewed_candidates,
)


class BankIntegrationContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.taxonomy_path = write_bank_taxonomy(self.tmp_path)
        self.db_path = bank_db_path(self.tmp_path)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_reviewed_sync_to_bank_queries_idempotency_and_deactivation(self) -> None:
        q001_current = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/q001-current.png",
        )
        q001_original = write_bank_image(
            self.tmp_path,
            "data/candidates/test-import/images/q001-original.png",
        )
        q002_current = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/q002-current.png",
        )
        q002_original = write_bank_image(
            self.tmp_path,
            "data/candidates/test-import/images/q002-original.png",
        )
        q003_current = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/q003-current.png",
        )
        q003_original = write_bank_image(
            self.tmp_path,
            "data/candidates/test-import/images/q003-original.png",
        )
        reviewed_candidates = [
            reviewed_candidate(
                "q001",
                current_image_path=str(q001_current),
                image_path=str(q001_original),
                original_image_path=str(q001_original),
                source_name="UNI 2024-I",
                source_type="exam",
                question_year=2024,
                exam_period="2024-I",
                correct_answer="A",
                license_status="authorized",
                legal_notes="Autorizado para banco interno.",
            ),
            reviewed_candidate(
                "q002",
                review_status="rejected",
                question_number=2,
                current_image_path=str(q002_current),
                image_path=str(q002_original),
                original_image_path=str(q002_original),
                source_name="UNI rejected source",
                source_type="exam",
                correct_answer="B",
                license_status="authorized",
            ),
            reviewed_candidate(
                "q003",
                question_number=3,
                current_image_path=str(q003_current),
                image_path=str(q003_original),
                original_image_path=str(q003_original),
                source_name="UNI 2024-II",
                source_type="exam",
                question_year=2024,
                exam_period="2024-II",
                topic="geometria",
                subtopic="triangulos",
                difficulty="avanzado",
                correct_answer=None,
                license_status="needs_review",
                legal_notes="Revisar licencia antes de uso comercial.",
            ),
        ]
        write_reviewed_candidates(self.tmp_path, reviewed_candidates)
        original_candidates_snapshot = _snapshot_tree(
            data_dir(self.tmp_path) / "candidates"
        )
        original_reviewed_snapshot = _snapshot_tree(
            data_dir(self.tmp_path) / "reviewed"
        )

        from admilab.bank import list_bank_questions, sync_reviewed_import_to_bank

        first_report = object_to_dict(
            sync_reviewed_import_to_bank(
                import_id=TEST_IMPORT_ID,
                data_dir=data_dir(self.tmp_path),
                taxonomy_path=self.taxonomy_path,
                db_path=self.db_path,
            )
        )

        self.assertIn(first_report["status"], {"success", "partial"})
        self.assertEqual(3, first_report["summary"]["questions_seen"])
        self.assertEqual(2, first_report["summary"]["questions_imported"])
        self.assertEqual(1, first_report["summary"]["questions_skipped"])
        self.assertEqual(0, first_report["summary"]["questions_invalid"])
        self.assertEqual(
            original_candidates_snapshot,
            _snapshot_tree(data_dir(self.tmp_path) / "candidates"),
        )
        self.assertEqual(
            original_reviewed_snapshot,
            _snapshot_tree(data_dir(self.tmp_path) / "reviewed"),
        )

        rows = _question_rows(self.db_path)
        self.assertEqual(["q001", "q003"], _external_ids(rows))
        self.assertTrue(all(row["bank_status"] == "active" for row in rows))

        by_external_id = {row["external_id"]: row for row in rows}
        self.assertEqual("A", by_external_id["q001"]["correct_answer"])
        self.assertEqual(1, by_external_id["q001"]["has_correct_answer"])
        self.assertEqual("UNI 2024-I", by_external_id["q001"]["source_name"])
        self.assertEqual("exam", by_external_id["q001"]["source_type"])
        self.assertEqual("authorized", by_external_id["q001"]["license_status"])
        self.assertEqual("2024-I", by_external_id["q001"]["exam_period"])

        self.assertIsNone(by_external_id["q003"]["correct_answer"])
        self.assertEqual(0, by_external_id["q003"]["has_correct_answer"])
        self.assertEqual("UNI 2024-II", by_external_id["q003"]["source_name"])
        self.assertEqual("exam", by_external_id["q003"]["source_type"])
        self.assertEqual("needs_review", by_external_id["q003"]["license_status"])
        self.assertEqual("2024-II", by_external_id["q003"]["exam_period"])

        active_rows = list_bank_questions(db_path=self.db_path)
        self.assertEqual(["q001", "q003"], _external_ids(active_rows))
        self.assertEqual(
            ["q003"],
            _external_ids(
                list_bank_questions(
                    {
                        "source_name": "UNI 2024-II",
                        "source_type": "exam",
                        "exam_period": "2024-II",
                        "topic": "geometria",
                        "subtopic": "triangulos",
                        "difficulty": "avanzado",
                        "has_correct_answer": False,
                    },
                    db_path=self.db_path,
                )
            ),
        )

        sync_reviewed_import_to_bank(
            import_id=TEST_IMPORT_ID,
            data_dir=data_dir(self.tmp_path),
            taxonomy_path=self.taxonomy_path,
            db_path=self.db_path,
        )

        rows_after_second_sync = _question_rows(self.db_path)
        self.assertEqual(2, len(rows_after_second_sync))
        self.assertEqual(["q001", "q003"], _external_ids(rows_after_second_sync))
        self.assertEqual(
            original_candidates_snapshot,
            _snapshot_tree(data_dir(self.tmp_path) / "candidates"),
        )
        self.assertEqual(
            original_reviewed_snapshot,
            _snapshot_tree(data_dir(self.tmp_path) / "reviewed"),
        )

        q001_rejected = dict(reviewed_candidates[0])
        q001_rejected["review_status"] = "rejected"
        updated_reviewed_candidates = [
            q001_rejected,
            reviewed_candidates[1],
            reviewed_candidates[2],
        ]
        write_reviewed_candidates(self.tmp_path, updated_reviewed_candidates)
        reviewed_snapshot_before_deactivation = _snapshot_tree(
            data_dir(self.tmp_path) / "reviewed"
        )

        deactivation_report = object_to_dict(
            sync_reviewed_import_to_bank(
                import_id=TEST_IMPORT_ID,
                data_dir=data_dir(self.tmp_path),
                taxonomy_path=self.taxonomy_path,
                db_path=self.db_path,
            )
        )

        self.assertEqual(3, deactivation_report["summary"]["questions_seen"])
        self.assertEqual(1, deactivation_report["summary"]["questions_deactivated"])

        final_rows = _question_rows(self.db_path)
        self.assertEqual(2, len(final_rows))
        final_by_external_id = {row["external_id"]: row for row in final_rows}
        self.assertEqual("inactive", final_by_external_id["q001"]["bank_status"])
        self.assertEqual("active", final_by_external_id["q003"]["bank_status"])
        self.assertEqual(
            ["q003"],
            _external_ids(list_bank_questions(db_path=self.db_path)),
        )
        self.assertEqual(
            ["q003"],
            _external_ids(
                list_bank_questions(
                    {"has_correct_answer": False},
                    db_path=self.db_path,
                )
            ),
        )
        self.assertEqual(
            [],
            _external_ids(
                list_bank_questions(
                    {"source_name": "UNI 2024-I"},
                    db_path=self.db_path,
                )
            ),
        )
        self.assertEqual(
            original_candidates_snapshot,
            _snapshot_tree(data_dir(self.tmp_path) / "candidates"),
        )
        self.assertEqual(
            reviewed_snapshot_before_deactivation,
            _snapshot_tree(data_dir(self.tmp_path) / "reviewed"),
        )


def _question_rows(db_path: Path) -> list[dict[str, Any]]:
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT * FROM questions ORDER BY external_id"
        ).fetchall()
        return [dict(row) for row in rows]


def _external_ids(rows: list[dict[str, Any]]) -> list[str]:
    return [str(row["external_id"]) for row in rows]


def _snapshot_tree(root: Path) -> dict[str, bytes]:
    if not root.exists():
        return {}
    snapshot: dict[str, bytes] = {}
    for path in sorted(root.rglob("*")):
        if path.is_file():
            snapshot[path.relative_to(root).as_posix()] = path.read_bytes()
    return snapshot


if __name__ == "__main__":
    unittest.main()
