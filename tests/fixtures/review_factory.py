"""Helpers for human-review contract tests."""

from __future__ import annotations

import copy
import dataclasses
import json
from pathlib import Path
from typing import Any

from tests.fixtures.package_factory import (
    CORRUPT_IMAGE_BYTES,
    TEST_IMPORT_ID,
    TINY_PNG_BYTES,
    assert_no_approved_files,
    load_json,
    sha256_hex,
)


REVIEWER_ALIAS = "mary"


def data_dir(tmp_path: Path) -> Path:
    return tmp_path / "data"


def candidate_import_dir(
    tmp_path: Path,
    import_id: str = TEST_IMPORT_ID,
) -> Path:
    return data_dir(tmp_path) / "candidates" / import_id


def reviewed_import_dir(
    tmp_path: Path,
    import_id: str = TEST_IMPORT_ID,
) -> Path:
    return data_dir(tmp_path) / "reviewed" / import_id


def candidates_file(
    tmp_path: Path,
    import_id: str = TEST_IMPORT_ID,
) -> Path:
    return candidate_import_dir(tmp_path, import_id) / "candidates.json"


def reviewed_candidates_file(
    tmp_path: Path,
    import_id: str = TEST_IMPORT_ID,
) -> Path:
    return reviewed_import_dir(tmp_path, import_id) / "reviewed_candidates.json"


def review_report_file(
    tmp_path: Path,
    import_id: str = TEST_IMPORT_ID,
) -> Path:
    return reviewed_import_dir(tmp_path, import_id) / "review_report.json"


def review_images_dir(
    tmp_path: Path,
    import_id: str = TEST_IMPORT_ID,
) -> Path:
    return reviewed_import_dir(tmp_path, import_id) / "images"


def write_review_taxonomy(tmp_path: Path) -> Path:
    taxonomy_path = tmp_path / "taxonomy" / "uni.yaml"
    taxonomy_path.parent.mkdir(parents=True, exist_ok=True)
    taxonomy_path.write_text(
        "\n".join(
            [
                "schema_version: 1",
                "university:",
                "  id: uni",
                "  name: Universidad Nacional de Ingenieria",
                "difficulty_levels:",
                "  - id: basico",
                "    name: Basico",
                "  - id: intermedio",
                "    name: Intermedio",
                "  - id: avanzado",
                "    name: Avanzado",
                "courses:",
                "  matematica:",
                "    name: Matematica",
                "    topics:",
                "      algebra:",
                "        name: Algebra",
                "        subtopics:",
                "          ecuaciones:",
                "            name: Ecuaciones",
                "          funciones:",
                "            name: Funciones",
                "      geometria:",
                "        name: Geometria",
                "        subtopics:",
                "          triangulos:",
                "            name: Triangulos",
                "  fisica:",
                "    name: Fisica",
                "    topics:",
                "      cinematica:",
                "        name: Cinematica",
                "        subtopics:",
                "          mru:",
                "            name: MRU",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return taxonomy_path


def candidate_record(
    tmp_path: Path,
    *,
    import_id: str = TEST_IMPORT_ID,
    external_id: str = "q001",
    question_number: int = 1,
    review_status: str = "pending",
    course: str | None = "matematica",
    topic: str | None = "algebra",
    subtopic: str | None = "ecuaciones",
    difficulty: str | None = "intermedio",
    correct_answer: str | None = "A",
    image_bytes: bytes = TINY_PNG_BYTES,
    include_image: bool = True,
) -> dict[str, Any]:
    image_sha256 = sha256_hex(image_bytes)
    image_name = f"{image_sha256}_{external_id}.png"
    image_path = candidate_import_dir(tmp_path, import_id) / "images" / image_name
    if include_image:
        image_path.parent.mkdir(parents=True, exist_ok=True)
        image_path.write_bytes(image_bytes)

    return {
        "candidate_id": f"{import_id}-{external_id}",
        "import_id": import_id,
        "external_id": external_id,
        "source_name": "UNI sample exam",
        "source_type": "exam",
        "university": "UNI",
        "license_status": "needs_review",
        "question_number": question_number,
        "question_year": 2024,
        "exam_period": "2024-I",
        "course": course,
        "topic": topic,
        "subtopic": subtopic,
        "difficulty": difficulty,
        "correct_answer": correct_answer,
        "image_path": str(image_path),
        "original_image_filename": f"{external_id}.png",
        "image_sha256": image_sha256,
        "statement": "Pregunta auxiliar de prueba.",
        "alternatives": ["A", "B", "C", "D", "E"],
        "solution": "Solucion auxiliar.",
        "extraction_confidence": 0.95,
        "classification_confidence": 0.9,
        "classification_reason": "Coincide con la taxonomia fixture.",
        "review_status": review_status,
        "flags": [],
        "validation_errors": [],
        "validation_warnings": [],
        "created_at": "2026-05-30T12:00:00+00:00",
        "updated_at": "2026-05-30T12:00:00+00:00",
    }


def as_reviewed_candidate(
    candidate: dict[str, Any],
    *,
    review_status: str | None = None,
    reviewed_by: str | None = None,
    review_notes: str | None = None,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    reviewed = copy.deepcopy(candidate)
    original_image_path = candidate.get("image_path")
    reviewed.update(
        {
            "original_image_path": original_image_path,
            "current_image_path": original_image_path,
            "current_image_sha256": candidate.get("image_sha256"),
            "review_notes": review_notes,
            "review_errors": [],
            "review_warnings": [],
            "image_replacements": [],
            "reviewed_at": None,
            "reviewed_by": reviewed_by,
        }
    )
    if review_status is not None:
        reviewed["review_status"] = review_status
    if extra:
        reviewed.update(extra)
    return reviewed


def write_candidate_workspace(
    tmp_path: Path,
    *,
    candidates: list[dict[str, Any]] | None = None,
    import_id: str = TEST_IMPORT_ID,
) -> list[dict[str, Any]]:
    records = candidates if candidates is not None else [candidate_record(tmp_path)]
    path = candidates_file(tmp_path, import_id)
    write_json(path, records)
    return records


def write_existing_reviews(
    tmp_path: Path,
    reviews: list[dict[str, Any]],
    *,
    import_id: str = TEST_IMPORT_ID,
) -> Path:
    path = reviewed_candidates_file(tmp_path, import_id)
    write_json(path, reviews)
    return path


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=True, indent=2, sort_keys=True)
        handle.write("\n")


def write_replacement_upload(
    tmp_path: Path,
    *,
    filename: str = "replacement.png",
    contents: bytes = TINY_PNG_BYTES,
) -> Path:
    upload_path = tmp_path / "uploads" / filename
    upload_path.parent.mkdir(parents=True, exist_ok=True)
    upload_path.write_bytes(contents)
    return upload_path


def object_to_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if dataclasses.is_dataclass(value):
        return dataclasses.asdict(value)
    raise AssertionError("Expected a dict, dataclass, or object with to_dict().")


def result_to_dict(value: Any) -> dict[str, Any]:
    return object_to_dict(value)


def normalize_candidate_list(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, list):
        return [object_to_dict(item) for item in value]
    payload = object_to_dict(value)
    candidates = payload.get("candidates")
    if isinstance(candidates, list):
        return [object_to_dict(item) for item in candidates]
    raise AssertionError("Expected a candidate list or a result with candidates.")


def option_ids(options: list[Any]) -> list[str]:
    ids: list[str] = []
    for option in options:
        if isinstance(option, dict):
            option_id = option.get("id")
        else:
            option_id = option
        ids.append(str(option_id))
    return ids


def all_review_text(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=True, sort_keys=True).lower()


def call_list_candidate_imports(data_root: Path) -> list[str]:
    from admilab.review.candidate_loader import list_candidate_imports

    try:
        return list_candidate_imports(data_dir=data_root)
    except TypeError as exc:
        raise AssertionError(
            "list_candidate_imports must accept keyword-only data_dir."
        ) from exc


def call_load_candidate_import(data_root: Path, import_id: str = TEST_IMPORT_ID) -> dict[str, Any]:
    from admilab.review.candidate_loader import load_candidate_import

    try:
        return result_to_dict(load_candidate_import(data_dir=data_root, import_id=import_id))
    except TypeError as exc:
        raise AssertionError(
            "load_candidate_import must accept keyword-only data_dir and import_id."
        ) from exc


def call_merge_candidate_reviews(
    imported_candidates: list[dict[str, Any]],
    existing_reviews: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    from admilab.review.candidate_loader import merge_candidate_reviews

    try:
        return normalize_candidate_list(
            merge_candidate_reviews(
                imported_candidates=imported_candidates,
                existing_reviews=existing_reviews,
            )
        )
    except TypeError as exc:
        raise AssertionError(
            "merge_candidate_reviews must accept keyword-only imported_candidates "
            "and existing_reviews."
        ) from exc


def call_load_taxonomy_options(taxonomy_path: Path) -> dict[str, Any]:
    from admilab.review.taxonomy_options import load_taxonomy_options

    try:
        return result_to_dict(load_taxonomy_options(taxonomy_path=taxonomy_path))
    except TypeError as exc:
        raise AssertionError(
            "load_taxonomy_options must accept keyword-only taxonomy_path."
        ) from exc


def call_validate_review(candidate: dict[str, Any], taxonomy_path: Path) -> dict[str, Any]:
    from admilab.review.review_validator import validate_review

    try:
        return result_to_dict(validate_review(candidate, taxonomy_path=taxonomy_path))
    except TypeError as exc:
        raise AssertionError(
            "validate_review must accept candidate and keyword-only taxonomy_path."
        ) from exc


def call_build_review_report(
    reviewed_candidates: list[dict[str, Any]],
    *,
    import_id: str = TEST_IMPORT_ID,
) -> dict[str, Any]:
    from admilab.review.review_report import build_review_report

    try:
        return result_to_dict(
            build_review_report(
                import_id=import_id,
                reviewed_candidates=reviewed_candidates,
            )
        )
    except TypeError as exc:
        raise AssertionError(
            "build_review_report must accept keyword-only import_id and "
            "reviewed_candidates."
        ) from exc


def call_save_reviewed_candidates(
    reviewed_candidates: list[dict[str, Any]],
    *,
    data_root: Path,
    import_id: str = TEST_IMPORT_ID,
    reviewed_by: str = REVIEWER_ALIAS,
) -> dict[str, Any]:
    from admilab.review.review_storage import save_reviewed_candidates

    try:
        return result_to_dict(
            save_reviewed_candidates(
                reviewed_candidates=reviewed_candidates,
                data_dir=data_root,
                import_id=import_id,
                reviewed_by=reviewed_by,
            )
        )
    except TypeError as exc:
        raise AssertionError(
            "save_reviewed_candidates must accept keyword-only reviewed_candidates, "
            "data_dir, import_id, and reviewed_by."
        ) from exc


def call_load_reviewed_candidates(
    *,
    data_root: Path,
    import_id: str = TEST_IMPORT_ID,
) -> list[dict[str, Any]]:
    from admilab.review.review_storage import load_reviewed_candidates

    try:
        return normalize_candidate_list(
            load_reviewed_candidates(data_dir=data_root, import_id=import_id)
        )
    except TypeError as exc:
        raise AssertionError(
            "load_reviewed_candidates must accept keyword-only data_dir and import_id."
        ) from exc


def call_replace_candidate_image(
    candidate: dict[str, Any],
    replacement_path: Path,
    *,
    data_root: Path,
    import_id: str = TEST_IMPORT_ID,
    replacement_reason: str = "Recorte corregido.",
    replaced_by: str = REVIEWER_ALIAS,
) -> dict[str, Any]:
    from admilab.review.image_replacement import replace_candidate_image

    try:
        return result_to_dict(
            replace_candidate_image(
                candidate=candidate,
                replacement_path=replacement_path,
                data_dir=data_root,
                import_id=import_id,
                replacement_reason=replacement_reason,
                replaced_by=replaced_by,
            )
        )
    except TypeError as exc:
        raise AssertionError(
            "replace_candidate_image must accept keyword-only candidate, "
            "replacement_path, data_dir, import_id, replacement_reason, and "
            "replaced_by."
        ) from exc


__all__ = [
    "CORRUPT_IMAGE_BYTES",
    "REVIEWER_ALIAS",
    "TEST_IMPORT_ID",
    "TINY_PNG_BYTES",
    "all_review_text",
    "as_reviewed_candidate",
    "assert_no_approved_files",
    "call_build_review_report",
    "call_list_candidate_imports",
    "call_load_candidate_import",
    "call_load_reviewed_candidates",
    "call_load_taxonomy_options",
    "call_merge_candidate_reviews",
    "call_replace_candidate_image",
    "call_save_reviewed_candidates",
    "call_validate_review",
    "candidate_record",
    "candidates_file",
    "data_dir",
    "load_json",
    "object_to_dict",
    "option_ids",
    "review_images_dir",
    "review_report_file",
    "reviewed_candidates_file",
    "reviewed_import_dir",
    "sha256_hex",
    "write_candidate_workspace",
    "write_existing_reviews",
    "write_replacement_upload",
    "write_review_taxonomy",
]
