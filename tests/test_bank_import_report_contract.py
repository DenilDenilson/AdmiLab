from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import (
    TEST_IMPORT_ID,
    all_bank_text,
    bank_db_path,
    data_dir,
    object_to_dict,
    reviewed_candidate,
    write_bank_image,
    write_bank_taxonomy,
    write_reviewed_candidates,
)


class BankImportReportContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.taxonomy_path = write_bank_taxonomy(self.tmp_path)
        self.db_path = bank_db_path(self.tmp_path)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_sync_persists_json_report_and_bank_import_row(self) -> None:
        valid_image = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/q001.png",
        )
        missing_image = self.tmp_path / "data/reviewed/test-import/images/missing.png"
        reviewed_candidates = [
            reviewed_candidate(
                "q001",
                current_image_path=str(valid_image),
                image_path=str(valid_image),
                original_image_path=str(valid_image),
                license_status="unknown",
            ),
            reviewed_candidate("q002", review_status="pending"),
            reviewed_candidate(
                "q003",
                current_image_path=str(missing_image),
                image_path=str(missing_image),
                original_image_path=str(missing_image),
                license_status="authorized",
            ),
        ]
        reviewed_path = write_reviewed_candidates(self.tmp_path, reviewed_candidates)

        from admilab.bank import sync_reviewed_import_to_bank

        report = object_to_dict(
            sync_reviewed_import_to_bank(
                import_id=TEST_IMPORT_ID,
                data_dir=data_dir(self.tmp_path),
                taxonomy_path=self.taxonomy_path,
                db_path=self.db_path,
            )
        )

        persisted_report = _load_persisted_report(self.tmp_path, report)
        for field_name in (
            "started_at",
            "finished_at",
            "status",
            "db_path",
            "reviewed_candidates_path",
            "summary",
            "question_results",
        ):
            self.assertIn(field_name, persisted_report)

        self.assertEqual(report["bank_import_id"], persisted_report["bank_import_id"])
        self.assertEqual(report["status"], persisted_report["status"])
        self.assertEqual(str(self.db_path), persisted_report["db_path"])
        self.assertEqual(str(reviewed_path), persisted_report["reviewed_candidates_path"])

        summary = persisted_report["summary"]
        self.assertEqual(3, summary["questions_seen"])
        self.assertEqual(1, summary["questions_imported"])
        self.assertEqual(0, summary["questions_updated"])
        self.assertEqual(1, summary["questions_skipped"])
        self.assertEqual(1, summary["questions_invalid"])
        self.assertEqual(0, summary["questions_deactivated"])
        self.assertGreaterEqual(summary["errors_total"], 1)
        self.assertGreaterEqual(summary["warnings_total"], 1)

        results_by_external_id = {
            result["external_id"]: result
            for result in persisted_report["question_results"]
        }
        self.assertEqual("imported", results_by_external_id["q001"]["result"])
        self.assertGreaterEqual(len(results_by_external_id["q001"]["warnings"]), 1)
        self.assertIn("license", all_bank_text(results_by_external_id["q001"]))
        self.assertEqual("skipped", results_by_external_id["q002"]["result"])
        self.assertEqual("invalid", results_by_external_id["q003"]["result"])
        self.assertGreaterEqual(len(results_by_external_id["q003"]["errors"]), 1)
        self.assertIn("image", all_bank_text(results_by_external_id["q003"]))

        bank_import_row = _single_bank_import_row(self.db_path)
        self.assertEqual(report["bank_import_id"], bank_import_row["bank_import_id"])
        self.assertEqual(TEST_IMPORT_ID, bank_import_row["import_id"])
        self.assertEqual(str(reviewed_path), bank_import_row["reviewed_candidates_path"])
        self.assertEqual(report["status"], bank_import_row["status"])
        self.assertEqual(summary["questions_seen"], bank_import_row["questions_seen"])
        self.assertEqual(summary["questions_imported"], bank_import_row["questions_imported"])
        self.assertEqual(summary["questions_updated"], bank_import_row["questions_updated"])
        self.assertEqual(summary["questions_skipped"], bank_import_row["questions_skipped"])
        self.assertEqual(summary["questions_invalid"], bank_import_row["questions_invalid"])
        self.assertEqual(summary["questions_deactivated"], bank_import_row["questions_deactivated"])
        self.assertEqual(summary["errors_total"], bank_import_row["errors_total"])
        self.assertEqual(summary["warnings_total"], bank_import_row["warnings_total"])
        self.assertEqual(str(_report_path(self.tmp_path, report)), bank_import_row["report_path"])

    def test_report_records_deactivated_questions_on_resync(self) -> None:
        image_path = write_bank_image(
            self.tmp_path,
            "data/reviewed/test-import/images/q001.png",
        )
        approved_candidate = reviewed_candidate(
            "q001",
            current_image_path=str(image_path),
            image_path=str(image_path),
            original_image_path=str(image_path),
            license_status="authorized",
        )
        write_reviewed_candidates(self.tmp_path, [approved_candidate])

        from admilab.bank import sync_reviewed_import_to_bank

        sync_reviewed_import_to_bank(
            import_id=TEST_IMPORT_ID,
            data_dir=data_dir(self.tmp_path),
            taxonomy_path=self.taxonomy_path,
            db_path=self.db_path,
        )

        rejected_candidate = dict(approved_candidate)
        rejected_candidate["review_status"] = "rejected"
        write_reviewed_candidates(self.tmp_path, [rejected_candidate])

        report = object_to_dict(
            sync_reviewed_import_to_bank(
                import_id=TEST_IMPORT_ID,
                data_dir=data_dir(self.tmp_path),
                taxonomy_path=self.taxonomy_path,
                db_path=self.db_path,
            )
        )
        persisted_report = _load_persisted_report(self.tmp_path, report)

        summary = persisted_report["summary"]
        self.assertEqual(1, summary["questions_seen"])
        self.assertEqual(0, summary["questions_imported"])
        self.assertEqual(0, summary["questions_updated"])
        self.assertEqual(1, summary["questions_skipped"])
        self.assertEqual(0, summary["questions_invalid"])
        self.assertEqual(1, summary["questions_deactivated"])

        results = {
            result["result"]: result
            for result in persisted_report["question_results"]
        }
        self.assertIn("deactivated", results)
        self.assertEqual("q001", results["deactivated"]["external_id"])

        bank_import_rows = _bank_import_rows(self.db_path)
        latest_row = bank_import_rows[-1]
        self.assertEqual(report["bank_import_id"], latest_row["bank_import_id"])
        self.assertEqual(summary["questions_deactivated"], latest_row["questions_deactivated"])
        self.assertEqual(str(_report_path(self.tmp_path, report)), latest_row["report_path"])


def _load_persisted_report(tmp_path: Path, report: dict[str, Any]) -> dict[str, Any]:
    report_path = _report_path(tmp_path, report)
    if not report_path.is_file():
        imports_dir = report_path.parent
        existing_reports = (
            sorted(path.name for path in imports_dir.glob("*.json"))
            if imports_dir.is_dir()
            else []
        )
        raise AssertionError(
            f"Expected bank import report at {report_path}; "
            f"existing reports: {existing_reports}"
        )
    with report_path.open(encoding="utf-8") as handle:
        return json.load(handle)


def _report_path(tmp_path: Path, report: dict[str, Any]) -> Path:
    return (
        data_dir(tmp_path)
        / "approved"
        / "imports"
        / f"{report['bank_import_id']}.json"
    )


def _bank_import_rows(db_path: Path) -> list[dict[str, Any]]:
    with closing(sqlite3.connect(db_path)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            "SELECT * FROM bank_imports ORDER BY id"
        ).fetchall()
        return [dict(row) for row in rows]


def _single_bank_import_row(db_path: Path) -> dict[str, Any]:
    rows = _bank_import_rows(db_path)
    if len(rows) != 1:
        raise AssertionError(f"Expected one bank_imports row, got {len(rows)}")
    return rows[0]


if __name__ == "__main__":
    unittest.main()
