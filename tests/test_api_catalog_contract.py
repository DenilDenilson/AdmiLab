from __future__ import annotations

from typing import Any

from fastapi.testclient import TestClient

from admilab.api.app import create_app


def test_catalog_endpoint_returns_public_catalog_shape() -> None:
    client = TestClient(create_app())

    response = client.get("/api/catalog")

    assert response.status_code == 200
    payload = response.json()
    assert isinstance(payload.get("universities"), list), payload

    uni = _entry_by_id(payload["universities"], "uni")
    exams = uni.get("exams")
    assert isinstance(exams, list), uni

    matematica = _entry_by_id(exams, "matematica")
    assert matematica.get("total_questions") == 40
    assert isinstance(matematica.get("courses"), list), matematica


def _entry_by_id(entries: list[Any], expected_id: str) -> dict[str, Any]:
    for entry in entries:
        if isinstance(entry, dict) and entry.get("id") == expected_id:
            return entry
    raise AssertionError(f"Expected entry with id {expected_id!r}: {entries!r}")
