from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


_SAFE_GENERATION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
_FILE_FIELDS = {
    "main": "main_pdf_path",
    "answer-key": "answer_key_pdf_path",
}


def resolve_generated_file(
    generation_id: str,
    *,
    file_kind: str,
    generated_dir: str | Path,
) -> Path:
    generation_id_text = _safe_generation_id(generation_id)
    field_name = _FILE_FIELDS.get(file_kind)
    if field_name is None:
        raise ValueError("generated file kind must be main or answer-key")

    root = Path(generated_dir).resolve()
    generation_dir = (root / generation_id_text).resolve()
    _require_within(generation_dir, root)

    manifest_path = generation_dir / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"generation manifest does not exist: {generation_id}")

    manifest = _read_manifest(manifest_path)
    raw_path = manifest.get(field_name)
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise FileNotFoundError(f"generation file is not registered: {file_kind}")

    file_path = Path(raw_path).resolve()
    _require_within(file_path, root)
    if not file_path.is_file():
        raise FileNotFoundError(f"generation file does not exist: {file_kind}")
    return file_path


def _safe_generation_id(value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("generation_id is required")
    text = value.strip()
    if text in {".", ".."} or _SAFE_GENERATION_ID.fullmatch(text) is None:
        raise ValueError("generation_id is not safe")
    return text


def _read_manifest(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        payload = json.load(handle)
    if isinstance(payload, dict):
        return payload
    raise ValueError("generation manifest must be a mapping")


def _require_within(path: Path, root: Path) -> None:
    if not path.is_relative_to(root):
        raise ValueError("generation file is outside generated directory")
