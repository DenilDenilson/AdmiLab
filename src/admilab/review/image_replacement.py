"""Replace reviewed candidate images with traceability."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

from .review_models import ImageReplacementEvent, ReviewMessage


DEFAULT_REPLACEMENT_FILENAME = "replacement.png"
_IMPORT_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


@dataclass
class ImageReplacementResult:
    """JSON-ready result for one image replacement attempt."""

    candidate: dict[str, Any]
    event: ImageReplacementEvent | None = None
    new_image_path: str | None = None
    errors: list[ReviewMessage] = field(default_factory=list)
    warnings: list[ReviewMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "candidate": dict(self.candidate),
            "event": self.event.to_dict() if self.event is not None else None,
            "new_image_path": self.new_image_path,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def replace_candidate_image(
    candidate: dict[str, Any],
    replacement_path: str | Path | None = None,
    *,
    replacement_bytes: bytes | None = None,
    filename: str | None = None,
    data_dir: str | Path = "data",
    import_id: str,
    replacement_reason: str | None = None,
    replaced_by: str | None = None,
) -> ImageReplacementResult:
    """Validate and copy a replacement image for one reviewed candidate."""

    safe_import_id = _safe_import_id(import_id)
    result = ImageReplacementResult(candidate=dict(candidate))
    image_bytes, source_name = _replacement_bytes(
        replacement_path=replacement_path,
        replacement_bytes=replacement_bytes,
        filename=filename,
        errors=result.errors,
    )
    if image_bytes is None:
        return result

    if not _validate_image_bytes(image_bytes, result.errors):
        return result

    image_sha256 = hashlib.sha256(image_bytes).hexdigest()
    safe_basename = _safe_basename(source_name)
    reviewed_images_dir = Path(data_dir) / "reviewed" / safe_import_id / "images"
    new_image_path = reviewed_images_dir / f"{image_sha256}_{safe_basename}"

    try:
        reviewed_images_dir.mkdir(parents=True, exist_ok=True)
        new_image_path.write_bytes(image_bytes)
    except OSError as exc:
        result.errors.append(
            _error(
                "replacement_image_write_failed",
                f"replacement image could not be written: {exc}",
                "replacement_path",
            )
        )
        return result

    previous_image_path = _current_image_path(candidate)
    original_image_path = _original_image_path(candidate)
    event = ImageReplacementEvent(
        replaced_at=_now_utc(),
        replaced_by=replaced_by,
        original_image_path=original_image_path,
        previous_image_path=previous_image_path,
        new_image_path=str(new_image_path),
        new_image_sha256=image_sha256,
        replacement_reason=replacement_reason,
    )

    updated_candidate = dict(candidate)
    replacements = _existing_replacements(candidate)
    replacements.append(event.to_dict())
    updated_candidate["original_image_path"] = original_image_path
    updated_candidate["current_image_path"] = str(new_image_path)
    updated_candidate["current_image_sha256"] = image_sha256
    updated_candidate["image_replacements"] = replacements

    result.candidate = updated_candidate
    result.event = event
    result.new_image_path = str(new_image_path)
    return result


def _replacement_bytes(
    *,
    replacement_path: str | Path | None,
    replacement_bytes: bytes | None,
    filename: str | None,
    errors: list[ReviewMessage],
) -> tuple[bytes | None, str]:
    if replacement_bytes is not None:
        if not isinstance(replacement_bytes, bytes):
            errors.append(
                _error(
                    "replacement_bytes_invalid",
                    "replacement_bytes must be bytes",
                    "replacement_bytes",
                )
            )
            return None, filename or DEFAULT_REPLACEMENT_FILENAME
        return replacement_bytes, filename or _filename_from_path(replacement_path)

    if replacement_path is None:
        errors.append(
            _error(
                "replacement_image_missing",
                "replacement image path or bytes are required",
                "replacement_path",
            )
        )
        return None, filename or DEFAULT_REPLACEMENT_FILENAME

    path = Path(replacement_path)
    if not path.is_file():
        errors.append(
            _error(
                "replacement_image_not_found",
                f"replacement image does not exist: {path}",
                "replacement_path",
            )
        )
        return None, filename or path.name

    try:
        return path.read_bytes(), filename or path.name
    except OSError as exc:
        errors.append(
            _error(
                "replacement_image_unreadable",
                f"replacement image could not be read: {exc}",
                "replacement_path",
            )
        )
        return None, filename or path.name


def _validate_image_bytes(
    image_bytes: bytes,
    errors: list[ReviewMessage],
) -> bool:
    try:
        from PIL import Image, UnidentifiedImageError
    except ModuleNotFoundError:
        errors.append(
            _error(
                "pillow_unavailable",
                "Pillow is required to validate replacement images",
                "replacement_image",
            )
        )
        return False

    try:
        with Image.open(BytesIO(image_bytes)) as image:
            image.load()
    except (OSError, SyntaxError, UnidentifiedImageError, ValueError) as exc:
        errors.append(
            _error(
                "replacement_image_invalid",
                f"replacement image cannot be opened: {exc}",
                "replacement_image",
            )
        )
        return False

    return True


def _safe_basename(name: str) -> str:
    basename = Path(name).name.strip().lstrip(".")
    if not basename:
        basename = DEFAULT_REPLACEMENT_FILENAME
    safe = re.sub(r"[^A-Za-z0-9._-]+", "_", basename)
    safe = safe.strip("._-")
    return safe or DEFAULT_REPLACEMENT_FILENAME


def _safe_import_id(import_id: str) -> str:
    if not isinstance(import_id, str):
        raise ValueError("import_id must be a string")

    safe_import_id = import_id.strip()
    if safe_import_id != import_id:
        raise ValueError("import_id must be a simple directory name")

    if safe_import_id in {"", ".", ".."}:
        raise ValueError("import_id must be a simple directory name")

    if "/" in safe_import_id or "\\" in safe_import_id:
        raise ValueError("import_id must not contain path separators")

    if not _IMPORT_ID_PATTERN.fullmatch(safe_import_id):
        raise ValueError("import_id must be a simple directory name")

    return safe_import_id


def _filename_from_path(path: str | Path | None) -> str:
    if path is None:
        return DEFAULT_REPLACEMENT_FILENAME
    return Path(path).name or DEFAULT_REPLACEMENT_FILENAME


def _current_image_path(candidate: dict[str, Any]) -> str | None:
    current_image_path = candidate.get("current_image_path")
    if current_image_path is not None:
        return str(current_image_path)
    image_path = candidate.get("image_path")
    if image_path is not None:
        return str(image_path)
    return None


def _original_image_path(candidate: dict[str, Any]) -> str | None:
    original_image_path = candidate.get("original_image_path")
    if original_image_path is not None:
        return str(original_image_path)
    image_path = candidate.get("image_path")
    if image_path is not None:
        return str(image_path)
    return None


def _existing_replacements(candidate: dict[str, Any]) -> list[Any]:
    replacements = candidate.get("image_replacements")
    if isinstance(replacements, list):
        return list(replacements)
    return []


def _now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def _error(code: str, message: str, field: str) -> ReviewMessage:
    return ReviewMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "DEFAULT_REPLACEMENT_FILENAME",
    "ImageReplacementResult",
    "replace_candidate_image",
]
