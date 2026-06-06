from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import (
    TEST_IMPORT_ID,
    all_bank_text,
    approved_images_dir,
    bank_db_path,
    data_dir,
    object_to_dict,
    reviewed_candidate,
    reviewed_candidates_file,
    write_bank_image,
    write_bank_taxonomy,
    write_reviewed_candidates,
)


class BankImporterInitialSyncContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.taxonomy_path = write_bank_taxonomy(self.tmp_path)
        self.db_path = bank_db_path(self.tmp_path)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_bank_exports_initial_sync_api(self) -> None:
        import admilab.bank as bank

        self.assertTrue(hasattr(bank, "sync_reviewed_import_to_bank"))

    def test_initial_sync_imports_two_valid_approved_questions_as_active_rows(self) -> None:
        q001_current = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/q001 current.png",
        )
        q001_original = write_bank_image(
            self.tmp_path,
            "data/candidates/test-import/images/q001 original.png",
        )
        q002_current = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/q002 current.png",
        )
        q002_original = write_bank_image(
            self.tmp_path,
            "data/candidates/test-import/images/q002 original.png",
        )
        reviewed_candidates = [
            reviewed_candidate(
                "q001",
                current_image_path=str(q001_current),
                image_path=str(q001_original),
                original_image_path=str(q001_original),
                source_name="UNI 2024-I",
                source_type="exam",
                source_path="data/raw/uni-2024-i.pdf",
                source_url="https://example.test/uni-2024-i",
                institution="UNI",
                correct_answer="A",
                license_status="authorized",
                legal_notes="Autorizado para pruebas internas.",
                statement="Texto auxiliar 1.",
                alternatives=["A", "B", "C", "D", "E"],
                solution="Solucion auxiliar 1.",
            ),
            reviewed_candidate(
                "q002",
                question_number=2,
                current_image_path=str(q002_current),
                image_path=str(q002_original),
                original_image_path=str(q002_original),
                correct_answer=None,
                license_status="unknown",
                statement="Texto auxiliar 2.",
                alternatives=["A", "B", "C", "D", "E"],
                solution="Solucion auxiliar 2.",
            ),
        ]
        reviewed_path = write_reviewed_candidates(self.tmp_path, reviewed_candidates)
        original_review_json = reviewed_path.read_text(encoding="utf-8")
        original_image_bytes = {
            q001_current: q001_current.read_bytes(),
            q001_original: q001_original.read_bytes(),
            q002_current: q002_current.read_bytes(),
            q002_original: q002_original.read_bytes(),
        }

        from admilab.bank import sync_reviewed_import_to_bank

        report = object_to_dict(
            sync_reviewed_import_to_bank(
                import_id=TEST_IMPORT_ID,
                data_dir=data_dir(self.tmp_path),
                taxonomy_path=self.taxonomy_path,
                db_path=self.db_path,
            )
        )

        self.assertIn(report["status"], {"success", "partial"})
        self.assertEqual(2, report["summary"]["questions_seen"])
        self.assertEqual(2, report["summary"]["questions_imported"])
        self.assertEqual(0, report["summary"]["questions_skipped"])
        self.assertEqual(0, report["summary"]["questions_invalid"])
        self.assertTrue(self.db_path.is_file())

        rows = _question_rows(self.db_path)
        self.assertEqual(2, len(rows))
        by_external_id = {row["external_id"]: row for row in rows}

        q001 = by_external_id["q001"]
        self.assertEqual(f"{TEST_IMPORT_ID}:candidate-q001", q001["bank_question_id"])
        self.assertEqual("active", q001["bank_status"])
        self.assertEqual("approved", q001["review_status"])
        self.assertEqual(1, q001["has_correct_answer"])
        self.assertEqual("A", q001["correct_answer"])
        self.assertEqual("UNI 2024-I", q001["source_name"])
        self.assertEqual("exam", q001["source_type"])
        self.assertEqual("data/raw/uni-2024-i.pdf", q001["source_path"])
        self.assertEqual("https://example.test/uni-2024-i", q001["source_url"])
        self.assertEqual("UNI", q001["institution"])
        self.assertEqual("UNI", q001["university"])
        self.assertEqual("matematica", q001["course"])
        self.assertEqual("algebra", q001["topic"])
        self.assertEqual("ecuaciones", q001["subtopic"])
        self.assertEqual("intermedio", q001["difficulty"])
        self.assertEqual("2026-05-30T12:00:00+00:00", q001["reviewed_at"])
        self.assertEqual("mary", q001["reviewed_by"])
        self.assertEqual("authorized", q001["license_status"])
        self.assertEqual("Autorizado para pruebas internas.", q001["legal_notes"])
        self.assertEqual(str(q001_original), q001["original_image_path"])
        self.assertEqual(str(q001_current), q001["review_current_image_path"])
        self.assertTrue(Path(q001["bank_image_path"]).is_file())
        self.assertTrue(str(q001["bank_image_path"]).startswith(str(approved_images_dir(self.tmp_path))))

        q002 = by_external_id["q002"]
        self.assertEqual(f"{TEST_IMPORT_ID}:candidate-q002", q002["bank_question_id"])
        self.assertEqual(0, q002["has_correct_answer"])
        self.assertIsNone(q002["correct_answer"])
        self.assertEqual("unknown", q002["license_status"])
        self.assertTrue(Path(q002["bank_image_path"]).is_file())

        approved_copies = [path for path in approved_images_dir(self.tmp_path).iterdir() if path.is_file()]
        self.assertEqual(2, len(approved_copies))
        self.assertTrue(all(path.name.endswith(".png") for path in approved_copies))
        self.assertEqual(original_review_json, reviewed_path.read_text(encoding="utf-8"))
        for image_path, image_bytes in original_image_bytes.items():
            self.assertEqual(image_bytes, image_path.read_bytes())

    def test_initial_sync_skips_non_approved_and_rejects_invalid_approved_candidates(self) -> None:
        valid_image = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/valid.png",
        )
        missing_image = self.tmp_path / "data/reviewed/test-import/images/missing.png"
        reviewed_candidates = [
            reviewed_candidate(
                "q001",
                current_image_path=str(valid_image),
                image_path=str(valid_image),
                original_image_path=str(valid_image),
                license_status="authorized",
            ),
            reviewed_candidate("q002", review_status="pending"),
            reviewed_candidate(
                "q003",
                current_image_path=str(valid_image),
                image_path=str(valid_image),
                original_image_path=str(valid_image),
                topic="trigonometria",
                license_status="authorized",
            ),
            reviewed_candidate(
                "q004",
                current_image_path=str(missing_image),
                image_path=str(missing_image),
                original_image_path=str(missing_image),
                license_status="authorized",
            ),
        ]
        reviewed_path = write_reviewed_candidates(self.tmp_path, reviewed_candidates)
        original_review_json = reviewed_path.read_text(encoding="utf-8")
        original_valid_image_bytes = valid_image.read_bytes()

        from admilab.bank import sync_reviewed_import_to_bank

        report = object_to_dict(
            sync_reviewed_import_to_bank(
                import_id=TEST_IMPORT_ID,
                data_dir=data_dir(self.tmp_path),
                taxonomy_path=self.taxonomy_path,
                db_path=self.db_path,
            )
        )

        self.assertEqual(4, report["summary"]["questions_seen"])
        self.assertEqual(1, report["summary"]["questions_imported"])
        self.assertEqual(1, report["summary"]["questions_skipped"])
        self.assertEqual(2, report["summary"]["questions_invalid"])
        self.assertGreaterEqual(report["summary"]["errors_total"], 2)

        results_by_external_id = {
            result["external_id"]: result for result in report["question_results"]
        }
        self.assertEqual("imported", results_by_external_id["q001"]["result"])
        self.assertEqual("skipped", results_by_external_id["q002"]["result"])
        self.assertEqual("invalid", results_by_external_id["q003"]["result"])
        self.assertEqual("invalid", results_by_external_id["q004"]["result"])
        self.assertIn("taxonomy", all_bank_text(results_by_external_id["q003"]))
        self.assertIn("image", all_bank_text(results_by_external_id["q004"]))

        rows = _question_rows(self.db_path)
        self.assertEqual(["q001"], [row["external_id"] for row in rows])
        self.assertEqual("active", rows[0]["bank_status"])
        approved_copies = [path for path in approved_images_dir(self.tmp_path).iterdir() if path.is_file()]
        self.assertEqual(1, len(approved_copies))
        self.assertEqual(original_review_json, reviewed_path.read_text(encoding="utf-8"))
        self.assertEqual(original_valid_image_bytes, valid_image.read_bytes())

    def test_initial_sync_imports_active_question_with_null_subtopic(self) -> None:
        valid_image = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/q001.png",
        )
        reviewed_candidates = [
            reviewed_candidate(
                "q001",
                current_image_path=str(valid_image),
                image_path=str(valid_image),
                original_image_path=str(valid_image),
                subtopic=None,
                license_status="authorized",
            )
        ]
        write_reviewed_candidates(self.tmp_path, reviewed_candidates)

        from admilab.bank import sync_reviewed_import_to_bank

        report = object_to_dict(
            sync_reviewed_import_to_bank(
                import_id=TEST_IMPORT_ID,
                data_dir=data_dir(self.tmp_path),
                taxonomy_path=self.taxonomy_path,
                db_path=self.db_path,
            )
        )

        self.assertIn(report["status"], {"success", "partial"})
        self.assertEqual(1, report["summary"]["questions_imported"])
        self.assertEqual(0, report["summary"]["questions_invalid"])

        rows = _question_rows(self.db_path)
        self.assertEqual(1, len(rows))
        self.assertEqual("active", rows[0]["bank_status"])
        self.assertIsNone(rows[0]["subtopic"])


def _question_rows(db_path: Path) -> list[dict[str, Any]]:
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        cursor = connection.execute(
            "SELECT * FROM questions ORDER BY external_id"
        )
        return [dict(row) for row in cursor.fetchall()]


if __name__ == "__main__":
    unittest.main()
