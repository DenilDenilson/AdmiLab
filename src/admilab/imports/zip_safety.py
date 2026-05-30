"""Safety helpers for inspecting ZIP package paths."""

from __future__ import annotations

import posixpath
import zipfile
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath, PureWindowsPath

from .report import ValidationMessage


@dataclass(frozen=True)
class SafeZipEntry:
    """A ZIP entry whose internal name passed path safety checks."""

    name: str
    normalized_name: str
    is_dir: bool

    @property
    def is_file(self) -> bool:
        return not self.is_dir


@dataclass
class ZipSafetyResult:
    """Safe ZIP entries plus validation errors found while inspecting them."""

    entries: list[SafeZipEntry] = field(default_factory=list)
    errors: list[ValidationMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def safe_names(self, *, include_directories: bool = True) -> list[str]:
        return [
            entry.name
            for entry in self.entries
            if include_directories or entry.is_file
        ]

    def file_names(self) -> list[str]:
        return [entry.name for entry in self.entries if entry.is_file]

    def directory_names(self) -> list[str]:
        return [entry.name for entry in self.entries if entry.is_dir]


def validate_zip_file(zip_path: str | Path) -> list[ValidationMessage]:
    """Return errors if a local path is not a readable ZIP file."""

    path = Path(zip_path)
    if not path.exists():
        return [
            _zip_file_error(
                "zip_path_missing",
                path,
                "ZIP path does not exist",
            )
        ]
    if not path.is_file():
        return [
            _zip_file_error(
                "zip_path_not_file",
                path,
                "ZIP path is not a file",
            )
        ]

    try:
        with zipfile.ZipFile(path) as archive:
            bad_member = archive.testzip()
    except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
        return [
            _zip_file_error(
                "zip_not_readable",
                path,
                f"ZIP file is not readable: {exc}",
            )
        ]

    if bad_member is not None:
        return [
            _zip_file_error(
                "zip_member_unreadable",
                path,
                f"ZIP member is not readable: {bad_member}",
            )
        ]

    return []


def is_zip_readable(zip_path: str | Path) -> bool:
    """Return True when a local path can be opened and tested as a ZIP."""

    return not validate_zip_file(zip_path)


def validate_zip_member_name(name: str) -> list[ValidationMessage]:
    """Return path safety errors for one internal ZIP member name."""

    errors: list[ValidationMessage] = []

    if not isinstance(name, str):
        return [
            _zip_member_error(
                "zip_member_name_invalid",
                repr(name),
                "ZIP member name must be a string",
            )
        ]

    if not name.strip():
        return [
            _zip_member_error(
                "zip_member_name_empty",
                name,
                "ZIP member name is empty",
            )
        ]

    if "\\" in name:
        errors.append(
            _zip_member_error(
                "zip_member_backslash",
                name,
                "ZIP member name contains backslashes",
            )
        )

    if posixpath.isabs(name) or PureWindowsPath(name).drive:
        errors.append(
            _zip_member_error(
                "zip_member_absolute",
                name,
                "ZIP member name is absolute",
            )
        )

    if ".." in PurePosixPath(name).parts:
        errors.append(
            _zip_member_error(
                "zip_member_parent_reference",
                name,
                "ZIP member name contains '..'",
            )
        )

    normalized_name = normalize_zip_member_name(name)
    if _normalized_name_escapes(normalized_name):
        errors.append(
            _zip_member_error(
                "zip_member_traversal",
                name,
                f"ZIP member escapes after normalization: {normalized_name}",
            )
        )

    return errors


def is_safe_zip_member_name(name: str) -> bool:
    """Return True when an internal ZIP member name passes safety checks."""

    return not validate_zip_member_name(name)


def list_safe_zip_entries(zip_path: str | Path) -> ZipSafetyResult:
    """Inspect a ZIP file and return safe entries without extracting files."""

    result = ZipSafetyResult(errors=validate_zip_file(zip_path))
    if result.errors:
        return result

    with zipfile.ZipFile(zip_path) as archive:
        for info in archive.infolist():
            name_errors = validate_zip_member_name(info.filename)
            if name_errors:
                result.errors.extend(name_errors)
                continue

            result.entries.append(
                SafeZipEntry(
                    name=info.filename,
                    normalized_name=normalize_zip_member_name(info.filename),
                    is_dir=info.is_dir(),
                )
            )

    return result


def list_safe_zip_names(
    zip_path: str | Path,
    *,
    include_directories: bool = True,
) -> tuple[list[str], list[ValidationMessage]]:
    """Return safe internal names and errors found while inspecting a ZIP."""

    result = list_safe_zip_entries(zip_path)
    return result.safe_names(include_directories=include_directories), result.errors


def normalize_zip_member_name(name: str) -> str:
    """Normalize an internal ZIP member name using POSIX path rules."""

    return posixpath.normpath(name)


def _normalized_name_escapes(normalized_name: str) -> bool:
    return (
        normalized_name in {"", ".", ".."}
        or normalized_name.startswith("../")
        or posixpath.isabs(normalized_name)
    )


def _zip_file_error(code: str, path: Path, message: str) -> ValidationMessage:
    return ValidationMessage(
        severity="error",
        code=code,
        message=f"{message}: {path}",
        field="zip_path",
    )


def _zip_member_error(code: str, name: str, message: str) -> ValidationMessage:
    return ValidationMessage(
        severity="error",
        code=code,
        message=f"{message}: {name}",
        field="zip_member",
    )


__all__ = [
    "SafeZipEntry",
    "ZipSafetyResult",
    "is_safe_zip_member_name",
    "is_zip_readable",
    "list_safe_zip_entries",
    "list_safe_zip_names",
    "normalize_zip_member_name",
    "validate_zip_file",
    "validate_zip_member_name",
]
