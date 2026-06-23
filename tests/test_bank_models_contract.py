from __future__ import annotations

import unittest

from tests.fixtures.bank_factory import (
    TEST_BANK_IMPORT_ID,
    TEST_BANK_QUESTION_ID,
    TEST_IMPORT_ID,
    bank_filters_kwargs,
    bank_question_kwargs,
    object_to_dict,
)


class BankModelsContractTests(unittest.TestCase):
    def test_bank_exports_status_constants_and_models(self) -> None:
        import admilab.bank as bank

        expected_result_statuses = {
            "imported",
            "updated",
            "skipped",
            "invalid",
            "deactivated",
        }
        expected_bank_statuses = {"active", "inactive"}

        self.assertTrue(
            expected_result_statuses.issubset(set(bank.BANK_QUESTION_RESULT_STATUSES))
        )
        self.assertTrue(expected_bank_statuses.issubset(set(bank.BANK_STATUSES)))
        for name in [
            "BankMessage",
            "BankQuestion",
            "BankQuestionFilters",
            "BankQuestionResult",
            "BankImportSummary",
            "BankImportReport",
        ]:
            self.assertTrue(hasattr(bank, name), name)

    def test_bank_question_serializes_core_traceability_and_filter_fields(self) -> None:
        from admilab.bank import BankQuestion

        question = object_to_dict(BankQuestion(**bank_question_kwargs()))

        for key in [
            "id",
            "bank_question_id",
            "import_id",
            "candidate_id",
            "external_id",
            "university",
            "course",
            "topic",
            "subtopic",
            "difficulty",
            "source_name",
            "source_type",
            "source_path",
            "source_url",
            "institution",
            "question_number",
            "question_year",
            "exam_period",
            "correct_answer",
            "has_correct_answer",
            "bank_image_path",
            "original_image_path",
            "review_current_image_path",
            "image_sha256",
            "review_status",
            "bank_status",
            "reviewed_at",
            "reviewed_by",
            "license_status",
            "legal_notes",
            "created_at",
            "updated_at",
            "synced_at",
        ]:
            self.assertIn(key, question)

        self.assertEqual(TEST_BANK_QUESTION_ID, question["bank_question_id"])
        self.assertEqual("approved", question["review_status"])
        self.assertEqual("active", question["bank_status"])
        self.assertTrue(question["has_correct_answer"])
        self.assertEqual("needs_review", question["license_status"])
        self.assertIn("approved/images", question["bank_image_path"])

    def test_bank_question_preserves_missing_answer_as_filterable_false(self) -> None:
        from admilab.bank import BankQuestion

        question = object_to_dict(
            BankQuestion(**bank_question_kwargs(correct_answer=None, has_correct_answer=False))
        )

        self.assertIsNone(question["correct_answer"])
        self.assertFalse(question["has_correct_answer"])

    def test_bank_question_filters_serialize_required_filters_without_blank_strings(self) -> None:
        from admilab.bank import BankQuestionFilters

        filters = object_to_dict(BankQuestionFilters(**bank_filters_kwargs()))

        for key in [
            "university",
            "course",
            "topic",
            "subtopic",
            "difficulty",
            "source_name",
            "source_type",
            "question_year",
            "exam_period",
            "has_correct_answer",
            "license_status",
            "limit",
            "offset",
        ]:
            self.assertIn(key, filters)

        self.assertEqual("UNI", filters["university"])
        self.assertEqual("matematica", filters["course"])
        self.assertIsNone(filters["topic"])
        self.assertIsNone(filters["source_type"])
        self.assertIsNone(filters["exam_period"])
        self.assertFalse(filters["has_correct_answer"])
        self.assertEqual(20, filters["limit"])
        self.assertEqual(0, filters["offset"])
        self.assertNotIn("", filters.values())

    def test_bank_question_result_serializes_messages(self) -> None:
        from admilab.bank import BankMessage, BankQuestionResult

        result = object_to_dict(
            BankQuestionResult(
                candidate_id="candidate-q001",
                external_id="q001",
                review_status="approved",
                bank_question_id=TEST_BANK_QUESTION_ID,
                result="invalid",
                errors=[
                    BankMessage(
                        severity="error",
                        code="taxonomy_invalid",
                        message="course is not defined in taxonomy",
                        field="course",
                    )
                ],
                warnings=[
                    BankMessage(
                        severity="warning",
                        code="license_needs_review",
                        message="license_status needs review",
                        field="license_status",
                    )
                ],
            )
        )

        self.assertEqual("invalid", result["result"])
        self.assertEqual(TEST_BANK_QUESTION_ID, result["bank_question_id"])
        self.assertEqual(1, len(result["errors"]))
        self.assertEqual("taxonomy_invalid", result["errors"][0]["code"])
        self.assertEqual("course", result["errors"][0]["field"])
        self.assertEqual(1, len(result["warnings"]))
        self.assertEqual("license_needs_review", result["warnings"][0]["code"])

    def test_bank_import_report_serializes_summary_and_question_results(self) -> None:
        from admilab.bank import (
            BankImportReport,
            BankImportSummary,
            BankMessage,
            BankQuestionResult,
        )

        question_result = BankQuestionResult(
            candidate_id="candidate-q001",
            external_id="q001",
            review_status="approved",
            bank_question_id=TEST_BANK_QUESTION_ID,
            result="imported",
            errors=[],
            warnings=[],
        )
        report = object_to_dict(
            BankImportReport(
                bank_import_id=TEST_BANK_IMPORT_ID,
                import_id=TEST_IMPORT_ID,
                started_at="2026-05-30T12:00:00+00:00",
                finished_at="2026-05-30T12:01:00+00:00",
                status="success",
                reviewed_candidates_path="data/reviewed/test-import/reviewed_candidates.json",
                db_path="data/approved/question_bank.sqlite",
                summary=BankImportSummary(
                    questions_seen=2,
                    questions_imported=1,
                    questions_updated=0,
                    questions_skipped=1,
                    questions_invalid=0,
                    questions_deactivated=0,
                    errors_total=0,
                    warnings_total=1,
                ),
                question_results=[question_result],
                errors=[],
                warnings=[
                    BankMessage(
                        severity="warning",
                        code="skipped_non_approved",
                        message="one non-approved review was skipped",
                    )
                ],
            )
        )

        self.assertEqual(TEST_BANK_IMPORT_ID, report["bank_import_id"])
        self.assertEqual(TEST_IMPORT_ID, report["import_id"])
        self.assertEqual("success", report["status"])
        self.assertEqual(2, report["summary"]["questions_seen"])
        self.assertEqual(1, report["summary"]["questions_imported"])
        self.assertEqual(1, report["summary"]["questions_skipped"])
        self.assertEqual(1, len(report["question_results"]))
        self.assertEqual("imported", report["question_results"][0]["result"])
        self.assertEqual(1, len(report["warnings"]))
        self.assertEqual("skipped_non_approved", report["warnings"][0]["code"])


if __name__ == "__main__":
    unittest.main()
