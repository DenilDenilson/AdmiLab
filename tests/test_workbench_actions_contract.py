from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import object_to_dict


class NamedBytesIO(io.BytesIO):
    def __init__(self, contents: bytes, name: str) -> None:
        super().__init__(contents)
        self.name = name


class WorkbenchActionsContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.data_dir = self.tmp_path / "data"
        self.taxonomy_path = self.tmp_path / "taxonomy" / "uni.yaml"
        self.db_path = self.data_dir / "approved" / "question_bank.sqlite"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_import_uploaded_zip_saves_upload_and_delegates_to_importer(self) -> None:
        actions = _load_actions(self, required="import_uploaded_zip")
        uploaded = NamedBytesIO(b"PK\x03\x04fake zip bytes", "uni-package.zip")
        saved_zip_path = (
            self.data_dir
            / "imports"
            / "packages"
            / "_workbench_uploads"
            / "uni-package.zip"
        )
        calls: dict[str, Any] = {}

        def fake_prepare_zip_upload(
            upload: Any,
            *,
            data_dir: str | Path = "data",
        ) -> Any:
            calls["saved_upload"] = upload
            calls["save_data_dir"] = Path(data_dir)
            saved_zip_path.parent.mkdir(parents=True, exist_ok=True)
            saved_zip_path.write_bytes(b"PK\x03\x04fake zip bytes")
            return actions.PreparedUpload(
                original_filename=upload.name,
                safe_filename="uni-package.zip",
                upload_id="uni-package",
                path=saved_zip_path,
                bytes_written=len(b"PK\x03\x04fake zip bytes"),
            )

        def fake_import_chatgpt_package(
            zip_path: str | Path,
            *,
            data_dir: str | Path = "data",
            taxonomy_path: str | Path = "taxonomy/uni.yaml",
            import_id: str | None = None,
            **_: Any,
        ) -> dict[str, Any]:
            calls["import_zip_path"] = Path(zip_path)
            calls["import_data_dir"] = Path(data_dir)
            calls["import_taxonomy_path"] = Path(taxonomy_path)
            calls["import_id"] = import_id
            return {
                "import_id": import_id,
                "status": "success",
                "summary": {
                    "questions_total": 2,
                    "questions_imported": 2,
                    "questions_invalid": 0,
                },
            }

        result = object_to_dict(
            actions.import_uploaded_zip(
                uploaded,
                settings=_settings(
                    actions,
                    data_dir=self.data_dir,
                    taxonomy_path=self.taxonomy_path,
                    db_path=self.db_path,
                ),
                prepare_upload_func=fake_prepare_zip_upload,
                import_package_func=fake_import_chatgpt_package,
            )
        )
        report = object_to_dict(result["import_report"])

        self.assertIs(uploaded, calls["saved_upload"])
        self.assertEqual(self.data_dir, calls["save_data_dir"])
        self.assertEqual(saved_zip_path, calls["import_zip_path"])
        self.assertEqual(self.data_dir, calls["import_data_dir"])
        self.assertEqual(self.taxonomy_path, calls["import_taxonomy_path"])
        self.assertEqual("uni-package", calls["import_id"])
        self.assertEqual("uni-package", report["import_id"])
        self.assertEqual("success", report["status"])
        self.assertEqual(2, report["summary"]["questions_imported"])
        self.assertFalse((self.data_dir / "approved").exists())

    def test_sync_reviewed_import_validates_import_id_and_delegates_to_bank_sync(
        self,
    ) -> None:
        actions = _load_actions(self, required="sync_reviewed_import")
        self._write_sentinel_files()
        before_candidates = _snapshot_tree(self.data_dir / "candidates")
        before_reviewed = _snapshot_tree(self.data_dir / "reviewed")
        calls: dict[str, Any] = {}

        def fake_sync_reviewed_import_to_bank(
            import_id: str,
            *,
            data_dir: str | Path = "data",
            taxonomy_path: str | Path = "taxonomy/uni.yaml",
            db_path: str | Path = "data/approved/question_bank.sqlite",
        ) -> dict[str, Any]:
            calls["import_id"] = import_id
            calls["data_dir"] = Path(data_dir)
            calls["taxonomy_path"] = Path(taxonomy_path)
            calls["db_path"] = Path(db_path)
            return {
                "import_id": import_id,
                "status": "success",
                "summary": {
                    "questions_seen": 3,
                    "questions_imported": 2,
                    "questions_skipped": 1,
                    "questions_invalid": 0,
                },
            }

        report = object_to_dict(
            actions.sync_reviewed_import(
                " import_20260530T120000Z ",
                settings=_settings(
                    actions,
                    data_dir=self.data_dir,
                    taxonomy_path=self.taxonomy_path,
                    db_path=self.db_path,
                ),
                sync_func=fake_sync_reviewed_import_to_bank,
            )
        )

        self.assertEqual("import_20260530T120000Z", calls["import_id"])
        self.assertEqual(self.data_dir, calls["data_dir"])
        self.assertEqual(self.taxonomy_path, calls["taxonomy_path"])
        self.assertEqual(self.db_path, calls["db_path"])
        self.assertEqual("success", report["status"])
        self.assertEqual(2, report["summary"]["questions_imported"])
        self.assertEqual(before_candidates, _snapshot_tree(self.data_dir / "candidates"))
        self.assertEqual(before_reviewed, _snapshot_tree(self.data_dir / "reviewed"))

    def test_sync_reviewed_import_rejects_unsafe_import_id_before_sync(self) -> None:
        actions = _load_actions(self, required="sync_reviewed_import")
        self._write_sentinel_files()
        before_candidates = _snapshot_tree(self.data_dir / "candidates")
        before_reviewed = _snapshot_tree(self.data_dir / "reviewed")

        def fail_if_called(*_: Any, **__: Any) -> dict[str, Any]:
            raise AssertionError("sync_reviewed_import_to_bank must not be called")

        with self.assertRaises(ValueError):
            actions.sync_reviewed_import(
                "../import-1",
                settings=_settings(
                    actions,
                    data_dir=self.data_dir,
                    taxonomy_path=self.taxonomy_path,
                    db_path=self.db_path,
                ),
                sync_func=fail_if_called,
            )

        self.assertEqual(before_candidates, _snapshot_tree(self.data_dir / "candidates"))
        self.assertEqual(before_reviewed, _snapshot_tree(self.data_dir / "reviewed"))

    def _write_sentinel_files(self) -> None:
        candidate_dir = self.data_dir / "candidates" / "import_20260530T120000Z"
        reviewed_dir = self.data_dir / "reviewed" / "import_20260530T120000Z"
        candidate_dir.mkdir(parents=True)
        reviewed_dir.mkdir(parents=True)
        (candidate_dir / "candidates.json").write_text("[]", encoding="utf-8")
        (reviewed_dir / "reviewed_candidates.json").write_text("[]", encoding="utf-8")


def _load_actions(test_case: unittest.TestCase, *, required: str) -> Any:
    try:
        from admilab.workbench import actions
    except ModuleNotFoundError as exc:
        test_case.fail("Expected admilab.workbench.actions for 004b T006/T009 helpers")
        raise exc

    if getattr(actions, required, None) is None:
        test_case.fail(f"Expected admilab.workbench.actions.{required}")
    return actions


def _settings(
    actions: Any,
    *,
    data_dir: Path,
    taxonomy_path: Path,
    db_path: Path,
) -> Any:
    return actions.WorkbenchSettings(
        data_dir=data_dir,
        taxonomy_path=taxonomy_path,
        db_path=db_path,
        reviewed_by="mary",
    )


def _snapshot_tree(root: Path) -> dict[str, bytes]:
    if not root.exists():
        return {}
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


if __name__ == "__main__":
    unittest.main()
