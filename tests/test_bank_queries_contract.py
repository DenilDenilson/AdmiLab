from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import (
    bank_db_path,
    object_to_dict,
    sqlite_question_row,
)


class BankQueriesContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = bank_db_path(self.tmp_path)
        self._initialize_seed_bank()

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_bank_exports_query_api(self) -> None:
        import admilab.bank as bank

        self.assertTrue(hasattr(bank, "list_bank_questions"))
        self.assertTrue(hasattr(bank, "count_bank_questions"))
        self.assertTrue(hasattr(bank, "get_bank_filter_options"))

    def test_list_bank_questions_defaults_to_active_approved_rows(self) -> None:
        from admilab.bank import list_bank_questions

        rows = list_bank_questions(db_path=self.db_path)

        self.assertEqual(["q001", "q002", "q003"], _external_ids(rows))
        self.assertTrue(all(row["bank_status"] == "active" for row in rows))
        self.assertTrue(all(row["review_status"] == "approved" for row in rows))
        self.assertNotIn("q004", _external_ids(rows))

    def test_filters_by_university_course_topic_subtopic_and_difficulty(self) -> None:
        from admilab.bank import BankQuestionFilters, list_bank_questions

        cases = [
            ({"university": "UNI"}, ["q001", "q002"]),
            ({"course": "matematica"}, ["q001", "q002"]),
            ({"topic": "algebra"}, ["q001"]),
            ({"subtopic": "triangulos"}, ["q002"]),
            ({"difficulty": "basico"}, ["q003"]),
        ]

        for filters, expected_external_ids in cases:
            with self.subTest(filters=filters):
                rows = list_bank_questions(
                    BankQuestionFilters(**filters),
                    db_path=self.db_path,
                )

                self.assertEqual(expected_external_ids, _external_ids(rows))
                self.assertTrue(all(row["bank_status"] == "active" for row in rows))

    def test_filters_by_source_year_period_and_answer_availability(self) -> None:
        from admilab.bank import list_bank_questions

        cases = [
            ({"source_name": "UNI 2024-II"}, ["q002"]),
            ({"source_type": "practice"}, ["q003"]),
            ({"question_year": 2023}, ["q003"]),
            ({"exam_period": "2024-I"}, ["q001"]),
            ({"has_correct_answer": True}, ["q001", "q003"]),
            ({"has_correct_answer": False}, ["q002"]),
        ]

        for filters, expected_external_ids in cases:
            with self.subTest(filters=filters):
                rows = list_bank_questions(filters, db_path=self.db_path)

                self.assertEqual(expected_external_ids, _external_ids(rows))
                self.assertTrue(all(row["bank_status"] == "active" for row in rows))

    def test_combined_filters_narrow_results(self) -> None:
        from admilab.bank import list_bank_questions

        rows = list_bank_questions(
            {
                "university": "UNI",
                "course": "matematica",
                "topic": "geometria",
                "subtopic": "triangulos",
                "difficulty": "avanzado",
                "source_type": "exam",
                "question_year": 2024,
                "exam_period": "2024-II",
                "has_correct_answer": False,
            },
            db_path=self.db_path,
        )

        self.assertEqual(["q002"], _external_ids(rows))

    def test_count_bank_questions_uses_same_active_approved_filters(self) -> None:
        from admilab.bank import count_bank_questions

        self.assertEqual(3, count_bank_questions(db_path=self.db_path))
        self.assertEqual(
            2,
            count_bank_questions({"university": "UNI"}, db_path=self.db_path),
        )
        self.assertEqual(
            1,
            count_bank_questions(
                {"university": "UNI", "has_correct_answer": False},
                db_path=self.db_path,
            ),
        )
        self.assertEqual(
            0,
            count_bank_questions(
                {"source_name": "Inactive source"},
                db_path=self.db_path,
            ),
        )

    def test_count_bank_questions_accepts_multiple_universities(self) -> None:
        from admilab.bank import count_bank_questions

        count = count_bank_questions(
            {"university": ["UNI", "UNMSM"]},
            db_path=self.db_path,
        )

        self.assertEqual(3, count)

    def test_count_bank_questions_accepts_multiple_courses_and_topics(self) -> None:
        from admilab.bank import count_bank_questions

        count = count_bank_questions(
            {
                "course": ["matematica", "fisica"],
                "topic": ["algebra", "cinematica"],
            },
            db_path=self.db_path,
        )

        self.assertEqual(2, count)

    def test_count_bank_questions_treats_empty_filter_lists_as_unfiltered(self) -> None:
        from admilab.bank import count_bank_questions

        self.assertEqual(
            3,
            count_bank_questions(
                {"university": [], "course": [], "topic": []},
                db_path=self.db_path,
            ),
        )

    def test_count_bank_questions_cleans_blank_and_duplicate_filter_values(self) -> None:
        from admilab.bank import count_bank_questions

        count = count_bank_questions(
            {
                "university": [" UNI ", "", "UNI", "   ", "UNMSM", "UNMSM"],
                "course": ["matematica", "matematica", " fisica "],
            },
            db_path=self.db_path,
        )

        self.assertEqual(3, count)

    def test_filter_options_include_only_active_approved_values(self) -> None:
        from admilab.bank import get_bank_filter_options

        options = get_bank_filter_options(db_path=self.db_path)

        self.assertEqual(["UNI", "UNMSM"], _option_values(options["university"]))
        self.assertEqual(["fisica", "matematica"], _option_values(options["course"]))
        self.assertEqual(
            ["algebra", "cinematica", "geometria"],
            _option_values(options["topic"]),
        )
        self.assertEqual(
            ["ecuaciones", "mru", "triangulos"],
            _option_values(options["subtopic"]),
        )
        self.assertEqual(
            ["avanzado", "basico", "intermedio"],
            _option_values(options["difficulty"]),
        )
        self.assertNotIn("INACTIVE_ONLY", _option_values(options["university"]))
        self.assertNotIn("inactive_course", _option_values(options["course"]))

    def test_filter_options_can_be_reduced_by_filters(self) -> None:
        from admilab.bank import get_bank_filter_options

        options = get_bank_filter_options({"university": "UNI"}, db_path=self.db_path)

        self.assertEqual(["UNI"], _option_values(options["university"]))
        self.assertEqual(["matematica"], _option_values(options["course"]))
        self.assertEqual(["algebra", "geometria"], _option_values(options["topic"]))
        self.assertEqual(
            ["ecuaciones", "triangulos"],
            _option_values(options["subtopic"]),
        )
        self.assertEqual(
            ["avanzado", "intermedio"],
            _option_values(options["difficulty"]),
        )

    def test_filter_options_can_be_reduced_by_multiple_filters(self) -> None:
        from admilab.bank import get_bank_filter_options

        options = get_bank_filter_options(
            {
                "university": ["UNI", "UNMSM"],
                "course": ["matematica", "fisica"],
                "topic": ["algebra", "cinematica"],
            },
            db_path=self.db_path,
        )

        self.assertEqual(["UNI", "UNMSM"], _option_values(options["university"]))
        self.assertEqual(["fisica", "matematica"], _option_values(options["course"]))
        self.assertEqual(["algebra", "cinematica"], _option_values(options["topic"]))
        self.assertEqual(["ecuaciones", "mru"], _option_values(options["subtopic"]))
        self.assertEqual(["basico", "intermedio"], _option_values(options["difficulty"]))

    def _initialize_seed_bank(self) -> None:
        from admilab.bank import initialize_question_bank

        result = object_to_dict(initialize_question_bank(self.db_path))
        self.assertTrue(result["ok"], result)

        rows = [
            sqlite_question_row(
                bank_question_id="test-import:candidate-q001",
                candidate_id="candidate-q001",
                external_id="q001",
                source_name="UNI 2024-I",
                source_type="exam",
                university="UNI",
                question_number="1",
                question_year=2024,
                exam_period="2024-I",
                course="matematica",
                topic="algebra",
                subtopic="ecuaciones",
                difficulty="intermedio",
                correct_answer="A",
                has_correct_answer=1,
            ),
            sqlite_question_row(
                bank_question_id="test-import:candidate-q002",
                candidate_id="candidate-q002",
                external_id="q002",
                source_name="UNI 2024-II",
                source_type="exam",
                university="UNI",
                question_number="2",
                question_year=2024,
                exam_period="2024-II",
                course="matematica",
                topic="geometria",
                subtopic="triangulos",
                difficulty="avanzado",
                correct_answer=None,
                has_correct_answer=0,
            ),
            sqlite_question_row(
                bank_question_id="test-import:candidate-q003",
                candidate_id="candidate-q003",
                external_id="q003",
                source_name="UNMSM 2023-II",
                source_type="practice",
                university="UNMSM",
                question_number="3",
                question_year=2023,
                exam_period="2023-II",
                course="fisica",
                topic="cinematica",
                subtopic="mru",
                difficulty="basico",
                correct_answer="C",
                has_correct_answer=1,
            ),
            sqlite_question_row(
                bank_question_id="test-import:candidate-q004",
                candidate_id="candidate-q004",
                external_id="q004",
                source_name="Inactive source",
                source_type="exam",
                university="INACTIVE_ONLY",
                question_number="4",
                question_year=2024,
                exam_period="2024-I",
                course="inactive_course",
                topic="inactive_topic",
                subtopic="inactive_subtopic",
                difficulty="inactive_difficulty",
                correct_answer="D",
                has_correct_answer=1,
                bank_status="inactive",
            ),
        ]

        with closing(sqlite3.connect(self.db_path)) as connection:
            for row in rows:
                _insert_question(connection, row)


def _external_ids(rows: list[dict[str, Any]]) -> list[str]:
    return [str(row["external_id"]) for row in rows]


def _option_values(options: list[Any]) -> list[str]:
    values: list[str] = []
    for option in options:
        if isinstance(option, dict):
            value = option.get("id", option.get("value", option.get("name")))
        else:
            value = option
        values.append(str(value))
    return sorted(values)


def _insert_question(connection: sqlite3.Connection, row: dict[str, Any]) -> None:
    columns = list(row)
    placeholders = ", ".join("?" for _column in columns)
    column_sql = ", ".join(columns)
    values = [row[column] for column in columns]
    connection.execute(
        f"INSERT INTO questions ({column_sql}) VALUES ({placeholders})",
        values,
    )
    connection.commit()


if __name__ == "__main__":
    unittest.main()
