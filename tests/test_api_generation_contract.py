from __future__ import annotations

from typing import Any

from admilab.api.app import create_app


def test_generation_route_is_registered() -> None:
    app = create_app()

    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/api/generations/from-code" in paths


def _endpoint(app: Any, path: str) -> Any:
    for route in app.routes:
        if getattr(route, "path", None) == path:
            return route.endpoint
    raise AssertionError(f"Route {path} not found")
