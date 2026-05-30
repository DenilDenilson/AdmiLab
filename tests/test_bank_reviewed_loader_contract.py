from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures.bank_factory import (
    TEST_IMPORT_ID,
    all_bank_text,
    data_dir,
    object_to_dict,
    reviewed_candidate,
    reviewed_candidates_file,
    reviewed_import_dir,
    write_json,
    write_reviewed_candidates,
)


class BankReviewedLoaderContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_bank_exports_reviewed_loader_api(self) -> None:
        import admilab.bank as bank

        self.assertEqual("reviewed_candidates.json", bank.REVIEWED_CANDIDATES_FILENAME)
        for name in [
            "ReviewedImportLoadResult",
            "list_reviewed_imports",
            "load_reviewed_candidates_for_bank",
        ]:
            self.assertTrue(hasattr(bank, name), name)

    def test_list_reviewed_imports_includes_only_dirs_with_reviewed_candidates_json(self) -> None:
        write_reviewed_candidates(self.tmp_path, [reviewed_candidate()], import_id=TEST_IMPORT_ID)
        write_reviewed_candidates(
            self.tmp_path,
            [reviewed_candidate("q002", import_id="second-import")],
            import_id="second-import",
        )
        reviewed_import_dir(self.tmp_path, "empty-import").mkdir(parents=True)
        reviewed_root = data_dir(self.tmp_path) / "reviewed"
        (reviewed_root / "not-a-dir.json").write_text("[]", encoding="utf-8")

        from admilab.bank import list_reviewed_imports

        import_ids = list_reviewed_imports(data_dir(self.tmp_path))

        self.assertEqual(["second-import", TEST_IMPORT_ID], sorted(import_ids))
        self.assertNotIn("empty-import", import_ids)

    def test_load_reviewed_candidates_separates_approved_and_skipped_without_deep_validation(self) -> None:
        candidates = [
            reviewed_candidate(
                "q001",
                review_status="approved",
                current_image_path="missing-image-is-not-validated-in-t003.png",
            ),
            reviewed_candidate("q002", review_status="pending"),
            reviewed_candidate("q003", review_status="rejected"),
            reviewed_candidate("q004", review_status="needs_fix"),
        ]
        write_reviewed_candidates(self.tmp_path, candidates)

        from admilab.bank import load_reviewed_candidates_for_bank

        result = object_to_dict(
            load_reviewed_candidates_for_bank(
                data_dir=data_dir(self.tmp_path),
                import_id=TEST_IMPORT_ID,
            )
        )

        self.assertTrue(result["ok"])
        self.assertEqual(TEST_IMPORT_ID, result["import_id"])
        self.assertEqual(4, len(result["reviewed_candidates"]))
        self.assertEqual(["q001"], [item["external_id"] for item in result["approved_candidates"]])
        self.assertEqual(
            ["pending", "rejected", "needs_fix"],
            [item["review_status"] for item in result["skipped_candidates"]],
        )
        self.assertEqual([], result["errors"])

    def test_missing_reviewed_candidates_file_returns_error(self) -> None:
        reviewed_import_dir(self.tmp_path, TEST_IMPORT_ID).mkdir(parents=True)

        from admilab.bank import load_reviewed_candidates_for_bank

        result = object_to_dict(
            load_reviewed_candidates_for_bank(
                data_dir=data_dir(self.tmp_path),
                import_id=TEST_IMPORT_ID,
            )
        )

        self.assertFalse(result["ok"])
        self.assertEqual(TEST_IMPORT_ID, result["import_id"])
        self.assertEqual([], result["reviewed_candidates"])
        self.assertEqual([], result["approved_candidates"])
        self.assertEqual([], result["skipped_candidates"])
        self.assertIn("reviewed_candidates.json", all_bank_text(result))

    def test_invalid_json_returns_error_without_candidates(self) -> None:
        path = reviewed_candidates_file(self.tmp_path)
        path.parent.mkdir(parents=True)
        path.write_text("{not valid json", encoding="utf-8")

        from admilab.bank import load_reviewed_candidates_for_bank

        result = object_to_dict(
            load_reviewed_candidates_for_bank(
                data_dir=data_dir(self.tmp_path),
                import_id=TEST_IMPORT_ID,
            )
        )

        self.assertFalse(result["ok"])
        self.assertEqual([], result["reviewed_candidates"])
        self.assertEqual([], result["approved_candidates"])
        self.assertEqual([], result["skipped_candidates"])
        self.assertIn("json", all_bank_text(result))

    def test_non_list_payload_returns_error(self) -> None:
        write_json(reviewed_candidates_file(self.tmp_path), {"candidates": []})

        from admilab.bank import load_reviewed_candidates_for_bank

        result = object_to_dict(
            load_reviewed_candidates_for_bank(
                data_dir=data_dir(self.tmp_path),
                import_id=TEST_IMPORT_ID,
            )
        )

        self.assertFalse(result["ok"])
        self.assertEqual([], result["reviewed_candidates"])
        self.assertEqual([], result["approved_candidates"])
        self.assertEqual([], result["skipped_candidates"])
        self.assertIn("list", all_bank_text(result))


if __name__ == "__main__":
    unittest.main()
