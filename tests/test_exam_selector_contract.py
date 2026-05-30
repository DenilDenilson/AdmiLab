from __future__ import annotations

import unittest
from typing import Any

from tests.fixtures.bank_factory import all_bank_text, object_to_dict


class ExamSelectorContractTests(unittest.TestCase):
    def test_exams_exports_question_selection_api(self) -> None:
        import admilab.exams as exams

        self.assertTrue(hasattr(exams, "select_exam_questions"))

    def test_selection_deduplicates_by_bank_question_id(self) -> None:
        result = _select(self, _candidate_pool_with_duplicate(), question_count=3)

        self.assertTrue(result["ok"], result)
        selected = _selected_questions(result)
        self.assertEqual(3, len(selected))
        bank_question_ids = [question["bank_question_id"] for question in selected]
        self.assertEqual(len(set(bank_question_ids)), len(bank_question_ids))

    def test_same_random_seed_produces_same_selection_for_same_pool(self) -> None:
        pool = _candidate_pool_with_duplicate()

        first = _select(self, pool, question_count=3, random_seed=123)
        second = _select(self, pool, question_count=3, random_seed=123)

        self.assertTrue(first["ok"], first)
        self.assertTrue(second["ok"], second)
        self.assertEqual(
            [question["bank_question_id"] for question in _selected_questions(first)],
            [question["bank_question_id"] for question in _selected_questions(second)],
        )

    def test_insufficient_unique_questions_returns_error_without_partial_selection(self) -> None:
        result = _select(
            self,
            _candidate_pool_with_duplicate(),
            question_count=5,
            random_seed=123,
        )

        self.assertFalse(result["ok"], result)
        self.assertEqual([], _selected_questions(result))
        self.assertIn("question_count", all_bank_text(result["errors"]))
        self.assertIn("insufficient", all_bank_text(result["errors"]))

    def test_selected_questions_have_local_positions_and_serialize_as_models(self) -> None:
        result = _select(
            self,
            _candidate_pool_with_duplicate(),
            question_count=2,
            random_seed=123,
        )

        self.assertTrue(result["ok"], result)
        selected = _selected_questions(result)
        self.assertEqual([1, 2], [question["position"] for question in selected])
        for question in selected:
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


def _select(
    test_case: unittest.TestCase,
    pool: list[dict[str, Any]],
    *,
    question_count: int,
    random_seed: int | None = None,
) -> dict[str, Any]:
    import admilab.exams as exams

    selector = getattr(exams, "select_exam_questions", None)
    if selector is None:
        test_case.skipTest("Expected admilab.exams.select_exam_questions")
    return object_to_dict(
        selector(
            pool,
            question_count=question_count,
            random_seed=random_seed,
        )
    )


def _selected_questions(result: dict[str, Any]) -> list[dict[str, Any]]:
    selected = result.get("selected_questions")
    if selected is None:
        selected = result.get("questions")
    if selected is None:
        raise AssertionError(f"Expected selected_questions in result: {result}")
    return [object_to_dict(question) for question in selected]


def _candidate_pool_with_duplicate() -> list[dict[str, Any]]:
    return [
        _candidate(
            "test-import:candidate-q001",
            source_name="UNI 2024-I",
            correct_answer="A",
            has_correct_answer=True,
            image_sha256="sha-q001",
        ),
        _candidate(
            "test-import:candidate-q002",
            source_name="UNI 2024-II",
            correct_answer=None,
            has_correct_answer=False,
            image_sha256="sha-q002",
        ),
        _candidate(
            "test-import:candidate-q001",
            source_name="UNI 2024-I duplicated",
            correct_answer="A",
            has_correct_answer=True,
            image_sha256="sha-q001-duplicate",
        ),
        _candidate(
            "test-import:candidate-q003",
            source_name="UNMSM 2023-II",
            university="UNMSM",
            course="fisica",
            topic="cinematica",
            subtopic="mru",
            difficulty="basico",
            question_year=2023,
            exam_period="2023-II",
            correct_answer="C",
            has_correct_answer=True,
            image_sha256="sha-q003",
        ),
    ]


def _candidate(bank_question_id: str, **overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "bank_question_id": bank_question_id,
        "source_name": "UNI sample exam",
        "university": "UNI",
        "course": "matematica",
        "topic": "algebra",
        "subtopic": "ecuaciones",
        "difficulty": "intermedio",
        "question_year": 2024,
        "exam_period": "2024-I",
        "has_correct_answer": True,
        "correct_answer": "A",
        "bank_image_path": f"data/approved/images/{bank_question_id}.png",
        "image_sha256": "sha",
    }
    data.update(overrides)
    return data


if __name__ == "__main__":
    unittest.main()
