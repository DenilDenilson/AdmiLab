"""Output paths for local exam generation."""

from __future__ import annotations

import re
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .models import ExamMessage


DEFAULT_EXAM_OUTPUT_DIR = "data/generated"
EXAM_PDF_FILENAME = "exam.pdf"
EXAM_MANIFEST_FILENAME = "manifest.json"
GENERATION_ID_PATTERN = re.compile(r"^exam_\d{8}T\d{6}Z_[A-Za-z0-9]+$")
_SAFE_GENERATION_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


@dataclass
class ExamOutputPathsResult:
    """JSON-ready result for exam output path preparation."""

    generation_id: str | None = None
    output_dir: str | None = None
    generation_dir: str | None = None
    output_pdf_path: str | None = None
    manifest_path: str | None = None
    errors: list[ExamMessage] = field(default_factory=list)
    warnings: list[ExamMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "generation_id": self.generation_id,
            "output_dir": self.output_dir,
            "generation_dir": self.generation_dir,
            "output_pdf_path": self.output_pdf_path,
            "manifest_path": self.manifest_path,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def generate_exam_generation_id() -> str:
    """Generate a readable unique-ish exam generation id."""

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    short_random = secrets.token_hex(3)
    return f"exam_{timestamp}_{short_random}"


def prepare_exam_output_paths(
    output_dir: str | Path = DEFAULT_EXAM_OUTPUT_DIR,
    *,
    generation_id: str | None = None,
) -> ExamOutputPathsResult:
    """Create an exam output directory and return its planned file paths."""

    explicit_generation_id = generation_id is not None
    output_root = Path(output_dir)
    result = ExamOutputPathsResult(
        generation_id=generation_id,
        output_dir=str(output_root),
    )

    for _attempt in range(10):
        current_generation_id = generation_id or generate_exam_generation_id()
        invalid_message = _validate_generation_id(current_generation_id)
        if invalid_message is not None:
            result.errors.append(
                _error("generation_id_invalid", invalid_message, "generation_id")
            )
            return result

        generation_dir = output_root / current_generation_id
        result.generation_id = current_generation_id
        result.generation_dir = str(generation_dir)
        result.output_pdf_path = str(generation_dir / EXAM_PDF_FILENAME)
        result.manifest_path = str(generation_dir / EXAM_MANIFEST_FILENAME)

        if generation_dir.exists():
            if explicit_generation_id:
                result.errors.append(
                    _error(
                        "generation_exists",
                        f"generation directory already exists: {generation_dir}",
                        "generation_id",
                    )
                )
                return result
            generation_id = None
            continue

        try:
            generation_dir.mkdir(parents=True, exist_ok=False)
        except OSError as exc:
            result.errors.append(
                _error(
                    "generation_dir_create_failed",
                    f"generation directory could not be created: {exc}",
                    "generation_dir",
                )
            )
        return result

    result.errors.append(
        _error(
            "generation_id_collision",
            "could not generate a unique generation_id",
            "generation_id",
        )
    )
    return result


def prepare_exam_output(
    output_dir: str | Path = DEFAULT_EXAM_OUTPUT_DIR,
    *,
    generation_id: str | None = None,
) -> ExamOutputPathsResult:
    """Alias for preparing exam output paths."""

    return prepare_exam_output_paths(output_dir, generation_id=generation_id)


def _validate_generation_id(generation_id: str | None) -> str | None:
    if generation_id is None or not generation_id.strip():
        return "generation_id is required"
    if generation_id in {".", ".."}:
        return "generation_id must be a simple directory name"
    if "/" in generation_id or "\\" in generation_id:
        return "generation_id must not contain path separators"
    if _SAFE_GENERATION_ID_PATTERN.fullmatch(generation_id) is None:
        return "generation_id must be a simple directory name"
    return None


def _error(code: str, message: str, field_name: str) -> ExamMessage:
    return ExamMessage(
        severity="error",
        code=code,
        message=message,
        field=field_name,
    )


__all__ = [
    "DEFAULT_EXAM_OUTPUT_DIR",
    "EXAM_MANIFEST_FILENAME",
    "EXAM_PDF_FILENAME",
    "GENERATION_ID_PATTERN",
    "ExamOutputPathsResult",
    "generate_exam_generation_id",
    "prepare_exam_output",
    "prepare_exam_output_paths",
]
