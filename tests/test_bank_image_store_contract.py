from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures.bank_factory import (
    CORRUPT_IMAGE_BYTES,
    TINY_PNG_BYTES,
    all_bank_text,
    approved_images_dir,
    bank_db_path,
    data_dir,
    object_to_dict,
    reviewed_candidate,
    sha256_hex,
    write_bank_image,
)


class BankImageStoreContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_bank_exports_image_store_api(self) -> None:
        import admilab.bank as bank

        self.assertEqual("images", bank.APPROVED_IMAGES_DIRNAME)
        for name in [
            "BankImageStoreResult",
            "store_approved_candidate_image",
        ]:
            self.assertTrue(hasattr(bank, name), name)

    def test_valid_current_image_is_copied_to_approved_images_with_hash_prefix(self) -> None:
        current_image = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/review crop 01.png",
        )
        original_image = write_bank_image(
            self.tmp_path,
            "data/candidates/test-import/images/original q001.png",
        )
        candidate = reviewed_candidate(
            current_image_path=str(current_image),
            original_image_path=str(original_image),
            image_path=str(original_image),
        )

        from admilab.bank import store_approved_candidate_image

        result = object_to_dict(
            store_approved_candidate_image(
                candidate=candidate,
                data_dir=data_dir(self.tmp_path),
            )
        )

        expected_hash = sha256_hex(TINY_PNG_BYTES)
        bank_image_path = Path(result["bank_image_path"])

        self.assertTrue(result["ok"])
        self.assertEqual(str(current_image), result["source_image_path"])
        self.assertEqual(str(original_image), result["original_image_path"])
        self.assertEqual(str(current_image), result["review_current_image_path"])
        self.assertEqual(expected_hash, result["image_sha256"])
        self.assertEqual([], result["errors"])
        self.assertTrue(bank_image_path.is_file())
        self.assertTrue(str(bank_image_path).startswith(str(approved_images_dir(self.tmp_path))))
        self.assertTrue(bank_image_path.name.startswith(f"{expected_hash}_"))
        self.assertTrue(bank_image_path.name.endswith("review_crop_01.png"))
        self.assertNotIn(" ", bank_image_path.name)
        self.assertEqual(TINY_PNG_BYTES, bank_image_path.read_bytes())
        self.assertEqual(TINY_PNG_BYTES, current_image.read_bytes())
        self.assertEqual(TINY_PNG_BYTES, original_image.read_bytes())
        self.assertFalse(bank_db_path(self.tmp_path).exists())

    def test_missing_current_image_path_uses_image_path_fallback(self) -> None:
        fallback_image = write_bank_image(
            self.tmp_path,
            "data/candidates/test-import/images/fallback q001.png",
        )
        candidate = reviewed_candidate(
            current_image_path=None,
            image_path=str(fallback_image),
            original_image_path=str(fallback_image),
        )

        from admilab.bank import store_approved_candidate_image

        result = object_to_dict(
            store_approved_candidate_image(
                candidate=candidate,
                data_dir=data_dir(self.tmp_path),
            )
        )

        self.assertTrue(result["ok"])
        self.assertEqual(str(fallback_image), result["source_image_path"])
        self.assertTrue(Path(result["bank_image_path"]).is_file())
        self.assertEqual(TINY_PNG_BYTES, fallback_image.read_bytes())

    def test_missing_current_and_image_path_uses_original_image_path_fallback(self) -> None:
        original_image = write_bank_image(
            self.tmp_path,
            "data/candidates/test-import/images/original-only.png",
        )
        candidate = reviewed_candidate(
            current_image_path=None,
            image_path=None,
            original_image_path=str(original_image),
        )

        from admilab.bank import store_approved_candidate_image

        result = object_to_dict(
            store_approved_candidate_image(
                candidate=candidate,
                data_dir=data_dir(self.tmp_path),
            )
        )

        self.assertTrue(result["ok"])
        self.assertEqual(str(original_image), result["source_image_path"])
        self.assertEqual(str(original_image), result["original_image_path"])
        self.assertEqual(str(original_image), result["review_current_image_path"])
        self.assertTrue(Path(result["bank_image_path"]).is_file())

    def test_missing_image_returns_error_without_approved_copy(self) -> None:
        candidate = reviewed_candidate(
            current_image_path=str(self.tmp_path / "data/reviewed/test-import/images/missing.png")
        )

        from admilab.bank import store_approved_candidate_image

        result = object_to_dict(
            store_approved_candidate_image(
                candidate=candidate,
                data_dir=data_dir(self.tmp_path),
            )
        )

        self.assertFalse(result["ok"])
        self.assertIsNone(result["bank_image_path"])
        self.assertGreaterEqual(len(result["errors"]), 1)
        self.assertIn("image", all_bank_text(result))
        self.assertFalse(_approved_image_files(self.tmp_path))
        self.assertFalse(bank_db_path(self.tmp_path).exists())

    def test_corrupt_image_returns_error_without_approved_copy(self) -> None:
        corrupt_image = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/corrupt.png",
            contents=CORRUPT_IMAGE_BYTES,
        )
        candidate = reviewed_candidate(current_image_path=str(corrupt_image))

        from admilab.bank import store_approved_candidate_image

        result = object_to_dict(
            store_approved_candidate_image(
                candidate=candidate,
                data_dir=data_dir(self.tmp_path),
            )
        )

        self.assertFalse(result["ok"])
        self.assertIsNone(result["bank_image_path"])
        self.assertGreaterEqual(len(result["errors"]), 1)
        self.assertIn("image", all_bank_text(result))
        self.assertEqual(CORRUPT_IMAGE_BYTES, corrupt_image.read_bytes())
        self.assertFalse(_approved_image_files(self.tmp_path))
        self.assertFalse(bank_db_path(self.tmp_path).exists())


def _approved_image_files(tmp_path: Path) -> list[Path]:
    image_dir = approved_images_dir(tmp_path)
    if not image_dir.exists():
        return []
    return [path for path in image_dir.iterdir() if path.is_file()]


if __name__ == "__main__":
    unittest.main()
