"""Load reviewed candidates for human review."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from json import JSONDecodeError
from pathlib import Path
from typing import Any

from .review_models import ReviewMessage, ReviewedCandidate


REVIEWED_CANDIDATES_FILENAME = "reviewed_candidates.json"

_IMPORTED_FIELD_NAMES = (
    "candidate_id",
    "import_id",
    "external_id",
    "source_name",
    "source_type",
    "university",
    "license_status",
    "question_number",
    "question_year",
    "exam_period",
    "image_path",
    "original_image_filename",
    "image_sha256",
    "statement",
    "alternatives",
    "solution",
    "extraction_confidence",
    "classification_confidence",
    "classification_reason",
    "created_at",
)

_REVIEW_FIELD_NAMES = (
    "course",
    "topic",
    "subtopic",
    "difficulty",
    "correct_answer",
    "review_status",
    "review_notes",
    "review_errors",
    "review_warnings",
    "flags",
    "image_replacements",
    "reviewed_at",
    "reviewed_by",
    "updated_at",
)


@dataclass
class ReviewStateLoadResult:
    """JSON-ready result for loading review state in memory."""

    import_id: str
    reviewed_candidates: list[dict[str, Any]] = field(default_factory=list)
    errors: list[ReviewMessage] = field(default_factory=list)
    warnings: list[ReviewMessage] = field(default_factory=list)
    existing_review_loaded: bool = False

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "import_id": self.import_id,
            "reviewed_candidates": list(self.reviewed_candidates),
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
            "existing_review_loaded": self.existing_review_loaded,
        }


def load_review_state(
    *,
    imported_candidates: list[dict[str, Any]],
    data_dir: str | Path = "data",
    import_id: str,
) -> ReviewStateLoadResult:
    """Load existing reviews and merge them with imported candidates."""

    result = ReviewStateLoadResult(import_id=import_id)
    existing_reviews, errors, warnings, loaded = _read_reviewed_candidates_file(
        data_dir=data_dir,
        import_id=import_id,
    )
    result.errors.extend(errors)
    result.warnings.extend(warnings)
    result.existing_review_loaded = loaded
    result.reviewed_candidates = merge_reviewed_candidates(
        imported_candidates=imported_candidates,
        existing_reviews=existing_reviews,
    )
    return result


def load_reviewed_candidates(
    *,
    data_dir: str | Path = "data",
    import_id: str,
) -> list[dict[str, Any]]:
    """Load persisted reviewed candidates if the review file exists."""

    existing_reviews, _errors, _warnings, _loaded = _read_reviewed_candidates_file(
        data_dir=data_dir,
        import_id=import_id,
    )
    return existing_reviews


def merge_reviewed_candidates(
    *,
    imported_candidates: list[dict[str, Any]],
    existing_reviews: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Merge imported candidates with existing review decisions by candidate_id."""

    existing_by_candidate_id = {
        review["candidate_id"]: review
        for review in existing_reviews or []
        if isinstance(review, dict) and not _is_blank(review.get("candidate_id"))
    }

    return [
        _merge_candidate_with_review(
            imported_candidate,
            existing_by_candidate_id.get(imported_candidate.get("candidate_id")),
        )
        for imported_candidate in imported_candidates
        if isinstance(imported_candidate, dict)
    ]


def reviewed_candidate_from_import(
    candidate: dict[str, Any],
) -> ReviewedCandidate:
    """Create a base review record from one imported candidate."""

    image_path = _optional_text(candidate.get("image_path"))
    return ReviewedCandidate(
        candidate_id=str(candidate.get("candidate_id", "")),
        import_id=str(candidate.get("import_id", "")),
        external_id=str(candidate.get("external_id", "")),
        source_name=_optional_text(candidate.get("source_name")),
        source_type=_optional_text(candidate.get("source_type")),
        university=_optional_text(candidate.get("university")),
        license_status=_optional_text(candidate.get("license_status")),
        question_number=candidate.get("question_number"),
        question_year=candidate.get("question_year"),
        exam_period=_optional_text(candidate.get("exam_period")),
        course=_optional_text(candidate.get("course")),
        topic=_optional_text(candidate.get("topic")),
        subtopic=_optional_text(candidate.get("subtopic")),
        difficulty=_optional_text(candidate.get("difficulty")),
        correct_answer=_optional_text(candidate.get("correct_answer")),
        image_path=image_path,
        original_image_path=image_path,
        current_image_path=image_path,
        original_image_filename=_optional_text(
            candidate.get("original_image_filename")
        ),
        image_sha256=_optional_text(candidate.get("image_sha256")),
        current_image_sha256=_optional_text(candidate.get("image_sha256")),
        statement=_optional_text(candidate.get("statement")),
        alternatives=candidate.get("alternatives"),
        solution=_optional_text(candidate.get("solution")),
        extraction_confidence=candidate.get("extraction_confidence"),
        classification_confidence=candidate.get("classification_confidence"),
        classification_reason=_optional_text(
            candidate.get("classification_reason")
        ),
        review_status="pending",
        flags=_list_or_empty(candidate.get("flags")),
        created_at=_optional_text(candidate.get("created_at")),
        updated_at=_optional_text(candidate.get("updated_at")),
        original_candidate=dict(candidate),
    )


def _read_reviewed_candidates_file(
    *,
    data_dir: str | Path,
    import_id: str,
) -> tuple[
    list[dict[str, Any]],
    list[ReviewMessage],
    list[ReviewMessage],
    bool,
]:
    reviewed_path = (
        Path(data_dir)
        / "reviewed"
        / import_id
        / REVIEWED_CANDIDATES_FILENAME
    )
    if not reviewed_path.is_file():
        return [], [], [], False

    try:
        payload = json.loads(reviewed_path.read_text(encoding="utf-8"))
    except UnicodeDecodeError as exc:
        return (
            [],
            [
                _error(
                    "reviewed_candidates_not_utf8",
                    f"reviewed_candidates.json must be UTF-8 text: {exc}",
                    REVIEWED_CANDIDATES_FILENAME,
                )
            ],
            [],
            True,
        )
    except OSError as exc:
        return (
            [],
            [
                _error(
                    "reviewed_candidates_unreadable",
                    f"reviewed_candidates.json could not be read: {exc}",
                    REVIEWED_CANDIDATES_FILENAME,
                )
            ],
            [],
            True,
        )
    except JSONDecodeError as exc:
        return (
            [],
            [
                _error(
                    "reviewed_candidates_invalid_json",
                    f"reviewed_candidates.json is not valid JSON: {exc.msg}",
                    REVIEWED_CANDIDATES_FILENAME,
                )
            ],
            [],
            True,
        )

    if not isinstance(payload, list):
        return (
            [],
            [
                _error(
                    "reviewed_candidates_not_list",
                    "reviewed_candidates.json must contain a JSON list",
                    REVIEWED_CANDIDATES_FILENAME,
                )
            ],
            [],
            True,
        )

    reviews: list[dict[str, Any]] = []
    warnings: list[ReviewMessage] = []
    for index, item in enumerate(payload):
        if isinstance(item, dict):
            reviews.append(item)
        else:
            warnings.append(
                _warning(
                    "reviewed_candidate_not_object",
                    f"reviewed_candidates[{index}] must be a JSON object",
                    f"reviewed_candidates[{index}]",
                )
            )

    return reviews, [], warnings, True


def _merge_candidate_with_review(
    imported_candidate: dict[str, Any],
    existing_review: dict[str, Any] | None,
) -> dict[str, Any]:
    merged = reviewed_candidate_from_import(imported_candidate).to_dict()
    existing_review = existing_review or {}

    for field_name in _REVIEW_FIELD_NAMES:
        if field_name in existing_review:
            merged[field_name] = existing_review[field_name]

    extra_fields = {
        key: value
        for key, value in existing_review.items()
        if key not in merged
    }
    merged.update(extra_fields)

    image_path = _optional_text(imported_candidate.get("image_path"))
    merged["image_path"] = image_path
    merged["original_image_path"] = image_path
    merged["current_image_path"] = _current_image_path(
        imported_image_path=image_path,
        existing_review=existing_review,
    )
    if merged["current_image_path"] == image_path:
        merged["current_image_sha256"] = _optional_text(
            imported_candidate.get("image_sha256")
        )
    elif "current_image_sha256" in existing_review:
        merged["current_image_sha256"] = existing_review["current_image_sha256"]

    original_candidate = dict(imported_candidate)
    if extra_fields:
        original_candidate["existing_review_extra_fields"] = dict(extra_fields)
    merged["original_candidate"] = original_candidate

    for field_name in _IMPORTED_FIELD_NAMES:
        if field_name in imported_candidate:
            merged[field_name] = imported_candidate[field_name]

    return merged


def _current_image_path(
    *,
    imported_image_path: str | None,
    existing_review: dict[str, Any],
) -> str | None:
    current_image_path = _optional_text(existing_review.get("current_image_path"))
    if not current_image_path:
        return imported_image_path

    replacements = existing_review.get("image_replacements")
    if isinstance(replacements, list) and replacements:
        return current_image_path

    previous_original = _optional_text(existing_review.get("original_image_path"))
    previous_image = _optional_text(existing_review.get("image_path"))
    if current_image_path not in {previous_original, previous_image}:
        return current_image_path

    return imported_image_path


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


def _list_or_empty(value: Any) -> list[Any]:
    if isinstance(value, list):
        return list(value)
    return []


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
    "REVIEWED_CANDIDATES_FILENAME",
    "ReviewStateLoadResult",
    "load_review_state",
    "load_reviewed_candidates",
    "merge_reviewed_candidates",
    "reviewed_candidate_from_import",
]
