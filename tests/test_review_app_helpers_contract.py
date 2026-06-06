from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from admilab.review.taxonomy_options import TaxonomyOption
from tests.fixtures.package_factory import TINY_PNG_BYTES


class ReviewAppNavigationHelperContractTests(unittest.TestCase):
    def test_previous_index_from_middle_moves_back_one_position(self) -> None:
        app = _load_review_app(self, required="_candidate_index_after_move")

        index = app._candidate_index_after_move(
            current_index=2,
            candidate_count=5,
            delta=-1,
        )

        self.assertEqual(1, index)

    def test_next_index_from_middle_moves_forward_one_position(self) -> None:
        app = _load_review_app(self, required="_candidate_index_after_move")

        index = app._candidate_index_after_move(
            current_index=2,
            candidate_count=5,
            delta=1,
        )

        self.assertEqual(3, index)

    def test_first_question_does_not_move_below_zero(self) -> None:
        app = _load_review_app(self, required="_candidate_index_after_move")

        index = app._candidate_index_after_move(
            current_index=0,
            candidate_count=5,
            delta=-1,
        )

        self.assertEqual(0, index)

    def test_last_question_does_not_move_past_last_index(self) -> None:
        app = _load_review_app(self, required="_candidate_index_after_move")

        index = app._candidate_index_after_move(
            current_index=4,
            candidate_count=5,
            delta=1,
        )

        self.assertEqual(4, index)

    def test_import_change_resets_or_clamps_state_index(self) -> None:
        app = _load_review_app(
            self,
            required="_candidate_index_from_state",
            extra_required=["_set_candidate_index_in_state"],
        )
        state: dict[str, Any] = {}

        app._set_candidate_index_in_state(
            state,
            import_id="import-a",
            candidate_index=3,
            candidate_count=5,
        )
        index = app._candidate_index_from_state(
            state,
            import_id="import-b",
            candidate_count=2,
        )

        self.assertGreaterEqual(index, 0)
        self.assertLess(index, 2)
        self.assertIn(index, {0, 1})
        self.assertEqual(
            index,
            app._candidate_index_from_state(
                state,
                import_id="import-b",
                candidate_count=2,
            ),
        )

    def test_selectbox_state_wins_when_user_picks_specific_question(self) -> None:
        app = _load_review_app(self, required="_candidate_index_from_state")
        state = {
            "review_index_import_a": 29,
            "question_import_a": 1,
        }

        index = app._candidate_index_from_state(
            state,
            import_id="import-a",
            candidate_count=50,
        )

        self.assertEqual(1, index)


class ReviewAppDifficultyDefaultContractTests(unittest.TestCase):
    def test_existing_valid_difficulty_is_preserved(self) -> None:
        app = _load_review_app(self, required="_default_difficulty_value")

        difficulty = app._default_difficulty_value(
            current_value="avanzado",
            difficulty_options=_difficulty_options(),
        )

        self.assertEqual("avanzado", difficulty)

    def test_empty_difficulty_uses_intermedio_when_available(self) -> None:
        app = _load_review_app(self, required="_default_difficulty_value")

        difficulty = app._default_difficulty_value(
            current_value="",
            difficulty_options=_difficulty_options(),
        )

        self.assertEqual("intermedio", difficulty)

    def test_unknown_difficulty_uses_intermedio_when_available(self) -> None:
        app = _load_review_app(self, required="_default_difficulty_value")

        difficulty = app._default_difficulty_value(
            current_value="olimpico",
            difficulty_options=_difficulty_options(),
        )

        self.assertEqual("intermedio", difficulty)

    def test_missing_intermedio_leaves_difficulty_empty(self) -> None:
        app = _load_review_app(self, required="_default_difficulty_value")

        difficulty = app._default_difficulty_value(
            current_value="",
            difficulty_options=[
                TaxonomyOption(id="basico", name="Basico"),
                TaxonomyOption(id="avanzado", name="Avanzado"),
            ],
        )

        self.assertIn(difficulty, {"", None})


class ReviewAppBatchHelperContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.image_path = self.tmp_path / "q001.png"
        self.image_path.write_bytes(TINY_PNG_BYTES)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_batch_warning_rows_include_only_candidates_with_missing_review_fields(self) -> None:
        app = _load_review_app(self, required="_review_batch_warning_rows")
        candidates = [
            _review_candidate(self.image_path, external_id="q001", course=None),
            _review_candidate(self.image_path, external_id="q002"),
            _review_candidate(self.image_path, external_id="q003", correct_answer=None),
        ]

        rows = app._review_batch_warning_rows(candidates)

        self.assertEqual(["q001", "q003"], [row["external_id"] for row in rows])
        self.assertIn("course", rows[0]["missing_fields"])
        self.assertIn("correct_answer", rows[1]["missing_fields"])

    def test_batch_approval_approves_valid_non_rejected_candidates(self) -> None:
        app = _load_review_app(self, required="_approve_review_batch_candidates")
        candidates = [
            _review_candidate(self.image_path, external_id="q001", difficulty=None),
            _review_candidate(self.image_path, external_id="q002", review_status="rejected"),
            _review_candidate(self.image_path, external_id="q003", topic=None),
        ]

        result = app._approve_review_batch_candidates(
            candidates,
            taxonomy_options=_taxonomy_options(),
            reviewed_by="mary",
        )

        by_external_id = {
            candidate["external_id"]: candidate
            for candidate in result["candidates"]
        }
        self.assertEqual(1, result["approved_count"])
        self.assertEqual("approved", by_external_id["q001"]["review_status"])
        self.assertEqual("intermedio", by_external_id["q001"]["difficulty"])
        self.assertEqual("mary", by_external_id["q001"]["reviewed_by"])
        self.assertEqual("rejected", by_external_id["q002"]["review_status"])
        self.assertNotEqual("approved", by_external_id["q003"]["review_status"])
        self.assertEqual(["q003"], [row["external_id"] for row in result["blocked_rows"]])


def _load_review_app(
    test_case: unittest.TestCase,
    *,
    required: str,
    extra_required: list[str] | None = None,
) -> Any:
    try:
        import admilab.review.app as app
    except ModuleNotFoundError as exc:
        test_case.fail("Expected admilab.review.app for 004c T012/T014 helpers")
        raise exc

    missing = [
        name
        for name in [required, *(extra_required or [])]
        if getattr(app, name, None) is None
    ]
    if missing:
        test_case.fail(
            "Expected admilab.review.app helper(s): " + ", ".join(sorted(missing))
        )
    return app


def _difficulty_options() -> list[TaxonomyOption]:
    return [
        TaxonomyOption(id="basico", name="Basico"),
        TaxonomyOption(id="intermedio", name="Intermedio"),
        TaxonomyOption(id="avanzado", name="Avanzado"),
    ]


def _taxonomy_options() -> Any:
    from admilab.review.taxonomy_options import TaxonomyOptionsResult

    return TaxonomyOptionsResult(
        taxonomy_path="taxonomy/uni.yaml",
        taxonomy_available=True,
        courses=[TaxonomyOption(id="matematica", name="Matematica")],
        topics_by_course={
            "matematica": [TaxonomyOption(id="algebra", name="Algebra")],
        },
        subtopics_by_topic={
            "matematica": {
                "algebra": [TaxonomyOption(id="ecuaciones", name="Ecuaciones")],
            },
        },
        difficulty_levels=_difficulty_options(),
    )


def _review_candidate(
    image_path: Path,
    *,
    external_id: str,
    course: str | None = "matematica",
    topic: str | None = "algebra",
    subtopic: str | None = "ecuaciones",
    difficulty: str | None = "intermedio",
    correct_answer: str | None = "A",
    review_status: str = "pending",
) -> dict[str, Any]:
    return {
        "candidate_id": f"candidate-{external_id}",
        "import_id": "test-import",
        "external_id": external_id,
        "course": course,
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "correct_answer": correct_answer,
        "review_status": review_status,
        "image_path": str(image_path),
        "current_image_path": str(image_path),
    }


if __name__ == "__main__":
    unittest.main()
