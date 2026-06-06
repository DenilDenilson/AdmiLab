from __future__ import annotations

import unittest
from typing import Any

from tests.fixtures.bank_factory import object_to_dict


class PublicExamDocumentContractTests(unittest.TestCase):
    def test_builds_local_question_numbering_from_one(self) -> None:
        document = _build_public_exam_document(selected_questions=_selected_questions())

        questions = _public_questions(document)

        self.assertEqual([1, 2], [question["position"] for question in questions])
        self.assertTrue(str(questions[0]["display_metadata"]).startswith("1. "))
        self.assertTrue(str(questions[1]["display_metadata"]).startswith("2. "))

    def test_answer_key_uses_same_local_numbering_as_questions(self) -> None:
        document = _build_public_exam_document(selected_questions=_selected_questions())

        questions = _public_questions(document)
        answer_key_items = _public_answer_key_items(document)

        self.assertEqual(
            [question["position"] for question in questions],
            [item["position"] for item in answer_key_items],
        )
        self.assertEqual(["B", "D"], [item["correct_answer"] for item in answer_key_items])

    def test_visible_metadata_hides_original_question_number(self) -> None:
        document = _build_public_exam_document(selected_questions=_selected_questions())

        visible_metadata = _visible_metadata_text(document)

        self.assertNotIn("17", visible_metadata)
        self.assertNotIn("42", visible_metadata)
        self.assertNotIn("question_number", visible_metadata)

    def test_visible_metadata_hides_internal_bank_question_ids(self) -> None:
        document = _build_public_exam_document(selected_questions=_selected_questions())

        visible_metadata = _visible_metadata_text(document)

        self.assertNotIn("bank_question_id", visible_metadata)
        self.assertNotIn("pkg-uni-2023:q017", visible_metadata)
        self.assertNotIn("pkg-uni-2022:q042", visible_metadata)

    def test_visible_metadata_hides_internal_paths(self) -> None:
        document = _build_public_exam_document(selected_questions=_selected_questions())

        visible_metadata = _visible_metadata_text(document)

        for forbidden_fragment in [
            "data/",
            "/tmp",
            "approved/images",
            "bank_image_path",
            "q017.png",
            "q042.png",
        ]:
            self.assertNotIn(forbidden_fragment, visible_metadata)

    def test_visible_metadata_uses_human_topic_labels_instead_of_raw_topic_ids(
        self,
    ) -> None:
        document = _build_public_exam_document(selected_questions=_selected_questions())

        visible_metadata = _visible_metadata_text(document)

        self.assertIn(
            "1. Aritmetica · Expresiones algebraicas · UNI 2023-I",
            visible_metadata,
        )
        self.assertIn("Funciones", visible_metadata)
        self.assertNotIn("expresiones_algebraicas", visible_metadata)
        self.assertNotIn("funciones", visible_metadata)

    def test_visible_metadata_does_not_show_subtopic_by_default(self) -> None:
        document = _build_public_exam_document(selected_questions=_selected_questions())

        visible_metadata = _visible_metadata_text(document)

        self.assertNotIn("polinomios", visible_metadata)
        self.assertNotIn("Polinomios", visible_metadata)
        self.assertNotIn("lineales", visible_metadata)
        self.assertNotIn("Lineales", visible_metadata)

    def test_missing_metadata_degrades_without_technical_placeholders(self) -> None:
        document = _build_public_exam_document(
            selected_questions=[
                {
                    "bank_question_id": "pkg-uni-2024:q099",
                    "question_number": None,
                    "bank_image_path": "data/approved/images/q099.png",
                    "course": "aritmetica",
                    "topic": None,
                    "subtopic": None,
                    "university": "UNI",
                    "question_year": None,
                    "exam_period": None,
                    "correct_answer": None,
                }
            ],
        )

        visible_metadata = _visible_metadata_text(document)

        self.assertEqual("1. Aritmetica · UNI", visible_metadata)
        for forbidden_fragment in [
            "None",
            "none",
            "null",
            "NULL",
            "undefined",
            "unknown",
            "N/A",
            "sin_dato",
            "pkg-uni-2024:q099",
            "data/",
            "q099.png",
        ]:
            self.assertNotIn(forbidden_fragment, visible_metadata)


def _build_public_exam_document(
    *,
    selected_questions: list[dict[str, Any]],
) -> dict[str, Any]:
    from admilab.exams.pdf_public_document import build_public_exam_document

    document = build_public_exam_document(
        selected_questions=selected_questions,
        request={
            "university": "UNI",
            "exam_type": "Simulacro personalizado",
            "alias": "Grupo A",
        },
        taxonomy=_mini_taxonomy(),
        generation_id="exam_20260606T074728Z_8836cd",
    )
    return object_to_dict(document)


def _public_questions(document: dict[str, Any]) -> list[dict[str, Any]]:
    questions = document.get("questions")
    if questions is None:
        questions = document.get("public_questions")
    if questions is None:
        raise AssertionError("public document must expose questions")
    return [object_to_dict(question) for question in questions]


def _public_answer_key_items(document: dict[str, Any]) -> list[dict[str, Any]]:
    answer_key_items = document.get("answer_key_items")
    if answer_key_items is None:
        answer_key = object_to_dict(document.get("answer_key", {}))
        answer_key_items = answer_key.get("items")
    if answer_key_items is None:
        raise AssertionError("public document must expose answer key items")
    return [object_to_dict(item) for item in answer_key_items]


def _visible_metadata_text(document: dict[str, Any]) -> str:
    return "\n".join(
        str(question.get("display_metadata", ""))
        for question in _public_questions(document)
    )


def _selected_questions() -> list[dict[str, Any]]:
    return [
        {
            "bank_question_id": "pkg-uni-2023:q017",
            "question_number": 17,
            "bank_image_path": "data/approved/images/q017.png",
            "course": "aritmetica",
            "topic": "expresiones_algebraicas",
            "subtopic": "polinomios",
            "university": "UNI",
            "question_year": 2023,
            "exam_period": "2023-I",
            "correct_answer": "B",
        },
        {
            "bank_question_id": "pkg-uni-2022:q042",
            "question_number": 42,
            "bank_image_path": "/tmp/admilab/approved/images/q042.png",
            "course": "algebra",
            "topic": "funciones",
            "subtopic": "lineales",
            "university": "UNI",
            "question_year": 2022,
            "exam_period": "2022-II",
            "correct_answer": "D",
        },
    ]


def _mini_taxonomy() -> dict[str, Any]:
    return {
        "universities": {
            "UNI": {"label": "UNI"},
        },
        "courses": {
            "aritmetica": {
                "label": "Aritmetica",
                "topics": {
                    "expresiones_algebraicas": {
                        "label": "Expresiones algebraicas",
                        "subtopics": {
                            "polinomios": {"label": "Polinomios"},
                        },
                    },
                },
            },
            "algebra": {
                "label": "Algebra",
                "topics": {
                    "funciones": {
                        "label": "Funciones",
                        "subtopics": {
                            "lineales": {"label": "Lineales"},
                        },
                    },
                },
            },
        },
    }


if __name__ == "__main__":
    unittest.main()
