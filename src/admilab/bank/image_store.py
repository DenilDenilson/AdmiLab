"""Approved-bank image storage helpers."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import BankMessage


APPROVED_IMAGES_DIRNAME = "images"
DEFAULT_APPROVED_IMAGE_NAME = "question.png"


@dataclass
class BankImageStoreResult:
    """JSON-ready result for storing one approved candidate image."""

    candidate_id: str | None = None
    external_id: str | None = None
    source_image_path: str | None = None
    bank_image_path: str | None = None
    original_image_path: str | None = None
    review_current_image_path: str | None = None
    image_sha256: str | None = None
    errors: list[BankMessage] = field(default_factory=list)
    warnings: list[BankMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "candidate_id": self.candidate_id,
            "external_id": self.external_id,
            "source_image_path": self.source_image_path,
            "bank_image_path": self.bank_image_path,
            "original_image_path": self.original_image_path,
            "review_current_image_path": self.review_current_image_path,
            "image_sha256": self.image_sha256,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def store_approved_candidate_image(
    candidate: dict[str, Any],
    data_dir: str | Path = "data",
) -> BankImageStoreResult:
    """Validate and copy one candidate image into data/approved/images."""

    result = BankImageStoreResult(
        candidate_id=_optional_text(candidate.get("candidate_id")),
        external_id=_optional_text(candidate.get("external_id")),
        original_image_path=_original_image_path(candidate),
        review_current_image_path=_review_current_image_path(candidate),
    )

    source_path_text = _first_image_path(candidate)
    if _is_blank(source_path_text):
        result.errors.append(
            _error(
                "bank_image_path_missing",
                "candidate image path is required",
                "current_image_path",
            )
        )
        return result

    source_path = _resolve_image_path(str(source_path_text), data_dir)
    result.source_image_path = str(source_path)
    if not source_path.is_file():
        result.errors.append(
            _error(
                "bank_image_not_found",
                f"candidate image does not exist: {source_path_text}",
                "current_image_path",
            )
        )
        return result

    if not _validate_image_file(source_path, result.errors):
        return result

    try:
        image_bytes = source_path.read_bytes()
    except OSError as exc:
        result.errors.append(
            _error(
                "bank_image_read_failed",
                f"candidate image could not be read: {exc}",
                "current_image_path",
            )
        )
        return result

    image_sha256 = hashlib.sha256(image_bytes).hexdigest()
    safe_basename = _safe_basename(source_path.name)
    bank_images_dir = Path(data_dir) / "approved" / APPROVED_IMAGES_DIRNAME
    bank_image_path = bank_images_dir / f"{image_sha256}_{safe_basename}"

    try:
        bank_images_dir.mkdir(parents=True, exist_ok=True)
        bank_image_path.write_bytes(image_bytes)
    except OSError as exc:
        result.errors.append(
            _error(
                "bank_image_write_failed",
                f"approved image could not be written: {exc}",
                "bank_image_path",
            )
        )
        return result

    result.bank_image_path = str(bank_image_path)
    result.image_sha256 = image_sha256
    return result


def _resolve_image_path(image_path: str, data_dir: str | Path) -> Path:
    path = Path(image_path)
    if path.is_absolute() or path.exists():
        return path

    data_root = Path(data_dir)
    data_relative_path = data_root / path
    if data_relative_path.exists():
        return data_relative_path

    if path.parts and path.parts[0] == data_root.name:
        project_relative_path = data_root.parent.joinpath(*path.parts)
        if project_relative_path.exists():
            return project_relative_path

    return data_relative_path


def _validate_image_file(
    path: Path,
    errors: list[BankMessage],
) -> bool:
    try:
        from PIL import Image, UnidentifiedImageError
    except ModuleNotFoundError:
        errors.append(
            _error(
                "pillow_unavailable",
                "Pillow is required to validate approved images",
                "current_image_path",
            )
        )
        return False

    try:
        with Image.open(path) as image:
            image.load()
    except (OSError, SyntaxError, UnidentifiedImageError, ValueError) as exc:
        errors.append(
            _error(
                "bank_image_invalid",
                f"candidate image cannot be opened: {exc}",
                "current_image_path",
            )
        )
        return False

    return True


def _first_image_path(candidate: dict[str, Any]) -> str | None:
    for field_name in ("current_image_path", "image_path", "original_image_path"):
        value = _optional_text(candidate.get(field_name))
        if not _is_blank(value):
            return value
    return None


def _original_image_path(candidate: dict[str, Any]) -> str | None:
    return _optional_text(
        candidate.get("original_image_path") or candidate.get("image_path")
    )


def _review_current_image_path(candidate: dict[str, Any]) -> str | None:
    return _optional_text(
        candidate.get("current_image_path")
        or candidate.get("image_path")
        or candidate.get("original_image_path")
    )


def _safe_basename(name: str) -> str:
    basename = Path(name).name.strip().lstrip(".")
    if not basename:
        basename = DEFAULT_APPROVED_IMAGE_NAME
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", basename)
    safe = safe.strip("._-")
    return safe or DEFAULT_APPROVED_IMAGE_NAME


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def _is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _error(code: str, message: str, field: str) -> BankMessage:
    return BankMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "APPROVED_IMAGES_DIRNAME",
    "BankImageStoreResult",
    "store_approved_candidate_image",
]
