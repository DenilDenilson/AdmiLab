from __future__ import annotations

import tempfile
import unittest
from pathlib import Path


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


if __name__ == "__main__":
    unittest.main()
