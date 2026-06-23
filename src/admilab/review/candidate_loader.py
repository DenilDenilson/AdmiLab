"""Read candidate questions for human review."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from json import JSONDecodeError
from pathlib import Path
from typing import Any

from .review_models import ReviewMessage


REQUIRED_CANDIDATE_FIELDS = (
    "candidate_id",
    "import_id",
    "external_id",
    "review_status",
    "image_path",
)


@dataclass
class CandidateLoadResult:
    """JSON-ready result for loading one candidate import set."""

    import_id: str
    candidates: list[dict[str, Any]] = field(default_factory=list)
    errors: list[ReviewMessage] = field(default_factory=list)
    warnings: list[ReviewMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "import_id": self.import_id,
            "candidates": list(self.candidates),
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def list_candidate_imports(data_dir: str | Path = "data") -> list[str]:
    """List import IDs that have a candidates.json file."""

    candidates_dir = Path(data_dir) / "candidates"
    if not candidates_dir.is_dir():
        return []

    return sorted(
        child.name
        for child in candidates_dir.iterdir()
        if child.is_dir() and (child / "candidates.json").is_file()
    )


def load_candidates(
    import_id: str,
    data_dir: str | Path = "data",
) -> CandidateLoadResult:
    """Load and lightly validate candidates for one import ID."""

    result = CandidateLoadResult(import_id=import_id)
    import_dir = Path(data_dir) / "candidates" / import_id
    candidates_path = import_dir / "candidates.json"

    if not candidates_path.is_file():
        result.errors.append(
            _error(
                "candidates_json_missing",
                f"candidates.json does not exist for import_id: {import_id}",
                "candidates.json",
            )
        )
        return result

    try:
        payload = json.loads(candidates_path.read_text(encoding="utf-8"))
    except UnicodeDecodeError as exc:
        result.errors.append(
            _error(
                "candidates_json_not_utf8",
                f"candidates.json must be UTF-8 text: {exc}",
                "candidates.json",
            )
        )
        return result
    except OSError as exc:
        result.errors.append(
            _error(
                "candidates_json_unreadable",
                f"candidates.json could not be read: {exc}",
                "candidates.json",
            )
        )
        return result
    except JSONDecodeError as exc:
        result.errors.append(
            _error(
                "candidates_json_invalid",
                f"candidates.json is not valid JSON: {exc.msg}",
                "candidates.json",
            )
        )
        return result

    if not isinstance(payload, list):
        result.errors.append(
            _error(
                "candidates_json_not_list",
                "candidates.json must contain a JSON list",
                "candidates.json",
            )
        )
        return result

    for index, candidate in enumerate(payload):
        field_prefix = f"candidates[{index}]"
        if not isinstance(candidate, dict):
            result.errors.append(
                _error(
                    "candidate_not_object",
                    f"{field_prefix} must be a JSON object",
                    field_prefix,
                )
            )
            continue

        result.candidates.append(candidate)
        _validate_candidate_fields(
            candidate,
            index,
            import_id,
            import_dir,
            result.errors,
            result.warnings,
        )

    return result


def load_candidate_import(
    *,
    data_dir: str | Path = "data",
    import_id: str,
) -> CandidateLoadResult:
    """Load candidates and merge any existing review state."""

    result = load_candidates(import_id=import_id, data_dir=data_dir)
    if result.errors:
        return result

    from .review_storage import load_review_state

    review_state = load_review_state(
        imported_candidates=result.candidates,
        data_dir=data_dir,
        import_id=import_id,
    )
    result.candidates = review_state.reviewed_candidates
    result.errors.extend(review_state.errors)
    result.warnings.extend(review_state.warnings)
    return result


def merge_candidate_reviews(
    *,
    imported_candidates: list[dict[str, Any]],
    existing_reviews: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Merge imported candidates with existing review records."""

    from .review_storage import merge_reviewed_candidates

    return merge_reviewed_candidates(
        imported_candidates=imported_candidates,
        existing_reviews=existing_reviews,
    )


def _validate_candidate_fields(
    candidate: dict[str, Any],
    index: int,
    import_id: str,
    import_dir: Path,
    errors: list[ReviewMessage],
    warnings: list[ReviewMessage],
) -> None:
    field_prefix = f"candidates[{index}]"

    for field_name in REQUIRED_CANDIDATE_FIELDS:
        if _is_blank(candidate.get(field_name)):
            errors.append(
                _error(
                    "candidate_required_field_missing",
                    f"candidate field is required: {field_name}",
                    f"{field_prefix}.{field_name}",
                )
            )

    candidate_import_id = candidate.get("import_id")
    if not _is_blank(candidate_import_id) and candidate_import_id != import_id:
        warnings.append(
            _warning(
                "candidate_import_id_mismatch",
                (
                    "candidate import_id does not match selected import_id: "
                    f"{candidate_import_id}"
                ),
                f"{field_prefix}.import_id",
            )
        )

    image_path = candidate.get("image_path")
    if not _is_blank(image_path):
        _validate_image_path(str(image_path), import_dir, field_prefix, errors)


def _validate_image_path(
    image_path: str,
    import_dir: Path,
    field_prefix: str,
    errors: list[ReviewMessage],
) -> None:
    resolved_path = _resolve_image_path(image_path, import_dir)
    if not resolved_path.is_file():
        errors.append(
            _error(
                "candidate_image_missing",
                f"candidate image does not exist: {image_path}",
                f"{field_prefix}.image_path",
            )
        )
        return

    try:
        from PIL import Image, UnidentifiedImageError
    except ModuleNotFoundError:
        errors.append(
            _error(
                "pillow_unavailable",
                "Pillow is required to verify candidate images",
                f"{field_prefix}.image_path",
            )
        )
        return

    try:
        with Image.open(resolved_path) as image:
            image.load()
    except (OSError, SyntaxError, UnidentifiedImageError, ValueError) as exc:
        errors.append(
            _error(
                "candidate_image_unreadable",
                f"candidate image cannot be opened: {exc}",
                f"{field_prefix}.image_path",
            )
        )


def _resolve_image_path(image_path: str, import_dir: Path) -> Path:
    path = Path(image_path)
    if path.is_absolute() or path.exists():
        return path
    return import_dir / path


def _is_blank(value: Any) -> bool:
    return value is None or (isinstance(value, str) and not value.strip())


def _error(code: str, message: str, field: str) -> ReviewMessage:
    return ReviewMessage(
        severity="error",
        code=code,
        message=message,
        field=field,
    )


def _warning(code: str, message: str, field: str) -> ReviewMessage:
    return ReviewMessage(
        severity="warning",
        code=code,
        message=message,
        field=field,
    )


__all__ = [
    "CandidateLoadResult",
    "REQUIRED_CANDIDATE_FIELDS",
    "list_candidate_imports",
    "load_candidate_import",
    "load_candidates",
    "merge_candidate_reviews",
]
