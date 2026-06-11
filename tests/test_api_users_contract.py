from __future__ import annotations

from typing import Any

from admilab.api.app import create_app


def test_user_routes_are_registered() -> None:
    app = create_app()

    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/api/users" in paths
    assert "/api/users/{user_id}/credits" in paths


def test_user_handlers_can_create_user_and_return_balance_without_testclient(
    tmp_path: Any,
    monkeypatch: Any,
) -> None:
    monkeypatch.setenv("ADMILAB_PUBLIC_DB_PATH", str(tmp_path / "public.sqlite"))
    app = create_app()
    create_user = _endpoint(app, "/api/users")
    credits = _endpoint(app, "/api/users/{user_id}/credits")

    response = create_user(
        {
            "provider": "telegram",
            "provider_user_id": "tg-200",
            "display_name": "Dnl",
        }
    )
    balance = credits(response["user"]["id"])

    assert response["user"]["credits"] == 7
    assert balance["balance"] == 7


def _endpoint(app: Any, path: str) -> Any:
    for route in app.routes:
        if getattr(route, "path", None) == path:
            return route.endpoint
    raise AssertionError(f"Route {path} not found")
