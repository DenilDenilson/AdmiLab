"""Load reviewed candidates for approved-bank imports."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from json import JSONDecodeError
from pathlib import Path
from typing import Any

from .models import BankMessage


REVIEWED_CANDIDATES_FILENAME = "reviewed_candidates.json"
_IMPORT_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")


@dataclass
class ReviewedImportLoadResult:
    """JSON-ready result for loading reviewed candidates for the bank."""

    import_id: str
    reviewed_candidates: list[dict[str, Any]] = field(default_factory=list)
    approved_candidates: list[dict[str, Any]] = field(default_factory=list)
    skipped_candidates: list[dict[str, Any]] = field(default_factory=list)
    errors: list[BankMessage] = field(default_factory=list)
    warnings: list[BankMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "import_id": self.import_id,
            "reviewed_candidates": [
                dict(candidate) for candidate in self.reviewed_candidates
            ],
            "approved_candidates": [
                dict(candidate) for candidate in self.approved_candidates
            ],
            "skipped_candidates": [
                dict(candidate) for candidate in self.skipped_candidates
            ],
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def list_reviewed_imports(data_dir: str | Path = "data") -> list[str]:
    """List reviewed import ids that have reviewed_candidates.json."""

    reviewed_dir = Path(data_dir) / "reviewed"
    if not reviewed_dir.is_dir():
        return []

    import_ids: list[str] = []
    try:
        children = list(reviewed_dir.iterdir())
    except OSError:
        return []

    for child in children:
        if not child.is_dir():
            continue
        if not _is_safe_import_id(child.name):
            continue
        if (child / REVIEWED_CANDIDATES_FILENAME).is_file():
            import_ids.append(child.name)

    return sorted(import_ids)


def load_reviewed_candidates_for_bank(
    data_dir: str | Path = "data",
    import_id: str | None = None,
) -> ReviewedImportLoadResult:
    """Load reviewed candidates and separate approved from non-approved."""

    result = ReviewedImportLoadResult(
        import_id=import_id if isinstance(import_id, str) else ""
    )
    try:
        safe_import_id = _safe_import_id(import_id)
    except ValueError as exc:
        result.errors.append(
            _error("invalid_import_id", str(exc), "import_id")
        )
        return result

    result.import_id = safe_import_id
    reviewed_path = (
        Path(data_dir)
        / "reviewed"
        / safe_import_id
        / REVIEWED_CANDIDATES_FILENAME
    )
    if not reviewed_path.is_file():
        result.errors.append(
            _error(
                "reviewed_candidates_missing",
                "reviewed_candidates.json was not found",
                REVIEWED_CANDIDATES_FILENAME,
            )
        )
        return result

    payload = _load_json_file(reviewed_path, result)
    if payload is None:
        return result

    if not isinstance(payload, list):
        result.errors.append(
            _error(
                "reviewed_candidates_not_list",
                "reviewed_candidates.json must contain a JSON list",
                REVIEWED_CANDIDATES_FILENAME,
            )
        )
        return result

    reviewed_candidates: list[dict[str, Any]] = []
    for index, item in enumerate(payload):
        if isinstance(item, dict):
            reviewed_candidates.append(item)
            continue
        result.warnings.append(
            _warning(
                "reviewed_candidate_not_object",
                f"reviewed_candidates[{index}] must be a JSON object",
                f"reviewed_candidates[{index}]",
            )
        )

    result.reviewed_candidates = reviewed_candidates
    result.approved_candidates = [
        dict(candidate)
        for candidate in reviewed_candidates
        if candidate.get("review_status") == "approved"
    ]
    result.skipped_candidates = [
        dict(candidate)
        for candidate in reviewed_candidates
        if candidate.get("review_status") != "approved"
    ]
    return result


def _load_json_file(
    path: Path,
    result: ReviewedImportLoadResult,
) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError as exc:
        result.errors.append(
            _error(
                "reviewed_candidates_not_utf8",
                f"reviewed_candidates.json must be UTF-8 text: {exc}",
                REVIEWED_CANDIDATES_FILENAME,
            )
        )
    except OSError as exc:
        result.errors.append(
            _error(
                "reviewed_candidates_unreadable",
                f"reviewed_candidates.json could not be read: {exc}",
                REVIEWED_CANDIDATES_FILENAME,
            )
        )
    except JSONDecodeError as exc:
        result.errors.append(
            _error(
                "reviewed_candidates_invalid_json",
                f"reviewed_candidates.json is not valid JSON: {exc.msg}",
                REVIEWED_CANDIDATES_FILENAME,
            )
        )
    return None


def _safe_import_id(import_id: str) -> str:
    if not isinstance(import_id, str):
        raise ValueError("import_id must be a string")

    safe_import_id = import_id.strip()
    if safe_import_id != import_id:
        raise ValueError("import_id must be a simple directory name")

    if not _is_safe_import_id(safe_import_id):
        raise ValueError("import_id must be a simple directory name")

    return safe_import_id


def _is_safe_import_id(import_id: str) -> bool:
    if import_id in {"", ".", ".."}:
        return False
    if "/" in import_id or "\\" in import_id:
        return False
    return bool(_IMPORT_ID_PATTERN.fullmatch(import_id))


def _error(code: str, message: str, field: str) -> BankMessage:
    return BankMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


def _warning(code: str, message: str, field: str) -> BankMessage:
    return BankMessage(
        severity="warning",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "REVIEWED_CANDIDATES_FILENAME",
    "ReviewedImportLoadResult",
    "list_reviewed_imports",
    "load_reviewed_candidates_for_bank",
]
