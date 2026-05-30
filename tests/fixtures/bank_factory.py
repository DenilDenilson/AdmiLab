"""Helpers for question-bank model contract tests."""

from __future__ import annotations

import dataclasses
from typing import Any


TEST_BANK_IMPORT_ID = "test-import-20260530T120000Z"
TEST_IMPORT_ID = "test-import"
TEST_BANK_QUESTION_ID = f"{TEST_IMPORT_ID}:candidate-q001"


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


__all__ = [
    "TEST_BANK_IMPORT_ID",
    "TEST_BANK_QUESTION_ID",
    "TEST_IMPORT_ID",
    "bank_filters_kwargs",
    "bank_question_kwargs",
    "object_to_dict",
]
