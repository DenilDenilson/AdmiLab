from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import object_to_dict


class WorkbenchSettingsContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_settings_defaults_match_project_layout(self) -> None:
        settings = _normalize_settings(self)

        self.assertEqual(Path("data"), Path(str(settings["data_dir"])))
        self.assertEqual(Path("taxonomy/uni.yaml"), Path(str(settings["taxonomy_path"])))
        self.assertEqual(
            Path("data/approved/question_bank.sqlite"),
            Path(str(settings["db_path"])),
        )

    def test_settings_normalize_strings_and_path_objects(self) -> None:
        settings = _normalize_settings(
            self,
            data_dir=str(self.tmp_path / "data"),
            taxonomy_path=self.tmp_path / "taxonomy" / "uni.yaml",
            db_path="local-bank.sqlite",
            reviewed_by=" mary ",
        )

        self.assertEqual(self.tmp_path / "data", Path(str(settings["data_dir"])))
        self.assertEqual(
            self.tmp_path / "taxonomy" / "uni.yaml",
            Path(str(settings["taxonomy_path"])),
        )
        self.assertEqual(
            self.tmp_path / "data" / "approved" / "local-bank.sqlite",
            Path(str(settings["db_path"])),
        )
        self.assertEqual("mary", settings["reviewed_by"])

    def test_default_db_path_follows_custom_data_dir(self) -> None:
        settings = _normalize_settings(self, data_dir=self.tmp_path / "data")

        self.assertEqual(
            self.tmp_path / "data" / "approved" / "question_bank.sqlite",
            Path(str(settings["db_path"])),
        )

    def test_db_path_under_data_approved_is_preserved(self) -> None:
        db_path = self.tmp_path / "data" / "approved" / "question_bank.sqlite"

        settings = _normalize_settings(
            self,
            data_dir=self.tmp_path / "data",
            db_path=db_path,
        )

        self.assertEqual(db_path, Path(str(settings["db_path"])))

    def test_data_dir_rejects_parent_traversal_or_file_like_values(self) -> None:
        dangerous_values = [
            "../data",
            "data/..",
            "/tmp/admilab-data",
            "data/question_bank.sqlite",
        ]

        for data_dir in dangerous_values:
            with self.subTest(data_dir=data_dir):
                with self.assertRaises(ValueError):
                    _normalize_settings(self, data_dir=data_dir)

    def test_safe_identifier_accepts_simple_import_and_generation_ids(self) -> None:
        self.assertEqual(
            "import_20260530T120000Z",
            _validate_identifier(self, " import_20260530T120000Z "),
        )
        self.assertEqual(
            "exam-20260530T120000Z",
            _validate_identifier(self, "exam-20260530T120000Z"),
        )

    def test_safe_identifier_rejects_separators_parent_traversal_and_blank_ids(self) -> None:
        dangerous_values = [
            "",
            "   ",
            ".",
            "..",
            "../import-1",
            "imports/import-1",
            "imports\\import-1",
            "import-1/summary",
            "import-1\\summary",
            "import..1",
        ]

        for value in dangerous_values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    _validate_identifier(self, value)


def _normalize_settings(
    test_case: unittest.TestCase,
    **overrides: object,
) -> dict[str, Any]:
    try:
        from admilab.workbench import settings as settings_module
    except ModuleNotFoundError as exc:
        test_case.fail(
            "Expected admilab.workbench.settings for 004b T003 helpers"
        )
        raise exc

    normalize = getattr(settings_module, "normalize_workbench_settings", None)
    if normalize is None:
        test_case.fail(
            "Expected admilab.workbench.settings.normalize_workbench_settings"
        )

    return object_to_dict(normalize(**overrides))


def _validate_identifier(test_case: unittest.TestCase, value: str) -> str:
    try:
        from admilab.workbench import settings as settings_module
    except ModuleNotFoundError as exc:
        test_case.fail(
            "Expected admilab.workbench.settings for 004b T003 helpers"
        )
        raise exc

    validator = getattr(settings_module, "validate_safe_identifier", None)
    if validator is None:
        test_case.fail("Expected admilab.workbench.settings.validate_safe_identifier")

    return str(validator(value, field_name="import_id"))


if __name__ == "__main__":
    unittest.main()
