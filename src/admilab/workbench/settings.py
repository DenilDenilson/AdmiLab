"""Local settings and path helpers for the internal workbench."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path


DEFAULT_DATA_DIR = Path("data")
DEFAULT_TAXONOMY_PATH = Path("taxonomy/uni.yaml")
DEFAULT_DB_PATH = Path("data/approved/question_bank.sqlite")
DEFAULT_REVIEWED_BY = "local_reviewer"

_SAFE_MANUAL_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_SAFE_MANUAL_NAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]*$")


@dataclass(frozen=True)
class WorkbenchSettings:
    """Normalized local paths used by the Streamlit workbench."""

    data_dir: Path = DEFAULT_DATA_DIR
    taxonomy_path: Path = DEFAULT_TAXONOMY_PATH
    db_path: Path = DEFAULT_DB_PATH
    reviewed_by: str = DEFAULT_REVIEWED_BY

    def to_dict(self) -> dict[str, str]:
        return {
            "data_dir": str(self.data_dir),
            "taxonomy_path": str(self.taxonomy_path),
            "db_path": str(self.db_path),
            "reviewed_by": self.reviewed_by,
        }


def normalize_settings(
    *,
    data_dir: str | Path | None = None,
    taxonomy_path: str | Path | None = None,
    db_path: str | Path | None = None,
    reviewed_by: str | None = None,
) -> WorkbenchSettings:
    """Return normalized workbench settings with project defaults."""

    normalized_data_dir = normalize_data_dir(data_dir)
    return WorkbenchSettings(
        data_dir=normalized_data_dir,
        taxonomy_path=normalize_taxonomy_path(taxonomy_path),
        db_path=normalize_db_path(db_path, data_dir=normalized_data_dir),
        reviewed_by=normalize_manual_name(
            reviewed_by or _default_reviewer(),
            field_name="reviewed_by",
        ),
    )


def normalize_workbench_settings(
    *,
    data_dir: str | Path | None = None,
    taxonomy_path: str | Path | None = None,
    db_path: str | Path | None = None,
    reviewed_by: str | None = None,
) -> WorkbenchSettings:
    """Compatibility wrapper for the public workbench settings contract."""

    return normalize_settings(
        data_dir=data_dir,
        taxonomy_path=taxonomy_path,
        db_path=db_path,
        reviewed_by=reviewed_by,
    )


def normalize_data_dir(value: str | Path | None = None) -> Path:
    """Normalize the local data directory without accepting traversal paths."""

    path = _normalize_local_path(
        value,
        default=DEFAULT_DATA_DIR,
        field_name="data_dir",
    )
    if path.name != "data":
        raise ValueError("data_dir must point to the local data directory")
    return path


def normalize_taxonomy_path(value: str | Path | None = None) -> Path:
    """Normalize the taxonomy path used by delegated taxonomy loaders."""

    return _normalize_local_path(
        value,
        default=DEFAULT_TAXONOMY_PATH,
        field_name="taxonomy_path",
    )


def normalize_db_path(
    value: str | Path | None = None,
    *,
    data_dir: str | Path = DEFAULT_DATA_DIR,
) -> Path:
    """Normalize the SQLite path, resolving bare names under data/approved."""

    normalized_data_dir = normalize_data_dir(data_dir)
    if value is None or not str(value).strip():
        return normalized_data_dir / "approved" / DEFAULT_DB_PATH.name

    raw_path = _normalize_local_path(
        value,
        default=DEFAULT_DB_PATH,
        field_name="db_path",
    )
    if raw_path.is_absolute():
        return raw_path

    if len(raw_path.parts) == 1:
        return normalized_data_dir / "approved" / raw_path
    return raw_path


def normalize_manual_id(value: str | None, *, field_name: str = "id") -> str:
    """Validate manual IDs such as import_id or generation_id."""

    return validate_safe_identifier(value, field_name=field_name)


def validate_safe_identifier(value: str | None, *, field_name: str = "id") -> str:
    """Validate manual IDs such as import_id or generation_id."""

    text = _clean_text(value, field_name=field_name)
    if not _SAFE_MANUAL_ID_PATTERN.fullmatch(text):
        raise ValueError(f"{field_name} must be a simple local identifier")
    if "/" in text or "\\" in text or ".." in text:
        raise ValueError(f"{field_name} must not contain path traversal")
    return text


def normalize_manual_name(value: str | None, *, field_name: str = "name") -> str:
    """Validate short operator-entered names without path separators."""

    text = _clean_text(value, field_name=field_name)
    if not _SAFE_MANUAL_NAME_PATTERN.fullmatch(text):
        raise ValueError(f"{field_name} must be a simple local name")
    if "/" in text or "\\" in text or ".." in text:
        raise ValueError(f"{field_name} must not contain path traversal")
    return text


def _normalize_local_path(
    value: str | Path | None,
    *,
    default: Path,
    field_name: str,
) -> Path:
    path = default if value is None else Path(str(value).strip() or str(default))
    raw_text = str(path)
    if "\x00" in raw_text:
        raise ValueError(f"{field_name} contains an invalid null byte")
    if "://" in raw_text:
        raise ValueError(f"{field_name} must be a local path")
    if any(part == ".." for part in path.parts):
        raise ValueError(f"{field_name} must not contain path traversal")
    return path


def _clean_text(value: str | None, *, field_name: str) -> str:
    if value is None:
        raise ValueError(f"{field_name} is required")
    text = str(value).strip()
    if not text:
        raise ValueError(f"{field_name} is required")
    if "\x00" in text:
        raise ValueError(f"{field_name} contains an invalid null byte")
    return text


def _default_reviewer() -> str:
    return os.environ.get("USER") or DEFAULT_REVIEWED_BY


__all__ = [
    "DEFAULT_DATA_DIR",
    "DEFAULT_DB_PATH",
    "DEFAULT_REVIEWED_BY",
    "DEFAULT_TAXONOMY_PATH",
    "WorkbenchSettings",
    "normalize_data_dir",
    "normalize_db_path",
    "normalize_manual_id",
    "normalize_manual_name",
    "normalize_settings",
    "normalize_workbench_settings",
    "normalize_taxonomy_path",
    "validate_safe_identifier",
]
