from __future__ import annotations

from typing import Any

from admilab.api.app import create_app


def test_feedback_route_is_registered() -> None:
    app = create_app()

    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/api/feedback" in paths


def test_feedback_handler_records_feedback_without_testclient(
    tmp_path: Any,
    monkeypatch: Any,
) -> None:
    monkeypatch.setenv("ADMILAB_PUBLIC_DB_PATH", str(tmp_path / "public.sqlite"))
    app = create_app()
    feedback = _endpoint(app, "/api/feedback")

    response = feedback(
        {
            "generation_id": "exam_20260609T120000Z_feedback",
            "category": "bug",
            "message": "La pregunta 3 se ve borrosa.",
        }
    )

    assert response["feedback"]["category"] == "bug"
    assert response["feedback"]["message"] == "La pregunta 3 se ve borrosa."


def _endpoint(app: Any, path: str) -> Any:
    for route in app.routes:
        if getattr(route, "path", None) == path:
            return route.endpoint
    raise AssertionError(f"Route {path} not found")
