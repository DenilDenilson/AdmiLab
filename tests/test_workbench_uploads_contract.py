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


class WorkbenchUploadsContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.tmp_path = Path(self.tempdir.name)
        self.data_dir = self.tmp_path / "data"

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def test_safe_upload_filename_accepts_zip_name_and_normalizes_whitespace(self) -> None:
        filename = _safe_upload_filename(self, " UNI 2024-I paquete .zip ")

        self.assertTrue(filename.endswith(".zip"))
        self.assertNotIn("/", filename)
        self.assertNotIn("\\", filename)
        self.assertNotIn("..", filename)
        self.assertNotRegex(filename, r"\s")
        self.assertIn("UNI", filename)
        self.assertIn("2024-I", filename)

    def test_safe_upload_filename_rejects_non_zip_extension(self) -> None:
        for filename in ["package.pdf", "package.rar", "package.zip.txt", "package"]:
            with self.subTest(filename=filename):
                with self.assertRaises(ValueError):
                    _safe_upload_filename(self, filename)

    def test_safe_upload_filename_rejects_empty_ambiguous_or_path_like_names(self) -> None:
        dangerous_values = [
            "",
            "   ",
            ".zip",
            "..zip",
            ".hidden.zip",
            "../package.zip",
            "nested/package.zip",
            "nested\\package.zip",
            "package/../safe.zip",
            "package..zip",
        ]

        for filename in dangerous_values:
            with self.subTest(filename=filename):
                with self.assertRaises(ValueError):
                    _safe_upload_filename(self, filename)

    def test_save_uploaded_zip_writes_under_controlled_upload_directory(self) -> None:
        uploaded = NamedBytesIO(b"PK\x03\x04fake zip bytes", "simulacro UNI.zip")

        saved_path = _save_uploaded_zip(self, uploaded, data_dir=self.data_dir)

        expected_root = self.data_dir / "imports" / "packages" / "_workbench_uploads"
        self.assertEqual(expected_root, saved_path.parent)
        self.assertEqual("simulacro_UNI.zip", saved_path.name)
        self.assertTrue(saved_path.name.endswith(".zip"))
        self.assertTrue(saved_path.is_file())
        self.assertEqual(b"PK\x03\x04fake zip bytes", saved_path.read_bytes())
        self.assertFalse((self.data_dir / "imports" / "extracted").exists())
        self.assertFalse((self.data_dir / "candidates").exists())
        self.assertFalse((self.data_dir / "approved").exists())

    def test_save_uploaded_zip_keeps_original_name_with_suffix_on_collision(self) -> None:
        first = NamedBytesIO(b"first", "uni_2008_1_questions.zip")
        second = NamedBytesIO(b"second", "uni_2008_1_questions.zip")

        first_path = _save_uploaded_zip(self, first, data_dir=self.data_dir)
        second_path = _save_uploaded_zip(self, second, data_dir=self.data_dir)

        self.assertEqual("uni_2008_1_questions.zip", first_path.name)
        self.assertEqual("uni_2008_1_questions_2.zip", second_path.name)
        self.assertEqual(b"first", first_path.read_bytes())
        self.assertEqual(b"second", second_path.read_bytes())

    def test_save_uploaded_zip_rejects_unsafe_upload_name_without_writing(self) -> None:
        uploaded = NamedBytesIO(b"PK\x03\x04fake zip bytes", "../package.zip")

        with self.assertRaises(ValueError):
            _save_uploaded_zip(self, uploaded, data_dir=self.data_dir)

        expected_root = self.data_dir / "imports" / "packages" / "_workbench_uploads"
        self.assertFalse(expected_root.exists())


def _safe_upload_filename(test_case: unittest.TestCase, filename: str) -> str:
    try:
        from admilab.workbench import uploads
    except ModuleNotFoundError as exc:
        test_case.fail("Expected admilab.workbench.uploads for 004b T005 helpers")
        raise exc

    sanitizer = getattr(uploads, "safe_upload_filename", None)
    if sanitizer is None:
        test_case.fail("Expected admilab.workbench.uploads.safe_upload_filename")

    return str(sanitizer(filename))


def _save_uploaded_zip(
    test_case: unittest.TestCase,
    uploaded_file: NamedBytesIO,
    *,
    data_dir: Path,
) -> Path:
    try:
        from admilab.workbench import uploads
    except ModuleNotFoundError as exc:
        test_case.fail("Expected admilab.workbench.uploads for 004b T005 helpers")
        raise exc

    saver = getattr(uploads, "save_uploaded_zip", None)
    if saver is None:
        test_case.fail("Expected admilab.workbench.uploads.save_uploaded_zip")

    result = saver(uploaded_file, data_dir=data_dir)
    if isinstance(result, (str, Path)):
        return Path(result)
    result_dict = object_to_dict(result)
    for key in ["path", "saved_path", "upload_path", "zip_path"]:
        if key in result_dict:
            return Path(str(result_dict[key]))
    raise AssertionError(f"Expected saved upload path in result: {result!r}")


if __name__ == "__main__":
    unittest.main()
