"""Image validation helpers for imported question packages."""

from __future__ import annotations

import hashlib
import io
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image, UnidentifiedImageError

from .report import ValidationMessage
from .zip_safety import validate_zip_file, validate_zip_member_name


@dataclass
class ImageValidationResult:
    """Validation result for one image referenced from questions.json."""

    image_filename: str
    image_sha256: str | None = None
    image_format: str | None = None
    width: int | None = None
    height: int | None = None
    errors: list[ValidationMessage] = field(default_factory=list)
    warnings: list[ValidationMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "image_filename": self.image_filename,
            "image_sha256": self.image_sha256,
            "image_format": self.image_format,
            "width": self.width,
            "height": self.height,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def validate_image_in_zip(
    zip_path: str | Path,
    image_filename: str,
) -> ImageValidationResult:
    """Validate that a ZIP member exists as a readable image file."""

    result = ImageValidationResult(image_filename=image_filename)

    image_bytes, errors = read_image_bytes_from_zip(zip_path, image_filename)
    if errors:
        result.errors.extend(errors)
        return result

    if image_bytes is None:
        result.errors.append(
            _image_error(
                "image_bytes_missing",
                image_filename,
                "Image bytes could not be read",
            )
        )
        return result

    result.image_sha256 = calculate_sha256(image_bytes)
    result.errors.extend(_verify_image_bytes(image_bytes, image_filename, result))
    return result


def image_exists_in_zip(
    zip_path: str | Path,
    image_filename: str,
) -> tuple[bool, list[ValidationMessage]]:
    """Return whether an image filename exists as a file entry in a ZIP."""

    errors = _validate_image_lookup(zip_path, image_filename)
    if errors:
        return False, errors

    try:
        with zipfile.ZipFile(zip_path) as archive:
            info = archive.getinfo(image_filename)
            if info.is_dir():
                return (
                    False,
                    [
                        _image_error(
                            "image_entry_is_directory",
                            image_filename,
                            "Image filename points to a directory",
                        )
                    ],
                )
    except KeyError:
        return (
            False,
            [
                _image_error(
                    "image_missing",
                    image_filename,
                    "Image filename does not exist in ZIP",
                )
            ],
        )
    except (OSError, RuntimeError, zipfile.BadZipFile) as exc:
        return (
            False,
            [
                _image_error(
                    "image_zip_read_failed",
                    image_filename,
                    f"Could not inspect image in ZIP: {exc}",
                )
            ],
        )

    return True, []


def read_image_bytes_from_zip(
    zip_path: str | Path,
    image_filename: str,
) -> tuple[bytes | None, list[ValidationMessage]]:
    """Read original image bytes from a ZIP member without extracting it."""

    exists, errors = image_exists_in_zip(zip_path, image_filename)
    if not exists:
        return None, errors

    try:
        with zipfile.ZipFile(zip_path) as archive:
            return archive.read(image_filename), []
    except (KeyError, OSError, RuntimeError, zipfile.BadZipFile) as exc:
        return (
            None,
            [
                _image_error(
                    "image_read_failed",
                    image_filename,
                    f"Could not read image bytes from ZIP: {exc}",
                )
            ],
        )


def calculate_sha256(contents: bytes) -> str:
    """Return a SHA-256 hex digest for original image bytes."""

    return hashlib.sha256(contents).hexdigest()


def _validate_image_lookup(
    zip_path: str | Path,
    image_filename: str,
) -> list[ValidationMessage]:
    if not isinstance(image_filename, str) or not image_filename.strip():
        return [
            _image_error(
                "image_filename_invalid",
                repr(image_filename),
                "Image filename must be a non-empty string",
            )
        ]

    errors = list(validate_zip_member_name(image_filename))
    errors.extend(validate_zip_file(zip_path))
    return errors


def _verify_image_bytes(
    image_bytes: bytes,
    image_filename: str,
    result: ImageValidationResult,
) -> list[ValidationMessage]:
    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            result.image_format = image.format
            result.width, result.height = image.size
            image.load()
    except (OSError, SyntaxError, ValueError, UnidentifiedImageError) as exc:
        return [
            _image_error(
                "image_invalid",
                image_filename,
                f"Image could not be opened by Pillow: {exc}",
            )
        ]

    return []


def _image_error(
    code: str,
    image_filename: str,
    message: str,
) -> ValidationMessage:
    return ValidationMessage(
        severity="error",
        code=code,
        message=f"{message}: {image_filename}",
        field="image_filename",
    )


__all__ = [
    "ImageValidationResult",
    "calculate_sha256",
    "image_exists_in_zip",
    "read_image_bytes_from_zip",
    "validate_image_in_zip",
]
