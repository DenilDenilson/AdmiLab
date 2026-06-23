from __future__ import annotations

import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from tests.fixtures.bank_factory import (
    object_to_dict,
    sqlite_question_row,
)


class WorkbenchSummaryContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_recent_generated_pdfs_are_compact_artifact_summaries(self) -> None:
        from admilab.workbench.summaries import list_recent_generated_pdfs

        generated = self.tmp_path / "data" / "generated"
        older = generated / "exam-old"
        newer = generated / "exam-new"
        older.mkdir(parents=True)
        newer.mkdir(parents=True)
        old_pdf = older / "exam.pdf"
        new_pdf = newer / "exam.pdf"
        old_pdf.write_bytes(b"%PDF old")
        new_pdf.write_bytes(b"%PDF new")

        summaries = list_recent_generated_pdfs(self.tmp_path / "data", limit=2)

        self.assertEqual(2, len(summaries))
        payloads = [summary.to_dict() for summary in summaries]
        self.assertEqual({"exam-old", "exam-new"}, {item["generation_id"] for item in payloads})
        for item in payloads:
            self.assertIn("exam.pdf", item["pdf_path"])
            self.assertNotIn("bank_question_id", item)
            self.assertNotIn("selected_questions", item)

    def test_bank_question_breakdown_returns_total_course_and_topic_counts(self) -> None:
        from admilab.bank import initialize_question_bank
        from admilab.workbench.settings import WorkbenchSettings
        from admilab.workbench.summaries import build_bank_question_breakdown

        db_path = self.tmp_path / "data" / "approved" / "question_bank.sqlite"
        result = object_to_dict(initialize_question_bank(db_path))
        self.assertTrue(result["ok"], result)
        _insert_questions(
            db_path,
            [
                sqlite_question_row(
                    bank_question_id="import:candidate-q001",
                    candidate_id="candidate-q001",
                    external_id="q001",
                    course="matematica",
                    topic="algebra",
                ),
                sqlite_question_row(
                    bank_question_id="import:candidate-q002",
                    candidate_id="candidate-q002",
                    external_id="q002",
                    course="matematica",
                    topic="geometria",
                ),
                sqlite_question_row(
                    bank_question_id="import:candidate-q003",
                    candidate_id="candidate-q003",
                    external_id="q003",
                    course="fisica",
                    topic="cinematica",
                ),
            ],
        )

        summary = object_to_dict(
            build_bank_question_breakdown(
                WorkbenchSettings(
                    data_dir=self.tmp_path / "data",
                    taxonomy_path=self.tmp_path / "taxonomy" / "uni.yaml",
                    db_path=db_path,
                    reviewed_by="mary",
                )
            )
        )

        self.assertEqual(3, summary["total"])
        self.assertEqual(
            {"fisica": 1, "matematica": 2},
            {
                row["course"]: row["question_count"]
                for row in summary["by_course"]
            },
        )
        self.assertEqual(
            {
                ("fisica", "cinematica"): 1,
                ("matematica", "algebra"): 1,
                ("matematica", "geometria"): 1,
            },
            {
                (row["course"], row["topic"]): row["question_count"]
                for row in summary["by_topic"]
            },
        )
        for row in [*summary["by_course"], *summary["by_topic"]]:
            self.assertNotIn("bank_question_id", row)
            self.assertNotIn("selected_questions", row)


def _insert_questions(db_path: Path, rows: list[dict[str, object]]) -> None:
    with closing(sqlite3.connect(db_path)) as connection:
        for row in rows:
            columns = list(row)
            placeholders = ", ".join("?" for _column in columns)
            column_sql = ", ".join(columns)
            connection.execute(
                f"INSERT INTO questions ({column_sql}) VALUES ({placeholders})",
                [row[column] for column in columns],
            )
        connection.commit()


if __name__ == "__main__":
    unittest.main()
