from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.fixtures.bank_factory import (
    all_bank_text,
    object_to_dict,
    reviewed_candidate,
    write_bank_taxonomy,
)


class BankValidatorContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.taxonomy_path = write_bank_taxonomy(self.tmp_path)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_bank_exports_validator_api_and_status_constants(self) -> None:
        import admilab.bank as bank

        self.assertEqual("approved", bank.IMPORTABLE_REVIEW_STATUS)
        self.assertEqual({"pending", "rejected", "needs_fix"}, set(bank.SKIPPED_REVIEW_STATUSES))
        self.assertEqual("restricted", bank.RESTRICTED_LICENSE_STATUS)
        self.assertTrue(hasattr(bank, "validate_reviewed_candidate_for_bank"))

    def test_approved_candidate_with_minimum_fields_and_valid_taxonomy_is_importable(self) -> None:
        from admilab.bank import validate_reviewed_candidate_for_bank

        candidate = reviewed_candidate(
            license_status="authorized",
            current_image_path="missing-image-is-not-validated-in-t005.png",
        )

        result = object_to_dict(
            validate_reviewed_candidate_for_bank(
                candidate,
                taxonomy_path=self.taxonomy_path,
            )
        )

        self.assertEqual("imported", result["result"])
        self.assertEqual([], result["errors"])
        self.assertEqual([], result["warnings"])

    def test_approved_candidate_without_subtopic_is_importable_when_core_fields_are_valid(self) -> None:
        from admilab.bank import validate_reviewed_candidate_for_bank

        candidate = reviewed_candidate(
            license_status="authorized",
            subtopic=None,
        )

        result = object_to_dict(
            validate_reviewed_candidate_for_bank(
                candidate,
                taxonomy_path=self.taxonomy_path,
            )
        )

        self.assertEqual("imported", result["result"])
        self.assertEqual([], result["errors"])

    def test_non_approved_review_statuses_are_skipped_without_error(self) -> None:
        from admilab.bank import validate_reviewed_candidate_for_bank

        for review_status in ["pending", "rejected", "needs_fix"]:
            with self.subTest(review_status=review_status):
                result = object_to_dict(
                    validate_reviewed_candidate_for_bank(
                        reviewed_candidate(review_status=review_status),
                        taxonomy_path=self.taxonomy_path,
                    )
                )

                self.assertEqual("skipped", result["result"])
                self.assertEqual(review_status, result["review_status"])
                self.assertEqual([], result["errors"])

    def test_approved_candidate_missing_required_identity_or_review_fields_is_invalid(self) -> None:
        from admilab.bank import validate_reviewed_candidate_for_bank

        for field_name in [
            "candidate_id",
            "import_id",
            "external_id",
            "university",
            "reviewed_at",
            "reviewed_by",
        ]:
            with self.subTest(field_name=field_name):
                candidate = reviewed_candidate(license_status="authorized")
                candidate[field_name] = None

                result = object_to_dict(
                    validate_reviewed_candidate_for_bank(
                        candidate,
                        taxonomy_path=self.taxonomy_path,
                    )
                )

                self.assertEqual("invalid", result["result"])
                self.assertGreaterEqual(len(result["errors"]), 1)
                self.assertIn(field_name, all_bank_text(result))

    def test_approved_candidate_missing_course_topic_or_difficulty_is_invalid(self) -> None:
        from admilab.bank import validate_reviewed_candidate_for_bank

        for field_name in ["course", "topic", "difficulty"]:
            with self.subTest(field_name=field_name):
                candidate = reviewed_candidate(license_status="authorized")
                candidate[field_name] = None

                result = object_to_dict(
                    validate_reviewed_candidate_for_bank(
                        candidate,
                        taxonomy_path=self.taxonomy_path,
                    )
                )

                self.assertEqual("invalid", result["result"])
                self.assertGreaterEqual(len(result["errors"]), 1)
                self.assertIn(field_name, all_bank_text(result))

    def test_invalid_taxonomy_values_make_approved_candidate_invalid(self) -> None:
        from admilab.bank import validate_reviewed_candidate_for_bank

        invalid_cases = [
            ("course", "historia"),
            ("topic", "trigonometria"),
            ("subtopic", "inecuaciones"),
            ("difficulty", "olimpico"),
        ]
        for field_name, bad_value in invalid_cases:
            with self.subTest(field_name=field_name):
                candidate = reviewed_candidate(license_status="authorized")
                candidate[field_name] = bad_value

                result = object_to_dict(
                    validate_reviewed_candidate_for_bank(
                        candidate,
                        taxonomy_path=self.taxonomy_path,
                    )
                )

                self.assertEqual("invalid", result["result"])
                self.assertGreaterEqual(len(result["errors"]), 1)
                self.assertIn(field_name, all_bank_text(result))

    def test_missing_taxonomy_file_makes_approved_candidate_invalid(self) -> None:
        from admilab.bank import validate_reviewed_candidate_for_bank

        result = object_to_dict(
            validate_reviewed_candidate_for_bank(
                reviewed_candidate(license_status="authorized"),
                taxonomy_path=self.tmp_path / "taxonomy" / "missing.yaml",
            )
        )

        self.assertEqual("invalid", result["result"])
        self.assertGreaterEqual(len(result["errors"]), 1)
        self.assertIn("taxonomy", all_bank_text(result))

    def test_restricted_license_status_is_invalid(self) -> None:
        from admilab.bank import validate_reviewed_candidate_for_bank

        result = object_to_dict(
            validate_reviewed_candidate_for_bank(
                reviewed_candidate(license_status="restricted"),
                taxonomy_path=self.taxonomy_path,
            )
        )

        self.assertEqual("invalid", result["result"])
        self.assertGreaterEqual(len(result["errors"]), 1)
        self.assertIn("restricted", all_bank_text(result))

    def test_unknown_or_needs_review_license_is_importable_with_warning(self) -> None:
        from admilab.bank import validate_reviewed_candidate_for_bank

        for license_status in ["unknown", "needs_review"]:
            with self.subTest(license_status=license_status):
                result = object_to_dict(
                    validate_reviewed_candidate_for_bank(
                        reviewed_candidate(license_status=license_status),
                        taxonomy_path=self.taxonomy_path,
                    )
                )

                self.assertEqual("imported", result["result"])
                self.assertEqual([], result["errors"])
                self.assertGreaterEqual(len(result["warnings"]), 1)
                self.assertIn(license_status, all_bank_text(result))


if __name__ == "__main__":
    unittest.main()
