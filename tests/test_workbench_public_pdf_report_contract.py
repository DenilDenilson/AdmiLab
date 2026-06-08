from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import object_to_dict


class WorkbenchPublicPdfReportContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.generation_dir = (
            self.tmp_path / "data" / "generated" / "exam_20260606T090000Z_t019"
        )
        self.generation_dir.mkdir(parents=True)
        self.main_pdf_path = self.generation_dir / "main-internal.pdf"
        self.answer_key_pdf_path = self.generation_dir / "answer-key-internal.pdf"
        self.main_pdf_path.write_bytes(b"%PDF-1.4\n% AdmiLab public main\n")
        self.answer_key_pdf_path.write_bytes(b"%PDF-1.4\n% AdmiLab answer key\n")

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_report_recognizes_main_pdf_download(self) -> None:
        download_report = _build_pdf_download_report(self, _public_pdf_report(self))

        main_pdf = _download_for_role(self, download_report, "main_pdf")

        self.assertEqual(str(self.main_pdf_path), main_pdf["path"])
        self.assertTrue(main_pdf["exists"], main_pdf)
        self.assertEqual("application/pdf", main_pdf["mime"])
        self.assertEqual(
            "AdmiLab_UNI_Matematica_2026-06-06_t019.pdf",
            main_pdf["public_filename"],
        )

    def test_report_recognizes_answer_key_pdf_download(self) -> None:
        download_report = _build_pdf_download_report(self, _public_pdf_report(self))

        answer_key_pdf = _download_for_role(
            self,
            download_report,
            "answer_key_pdf",
        )

        self.assertEqual(str(self.answer_key_pdf_path), answer_key_pdf["path"])
        self.assertTrue(answer_key_pdf["exists"], answer_key_pdf)
        self.assertEqual("application/pdf", answer_key_pdf["mime"])
        self.assertEqual(
            "AdmiLab_UNI_Matematica_Clave_2026-06-06_t019.pdf",
            answer_key_pdf["public_filename"],
        )

    def test_report_exposes_both_public_filenames_and_separate_key_delivery(
        self,
    ) -> None:
        download_report = _build_pdf_download_report(self, _public_pdf_report(self))

        downloads = _pdf_downloads(self, download_report)
        public_filenames = {
            str(download["public_filename"]) for download in downloads
        }

        self.assertEqual(
            {
                "AdmiLab_UNI_Matematica_2026-06-06_t019.pdf",
                "AdmiLab_UNI_Matematica_Clave_2026-06-06_t019.pdf",
            },
            public_filenames,
        )
        self.assertIn("answer_key_embedded_in_main_pdf", download_report)
        self.assertIs(download_report["answer_key_embedded_in_main_pdf"], False)
        self.assertEqual("separate_pdf", download_report["answer_key_delivery"])

    def test_report_keeps_output_pdf_path_as_legacy_main_pdf_alias(self) -> None:
        legacy_pdf_path = self.generation_dir / "legacy-exam.pdf"
        legacy_pdf_path.write_bytes(b"%PDF-1.4\n% legacy AdmiLab exam\n")

        download_report = _build_pdf_download_report(
            self,
            {
                "status": "success",
                "generation_id": "exam_20260606T091500Z_legacy",
                "output_pdf_path": str(legacy_pdf_path),
            },
        )

        main_pdf = _download_for_role(self, download_report, "main_pdf")
        downloads = _pdf_downloads(self, download_report)

        self.assertEqual(str(legacy_pdf_path), main_pdf["path"])
        self.assertEqual("legacy-exam.pdf", main_pdf["public_filename"])
        self.assertTrue(main_pdf["exists"], main_pdf)
        self.assertEqual(["main_pdf"], [download["role"] for download in downloads])
        self.assertIs(download_report["answer_key_embedded_in_main_pdf"], False)


def _build_pdf_download_report(
    test_case: unittest.TestCase,
    report: dict[str, Any],
) -> dict[str, Any]:
    actions = _load_actions(test_case, required="build_pdf_download_report")
    result = object_to_dict(actions.build_pdf_download_report(report))
    if not isinstance(result, dict):
        test_case.fail(f"Expected JSON-ready PDF download report, got: {result!r}")
    return result


def _public_pdf_report(test_case: WorkbenchPublicPdfReportContractTests) -> dict[str, Any]:
    return {
        "status": "success",
        "generation_id": "exam_20260606T090000Z_t019",
        "output_pdf_path": str(test_case.main_pdf_path),
        "main_pdf_path": str(test_case.main_pdf_path),
        "answer_key_pdf_path": str(test_case.answer_key_pdf_path),
        "main_pdf_public_filename": "AdmiLab_UNI_Matematica_2026-06-06_t019.pdf",
        "answer_key_pdf_public_filename": (
            "AdmiLab_UNI_Matematica_Clave_2026-06-06_t019.pdf"
        ),
        "request": {"include_answer_key": True},
    }


def _pdf_downloads(
    test_case: unittest.TestCase,
    download_report: dict[str, Any],
) -> list[dict[str, Any]]:
    downloads = download_report.get("pdf_downloads")
    if not isinstance(downloads, list):
        test_case.fail(f"Expected pdf_downloads list: {download_report!r}")
    normalized: list[dict[str, Any]] = []
    for download in downloads:
        if not isinstance(download, dict):
            test_case.fail(f"Expected download dict entries: {download_report!r}")
        normalized.append(download)
    return normalized


def _download_for_role(
    test_case: unittest.TestCase,
    download_report: dict[str, Any],
    role: str,
) -> dict[str, Any]:
    matches = [
        download
        for download in _pdf_downloads(test_case, download_report)
        if download.get("role") == role
    ]
    test_case.assertEqual(1, len(matches), download_report)
    return matches[0]


def _load_actions(test_case: unittest.TestCase, *, required: str) -> Any:
    try:
        from admilab.workbench import actions
    except ModuleNotFoundError as exc:
        test_case.fail("Expected admilab.workbench.actions for 004e T019 helpers")
        raise exc

    if getattr(actions, required, None) is None:
        test_case.fail(f"Expected admilab.workbench.actions.{required}")
    return actions


if __name__ == "__main__":
    unittest.main()
