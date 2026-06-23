"""Helpers for question-bank model contract tests."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path
from typing import Any

from tests.fixtures.package_factory import (
    CORRUPT_IMAGE_BYTES,
    TINY_PNG_BYTES,
    sha256_hex,
)


TEST_BANK_IMPORT_ID = "test-import-20260530T120000Z"
TEST_IMPORT_ID = "test-import"
TEST_BANK_QUESTION_ID = f"{TEST_IMPORT_ID}:candidate-q001"
REVIEWED_CANDIDATES_FILENAME = "reviewed_candidates.json"


def object_to_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "to_dict"):
        return value.to_dict()
    if dataclasses.is_dataclass(value):
        return dataclasses.asdict(value)
    raise AssertionError("Expected a dict, dataclass, or object with to_dict().")


def bank_question_kwargs(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "id": None,
        "bank_question_id": TEST_BANK_QUESTION_ID,
        "import_id": TEST_IMPORT_ID,
        "candidate_id": "candidate-q001",
        "external_id": "q001",
        "source_name": "UNI sample exam",
        "source_type": "exam",
        "source_path": "data/raw/uni-sample.pdf",
        "source_url": None,
        "institution": "UNI",
        "university": "UNI",
        "question_number": 1,
        "question_year": 2024,
        "exam_period": "2024-I",
        "course": "matematica",
        "topic": "algebra",
        "subtopic": "ecuaciones",
        "difficulty": "intermedio",
        "correct_answer": "A",
        "has_correct_answer": True,
        "bank_image_path": "data/approved/images/abc123_q001.png",
        "original_image_path": "data/candidates/test-import/images/original_q001.png",
        "review_current_image_path": "data/reviewed/test-import/images/reviewed_q001.png",
        "image_sha256": "abc123",
        "statement": "Pregunta auxiliar.",
        "alternatives": ["A", "B", "C", "D", "E"],
        "solution": "Solucion auxiliar.",
        "review_status": "approved",
        "bank_status": "active",
        "reviewed_at": "2026-05-30T12:00:00+00:00",
        "reviewed_by": "mary",
        "license_status": "needs_review",
        "legal_notes": "Pendiente de revision comercial.",
        "created_at": "2026-05-30T12:05:00+00:00",
        "updated_at": "2026-05-30T12:05:00+00:00",
        "synced_at": "2026-05-30T12:05:00+00:00",
    }
    data.update(overrides)
    return data


def bank_filters_kwargs(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "university": "UNI",
        "course": "matematica",
        "topic": "",
        "subtopic": None,
        "difficulty": "intermedio",
        "source_name": "UNI sample exam",
        "source_type": "",
        "question_year": 2024,
        "exam_period": "",
        "has_correct_answer": False,
        "license_status": "needs_review",
        "limit": 20,
        "offset": 0,
    }
    data.update(overrides)
    return data


def data_dir(tmp_path: Path) -> Path:
    return tmp_path / "data"


def reviewed_import_dir(
    tmp_path: Path,
    import_id: str = TEST_IMPORT_ID,
) -> Path:
    return data_dir(tmp_path) / "reviewed" / import_id


def reviewed_candidates_file(
    tmp_path: Path,
    import_id: str = TEST_IMPORT_ID,
) -> Path:
    return reviewed_import_dir(tmp_path, import_id) / REVIEWED_CANDIDATES_FILENAME


def reviewed_candidate(
    external_id: str = "q001",
    *,
    import_id: str = TEST_IMPORT_ID,
    review_status: str = "approved",
    question_number: int = 1,
    current_image_path: str = "data/reviewed/test-import/images/q001.png",
    **overrides: Any,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "candidate_id": f"candidate-{external_id}",
        "import_id": import_id,
        "external_id": external_id,
        "source_name": "UNI sample exam",
        "source_type": "exam",
        "university": "UNI",
        "question_number": question_number,
        "question_year": 2024,
        "exam_period": "2024-I",
        "course": "matematica",
        "topic": "algebra",
        "subtopic": "ecuaciones",
        "difficulty": "intermedio",
        "correct_answer": "A",
        "current_image_path": current_image_path,
        "original_image_path": "data/candidates/test-import/images/q001.png",
        "review_status": review_status,
        "reviewed_at": "2026-05-30T12:00:00+00:00",
        "reviewed_by": "mary",
        "license_status": "needs_review",
    }
    data.update(overrides)
    return data


def write_reviewed_candidates(
    tmp_path: Path,
    candidates: list[dict[str, Any]],
    *,
    import_id: str = TEST_IMPORT_ID,
) -> Path:
    path = reviewed_candidates_file(tmp_path, import_id)
    write_json(path, candidates)
    return path


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=True, indent=2, sort_keys=True)
        handle.write("\n")


def all_bank_text(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=True, sort_keys=True).lower()


def bank_db_path(tmp_path: Path) -> Path:
    return data_dir(tmp_path) / "approved" / "question_bank.sqlite"


def approved_images_dir(tmp_path: Path) -> Path:
    return data_dir(tmp_path) / "approved" / "images"


def write_bank_image(
    tmp_path: Path,
    relative_path: str,
    *,
    contents: bytes = TINY_PNG_BYTES,
) -> Path:
    path = tmp_path / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(contents)
    return path


def sqlite_question_row(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "bank_question_id": TEST_BANK_QUESTION_ID,
        "import_id": TEST_IMPORT_ID,
        "candidate_id": "candidate-q001",
        "external_id": "q001",
        "source_name": "UNI sample exam",
        "source_type": "exam",
        "source_path": "data/raw/uni-sample.pdf",
        "source_url": None,
        "institution": "UNI",
        "university": "UNI",
        "question_number": "1",
        "question_year": 2024,
        "exam_period": "2024-I",
        "course": "matematica",
        "topic": "algebra",
        "subtopic": "ecuaciones",
        "difficulty": "intermedio",
        "correct_answer": "A",
        "has_correct_answer": 1,
        "bank_image_path": "data/approved/images/abc123_q001.png",
        "original_image_path": "data/candidates/test-import/images/original_q001.png",
        "review_current_image_path": "data/reviewed/test-import/images/reviewed_q001.png",
        "image_sha256": "abc123",
        "statement": "Pregunta auxiliar.",
        "alternatives_json": '["A", "B", "C", "D", "E"]',
        "solution": "Solucion auxiliar.",
        "review_status": "approved",
        "bank_status": "active",
        "reviewed_at": "2026-05-30T12:00:00+00:00",
        "reviewed_by": "mary",
        "license_status": "needs_review",
        "legal_notes": "Pendiente de revision comercial.",
        "source_payload_json": "{}",
        "created_at": "2026-05-30T12:05:00+00:00",
        "updated_at": "2026-05-30T12:05:00+00:00",
        "synced_at": "2026-05-30T12:05:00+00:00",
    }
    data.update(overrides)
    return data


def write_bank_taxonomy(tmp_path: Path) -> Path:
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
                "      geometria:",
                "        name: Geometria",
                "        subtopics:",
                "          triangulos:",
                "            name: Triangulos",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return taxonomy_path


__all__ = [
    "TEST_BANK_IMPORT_ID",
    "TEST_BANK_QUESTION_ID",
    "TEST_IMPORT_ID",
    "CORRUPT_IMAGE_BYTES",
    "TINY_PNG_BYTES",
    "all_bank_text",
    "approved_images_dir",
    "bank_db_path",
    "bank_filters_kwargs",
    "bank_question_kwargs",
    "data_dir",
    "object_to_dict",
    "reviewed_candidate",
    "reviewed_candidates_file",
    "reviewed_import_dir",
    "sha256_hex",
    "sqlite_question_row",
    "write_bank_taxonomy",
    "write_bank_image",
    "write_json",
    "write_reviewed_candidates",
]
