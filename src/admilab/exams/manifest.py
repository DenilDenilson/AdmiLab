"""Manifest persistence for local exam generation."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .models import ExamManifest, ExamMessage


@dataclass
class ExamManifestWriteResult:
    """JSON-ready result for writing an exam manifest."""

    manifest_path: str | None = None
    errors: list[ExamMessage] = field(default_factory=list)
    warnings: list[ExamMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "manifest_path": self.manifest_path,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def write_exam_manifest(
    manifest: ExamManifest | dict[str, Any],
    manifest_path: str | Path | None = None,
) -> ExamManifestWriteResult:
    """Write an internal exam manifest as stable JSON."""

    payload = _manifest_to_dict(manifest)
    resolved_path = _resolve_manifest_path(payload, manifest_path)
    result = ExamManifestWriteResult(manifest_path=resolved_path)

    if payload is None:
        result.errors.append(
            _error(
                "manifest_invalid",
                "manifest must be an ExamManifest or dict",
                "manifest",
            )
        )
        return result

    if _is_blank(resolved_path):
        result.errors.append(
            _error(
                "manifest_path_required",
                "manifest_path is required",
                "manifest_path",
            )
        )
        return result

    path = Path(str(resolved_path))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as handle:
            json.dump(
                payload,
                handle,
                ensure_ascii=True,
                indent=2,
                sort_keys=True,
            )
            handle.write("\n")
    except (OSError, TypeError, ValueError) as exc:
        result.errors.append(
            _error(
                "manifest_write_failed",
                f"exam manifest could not be written: {exc}",
                "manifest_path",
            )
        )

    return result


def save_exam_manifest(
    manifest: ExamManifest | dict[str, Any],
    manifest_path: str | Path | None = None,
) -> ExamManifestWriteResult:
    """Alias for write_exam_manifest."""

    return write_exam_manifest(manifest, manifest_path=manifest_path)


def _manifest_to_dict(manifest: ExamManifest | dict[str, Any]) -> dict[str, Any] | None:
    if isinstance(manifest, ExamManifest):
        return manifest.to_dict()
    if isinstance(manifest, dict):
        return _json_ready(manifest)
    if hasattr(manifest, "to_dict"):
        data = manifest.to_dict()
        if isinstance(data, dict):
            return _json_ready(data)
    return None


def _resolve_manifest_path(
    payload: dict[str, Any] | None,
    manifest_path: str | Path | None,
) -> str | None:
    if manifest_path is not None:
        return str(manifest_path)
    if payload is None:
        return None
    value = payload.get("manifest_path")
    if value is None:
        return None
    return str(value)


def _json_ready(value: Any) -> Any:
    if hasattr(value, "to_dict"):
        return _json_ready(value.to_dict())
    if isinstance(value, dict):
        return {str(key): _json_ready(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_ready(item) for item in value]
    if isinstance(value, Path):
        return str(value)
    return value


def _is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _error(code: str, message: str, field_name: str) -> ExamMessage:
    return ExamMessage(
        severity="error",
        code=code,
        message=message,
        field=field_name,
    )


__all__ = [
    "ExamManifestWriteResult",
    "save_exam_manifest",
    "write_exam_manifest",
]
