"""Safe upload helpers for ZIP packages submitted through the workbench."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Protocol

from .settings import normalize_data_dir


WORKBENCH_UPLOADS_DIRNAME = "_workbench_uploads"
_SAFE_FILENAME_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._ -]*\.zip$", re.I)


class UploadFileLike(Protocol):
    """Minimal file object shape used by Streamlit uploads and tests."""

    name: str

    def read(self) -> bytes:
        ...


@dataclass(frozen=True)
class PreparedUpload:
    """Result of storing a Streamlit upload in a controlled package path."""

    original_filename: str
    safe_filename: str
    upload_id: str
    path: Path
    bytes_written: int

    def to_dict(self) -> dict[str, str | int]:
        return {
            "original_filename": self.original_filename,
            "safe_filename": self.safe_filename,
            "upload_id": self.upload_id,
            "path": str(self.path),
            "bytes_written": self.bytes_written,
        }


def safe_upload_filename(filename: str | None) -> str:
    """Return a safe ZIP filename or raise ValueError."""

    if filename is None:
        raise ValueError("upload filename is required")

    name = Path(str(filename).strip()).name
    if not name:
        raise ValueError("upload filename is required")
    if name != str(filename).strip():
        raise ValueError("upload filename must not include directories")
    if name in {".", ".."} or ".." in Path(name).parts or ".." in name:
        raise ValueError("upload filename must not contain path traversal")
    if name.startswith("."):
        raise ValueError("upload filename must not be hidden or ambiguous")
    if Path(name).suffix.lower() != ".zip":
        raise ValueError("upload filename must end in .zip")
    if not Path(name).stem.strip(" ._-"):
        raise ValueError("upload filename must include a clear base name")
    normalized_name = re.sub(r"\s+", "_", name)
    if not _SAFE_FILENAME_PATTERN.fullmatch(normalized_name):
        raise ValueError("upload filename contains unsupported characters")
    return normalized_name


def prepare_zip_upload(
    upload: UploadFileLike | BinaryIO,
    *,
    data_dir: str | Path = "data",
    upload_id: str | None = None,
) -> PreparedUpload:
    """Store a ZIP upload under data/imports/packages without extracting it."""

    original_filename = getattr(upload, "name", None)
    safe_name = safe_upload_filename(original_filename)
    requested_upload_id = _safe_upload_id(upload_id) if upload_id else None
    upload_dir = (
        normalize_data_dir(data_dir)
        / "imports"
        / "packages"
        / WORKBENCH_UPLOADS_DIRNAME
    )
    upload_dir.mkdir(parents=True, exist_ok=True)

    destination = _available_upload_path(upload_dir, safe_name, requested_upload_id)
    payload = _read_upload_bytes(upload)
    with destination.open("xb") as handle:
        handle.write(payload)

    return PreparedUpload(
        original_filename=str(original_filename),
        safe_filename=safe_name,
        upload_id=destination.stem,
        path=destination,
        bytes_written=len(payload),
    )


def save_uploaded_zip(
    upload: UploadFileLike | BinaryIO,
    *,
    data_dir: str | Path = "data",
    upload_id: str | None = None,
) -> Path:
    """Save a ZIP upload and return the controlled path."""

    return prepare_zip_upload(
        upload,
        data_dir=data_dir,
        upload_id=upload_id,
    ).path


def _read_upload_bytes(upload: UploadFileLike | BinaryIO) -> bytes:
    if hasattr(upload, "getbuffer"):
        return bytes(upload.getbuffer())
    if hasattr(upload, "getvalue"):
        return bytes(upload.getvalue())
    if hasattr(upload, "seek"):
        upload.seek(0)
    payload = upload.read()
    if isinstance(payload, str):
        return payload.encode("utf-8")
    return bytes(payload)


def _safe_upload_id(value: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", value):
        raise ValueError("upload_id must be a simple local identifier")
    return value


def _available_upload_path(
    upload_dir: Path,
    safe_name: str,
    upload_id: str | None,
) -> Path:
    base_path = upload_dir / (
        f"{upload_id}_{safe_name}" if upload_id else safe_name
    )
    if not base_path.exists():
        return base_path

    stem = base_path.stem
    suffix = base_path.suffix
    counter = 2
    while True:
        candidate = upload_dir / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


__all__ = [
    "PreparedUpload",
    "WORKBENCH_UPLOADS_DIRNAME",
    "prepare_zip_upload",
    "safe_upload_filename",
    "save_uploaded_zip",
]
