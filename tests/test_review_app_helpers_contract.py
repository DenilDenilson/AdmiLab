from __future__ import annotations

import unittest
from typing import Any

from admilab.review.taxonomy_options import TaxonomyOption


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


class ReviewAppCommandHelperContractTests(unittest.TestCase):
    def test_navigation_commands_are_normalized(self) -> None:
        app = _load_review_app(self, required="_review_command_action")

        self.assertEqual("next", app._review_command_action(" n "))
        self.assertEqual("previous", app._review_command_action("P"))

    def test_decision_commands_are_normalized(self) -> None:
        app = _load_review_app(self, required="_review_command_action")

        self.assertEqual("approved", app._review_command_action("a"))
        self.assertEqual("rejected", app._review_command_action("r"))
        self.assertEqual("needs_fix", app._review_command_action("f"))
        self.assertEqual("pending", app._review_command_action("g"))

    def test_unknown_command_returns_none(self) -> None:
        app = _load_review_app(self, required="_review_command_action")

        self.assertIsNone(app._review_command_action(""))
        self.assertIsNone(app._review_command_action("x"))
        self.assertIsNone(app._review_command_action("next"))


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


if __name__ == "__main__":
    unittest.main()
