from __future__ import annotations


def test_landing_form_contains_public_api_calls_only() -> None:
    from admilab.public_site import render_landing_form_html

    html = render_landing_form_html()

    assert "AdmiLab" in html
    assert "/api/catalog" in html
    assert "/api/codes/encode" in html
    assert "/api/codes/" in html
    assert "/api/generations/from-code" not in html
    assert "telegram" not in html.lower()


def test_landing_route_is_registered() -> None:
    from admilab.api.app import create_app

    app = create_app()
    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/" in paths
