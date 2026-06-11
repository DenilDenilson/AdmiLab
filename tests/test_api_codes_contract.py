from __future__ import annotations

from typing import Any

from admilab.api.app import create_app


def test_code_routes_are_registered() -> None:
    app = create_app()

    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/api/codes/encode" in paths
    assert "/api/codes/{code}/preview" in paths


def test_code_route_handlers_can_encode_and_preview_without_testclient() -> None:
    app = create_app()
    encode = _endpoint(app, "/api/codes/encode")
    preview = _endpoint(app, "/api/codes/{code}/preview")

    encoded = encode(_selection())
    result = preview(encoded["code"])

    assert encoded["code"].startswith("AD2-")
    assert result["ok"] is True
    assert result["university"]["id"] == "uni"
    assert result["exam"]["id"] == "matematica"
    assert result["total_questions"] == 40


def _endpoint(app: Any, path: str) -> Any:
    for route in app.routes:
        if getattr(route, "path", None) == path:
            return route.endpoint
    raise AssertionError(f"Route {path} not found")


def _selection() -> dict[str, Any]:
    return {
        "university": "uni",
        "exam_type": "matematica",
        "course_selections": [
            {"course": "algebra", "mode": "all_topics"},
            {
                "course": "geometria",
                "mode": "topic_range",
                "from_topic": "triangulos",
                "to_topic": "poligonos",
            },
            {"course": "trigonometria", "mode": "all_topics"},
        ],
    }
