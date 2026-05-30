from __future__ import annotations

import unittest

from tests.fixtures.bank_factory import object_to_dict


class ExamModelsContractTests(unittest.TestCase):
    def test_exams_exports_generation_models(self) -> None:
        import admilab.exams as exams

        self.assertTrue(
            {"success", "failed"}.issubset(set(exams.EXAM_GENERATION_STATUSES))
        )
        for name in [
            "ExamFilters",
            "ExamGenerationRequest",
            "ExamGenerationReport",
            "ExamManifest",
            "ExamMessage",
            "SelectedQuestion",
        ]:
            self.assertTrue(hasattr(exams, name), name)

    def test_generation_request_serializes_json_ready_fields(self) -> None:
        from admilab.exams import ExamGenerationRequest

        request = object_to_dict(
            ExamGenerationRequest(
                university="UNI",
                question_count=5,
                course="matematica",
                topic="",
                subtopic=None,
                difficulty="intermedio",
                source_name="UNI 2024-I",
                question_year=2024,
                exam_period="",
                has_correct_answer=False,
                include_answer_key=True,
                alias="Grupo A",
                watermark_text="",
                random_seed=123,
                output_dir="data/generated",
            )
        )

        for key in [
            "university",
            "question_count",
            "course",
            "topic",
            "subtopic",
            "difficulty",
            "source_name",
            "question_year",
            "exam_period",
            "has_correct_answer",
            "include_answer_key",
            "alias",
            "watermark_text",
            "random_seed",
            "output_dir",
        ]:
            self.assertIn(key, request)

        self.assertEqual("UNI", request["university"])
        self.assertEqual(5, request["question_count"])
        self.assertEqual("matematica", request["course"])
        self.assertIsNone(request["topic"])
        self.assertIsNone(request["subtopic"])
        self.assertIsNone(request["exam_period"])
        self.assertFalse(request["has_correct_answer"])
        self.assertTrue(request["include_answer_key"])
        self.assertIsNone(request["watermark_text"])
        self.assertEqual(123, request["random_seed"])
        self.assertNotIn("", request.values())

    def test_question_filters_normalize_blank_values(self) -> None:
        from admilab.exams import ExamFilters

        filters = object_to_dict(
            ExamFilters(
                university="UNI",
                course="matematica",
                topic="",
                subtopic=None,
                difficulty="",
                source_name="UNI 2024-I",
                question_year=2024,
                exam_period="",
                has_correct_answer=True,
            )
        )

        for key in [
            "university",
            "course",
            "topic",
            "subtopic",
            "difficulty",
            "source_name",
            "question_year",
            "exam_period",
            "has_correct_answer",
        ]:
            self.assertIn(key, filters)

        self.assertEqual("UNI", filters["university"])
        self.assertEqual("matematica", filters["course"])
        self.assertIsNone(filters["topic"])
        self.assertIsNone(filters["subtopic"])
        self.assertIsNone(filters["difficulty"])
        self.assertIsNone(filters["exam_period"])
        self.assertTrue(filters["has_correct_answer"])
        self.assertNotIn("", filters.values())

    def test_selected_exam_question_serializes_traceability_and_answer_fields(self) -> None:
        from admilab.exams import SelectedQuestion

        question = object_to_dict(
            SelectedQuestion(
                position=1,
                bank_question_id="test-import:candidate-q001",
                source_name="UNI 2024-I",
                university="UNI",
                course="matematica",
                topic="algebra",
                subtopic="ecuaciones",
                difficulty="intermedio",
                question_year=2024,
                exam_period="2024-I",
                has_correct_answer=True,
                correct_answer="A",
                bank_image_path="data/approved/images/sha_q001.png",
                image_sha256="sha",
            )
        )

        for key in [
            "position",
            "bank_question_id",
            "source_name",
            "university",
            "course",
            "topic",
            "subtopic",
            "difficulty",
            "question_year",
            "exam_period",
            "has_correct_answer",
            "correct_answer",
            "bank_image_path",
            "image_sha256",
        ]:
            self.assertIn(key, question)

        self.assertEqual(1, question["position"])
        self.assertEqual("test-import:candidate-q001", question["bank_question_id"])
        self.assertEqual("A", question["correct_answer"])
        self.assertTrue(question["has_correct_answer"])
        self.assertEqual("data/approved/images/sha_q001.png", question["bank_image_path"])
        self.assertEqual("sha", question["image_sha256"])

    def test_generation_report_serializes_request_counts_paths_and_messages(self) -> None:
        from admilab.exams import (
            ExamGenerationReport,
            ExamGenerationRequest,
            ExamMessage,
        )

        request = ExamGenerationRequest(
            university="UNI",
            question_count=2,
            course="matematica",
            include_answer_key=True,
            random_seed=123,
        )
        report = object_to_dict(
            ExamGenerationReport(
                generation_id="exam_20260530T120000Z_abcd",
                status="failed",
                started_at="2026-05-30T12:00:00+00:00",
                finished_at="2026-05-30T12:00:01+00:00",
                request=request,
                question_count_available=1,
                question_count_selected=0,
                output_pdf_path=None,
                manifest_path="data/generated/exam_20260530T120000Z_abcd/manifest.json",
                warnings=[
                    ExamMessage(
                        severity="warning",
                        code="low_availability",
                        message="only one question matched filters",
                        field="question_count",
                    )
                ],
                errors=[
                    ExamMessage(
                        severity="error",
                        code="insufficient_questions",
                        message="not enough questions for request",
                        field="question_count",
                    )
                ],
            )
        )

        self.assertEqual("exam_20260530T120000Z_abcd", report["generation_id"])
        self.assertEqual("failed", report["status"])
        self.assertEqual("2026-05-30T12:00:00+00:00", report["started_at"])
        self.assertEqual("2026-05-30T12:00:01+00:00", report["finished_at"])
        self.assertEqual("UNI", report["request"]["university"])
        self.assertEqual(2, report["request"]["question_count"])
        self.assertEqual(1, report["question_count_available"])
        self.assertEqual(0, report["question_count_selected"])
        self.assertIsNone(report["output_pdf_path"])
        self.assertIn("manifest.json", report["manifest_path"])
        self.assertEqual("low_availability", report["warnings"][0]["code"])
        self.assertEqual("insufficient_questions", report["errors"][0]["code"])

    def test_generation_manifest_serializes_request_filters_questions_and_status(self) -> None:
        from admilab.exams import (
            ExamFilters,
            ExamManifest,
            ExamGenerationRequest,
            ExamMessage,
            SelectedQuestion,
        )

        request = ExamGenerationRequest(
            university="UNI",
            question_count=1,
            course="matematica",
            include_answer_key=False,
            alias="Grupo A",
            random_seed=123,
        )
        filters = ExamFilters(
            university="UNI",
            course="matematica",
            topic="algebra",
            has_correct_answer=None,
        )
        selected_question = SelectedQuestion(
            position=1,
            bank_question_id="test-import:candidate-q001",
            source_name="UNI 2024-I",
            university="UNI",
            course="matematica",
            topic="algebra",
            subtopic="ecuaciones",
            difficulty="intermedio",
            question_year=2024,
            exam_period="2024-I",
            has_correct_answer=False,
            correct_answer=None,
            bank_image_path="data/approved/images/sha_q001.png",
            image_sha256="sha",
        )
        manifest = object_to_dict(
            ExamManifest(
                generation_id="exam_20260530T120000Z_abcd",
                created_at="2026-05-30T12:00:00+00:00",
                started_at="2026-05-30T12:00:00+00:00",
                finished_at="2026-05-30T12:00:01+00:00",
                status="success",
                request=request,
                filters=filters,
                random_seed=123,
                question_count_requested=1,
                question_count_available=3,
                question_count_selected=1,
                output_pdf_path="data/generated/exam_20260530T120000Z_abcd/exam.pdf",
                selected_questions=[selected_question],
                warnings=[],
                errors=[
                    ExamMessage(
                        severity="error",
                        code="not_used_in_success",
                        message="example message serialization",
                    )
                ],
            )
        )

        self.assertEqual("exam_20260530T120000Z_abcd", manifest["generation_id"])
        self.assertEqual("success", manifest["status"])
        self.assertEqual("UNI", manifest["request"]["university"])
        self.assertEqual("algebra", manifest["filters"]["topic"])
        self.assertEqual(123, manifest["random_seed"])
        self.assertEqual(1, manifest["question_count_requested"])
        self.assertEqual(3, manifest["question_count_available"])
        self.assertEqual(1, manifest["question_count_selected"])
        self.assertIn("exam.pdf", manifest["output_pdf_path"])
        self.assertEqual(1, len(manifest["selected_questions"]))
        self.assertEqual(1, manifest["selected_questions"][0]["position"])
        self.assertIsNone(manifest["selected_questions"][0]["correct_answer"])
        self.assertEqual("not_used_in_success", manifest["errors"][0]["code"])


if __name__ == "__main__":
    unittest.main()
