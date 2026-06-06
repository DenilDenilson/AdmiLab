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


class ExamQuestionPoolContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.db_path = bank_db_path(self.tmp_path)
        self._initialize_seed_bank()

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_exams_exports_question_pool_api(self) -> None:
        import admilab.exams as exams

        self.assertTrue(hasattr(exams, "list_exam_candidate_questions"))

    def test_question_pool_defaults_to_active_approved_non_restricted_rows(self) -> None:
        rows = _list_exam_candidates(self, db_path=self.db_path)

        self.assertEqual(["candidate-q001", "candidate-q002", "candidate-q003"], _candidate_ids(rows))
        self.assertTrue(all(row["bank_status"] == "active" for row in rows))
        self.assertTrue(all(row["review_status"] == "approved" for row in rows))
        self.assertNotIn("restricted", {row.get("license_status") for row in rows})

    def test_question_pool_filters_by_taxonomy_source_and_answer_availability(self) -> None:
        cases = [
            ({"university": "UNI"}, ["candidate-q001", "candidate-q002"]),
            ({"course": "matematica"}, ["candidate-q001", "candidate-q002"]),
            ({"topic": "algebra"}, ["candidate-q001"]),
            ({"subtopic": "triangulos"}, ["candidate-q002"]),
            ({"difficulty": "basico"}, ["candidate-q003"]),
            ({"source_name": "UNI 2024-II"}, ["candidate-q002"]),
            ({"question_year": 2023}, ["candidate-q003"]),
            ({"exam_period": "2024-I"}, ["candidate-q001"]),
            ({"has_correct_answer": True}, ["candidate-q001", "candidate-q003"]),
            ({"has_correct_answer": False}, ["candidate-q002"]),
        ]

        for filters, expected_candidate_ids in cases:
            with self.subTest(filters=filters):
                rows = _list_exam_candidates(self, filters, db_path=self.db_path)

                self.assertEqual(expected_candidate_ids, _candidate_ids(rows))
                self.assertTrue(all(row["bank_status"] == "active" for row in rows))
                self.assertNotIn(
                    "restricted",
                    {row.get("license_status") for row in rows},
                )

    def test_question_pool_uses_multiple_filters(self) -> None:
        rows = _list_exam_candidates(
            self,
            {
                "university": ["UNI", "UNMSM"],
                "course": ["matematica", "fisica"],
                "topic": ["algebra", "cinematica"],
            },
            db_path=self.db_path,
        )

        self.assertEqual(["candidate-q001", "candidate-q003"], _candidate_ids(rows))
        self.assertNotIn("restricted", {row.get("license_status") for row in rows})

    def test_question_pool_excludes_restricted_rows_even_when_filter_matches(self) -> None:
        rows = _list_exam_candidates(
            self,
            {
                "university": "UNI",
                "source_name": "Restricted source",
                "exam_period": "2024-I",
            },
            db_path=self.db_path,
        )

        self.assertEqual([], rows)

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
                license_status="authorized",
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
                license_status="needs_review",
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
                license_status="authorized",
            ),
            sqlite_question_row(
                bank_question_id="test-import:candidate-q004",
                candidate_id="candidate-q004",
                external_id="q004",
                source_name="Inactive source",
                source_type="exam",
                university="UNI",
                question_number="4",
                question_year=2024,
                exam_period="2024-I",
                course="matematica",
                topic="algebra",
                subtopic="ecuaciones",
                difficulty="intermedio",
                correct_answer="D",
                has_correct_answer=1,
                license_status="authorized",
                bank_status="inactive",
            ),
            sqlite_question_row(
                bank_question_id="test-import:candidate-q005",
                candidate_id="candidate-q005",
                external_id="q005",
                source_name="Restricted source",
                source_type="exam",
                university="UNI",
                question_number="5",
                question_year=2024,
                exam_period="2024-I",
                course="matematica",
                topic="algebra",
                subtopic="ecuaciones",
                difficulty="intermedio",
                correct_answer="E",
                has_correct_answer=1,
                license_status="restricted",
            ),
        ]

        with closing(sqlite3.connect(self.db_path)) as connection:
            for row in rows:
                _insert_question(connection, row)


def _list_exam_candidates(
    test_case: unittest.TestCase,
    filters: Any = None,
    *,
    db_path: Path,
) -> list[dict[str, Any]]:
    import admilab.exams as exams

    list_candidates = getattr(exams, "list_exam_candidate_questions", None)
    if list_candidates is None:
        test_case.skipTest("Expected admilab.exams.list_exam_candidate_questions")

    rows = list_candidates(filters, db_path=db_path)
    return [object_to_dict(row) for row in rows]


def _candidate_ids(rows: list[dict[str, Any]]) -> list[str]:
    return [str(row["candidate_id"]) for row in rows]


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
