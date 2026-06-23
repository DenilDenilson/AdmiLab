from __future__ import annotations

import re
import unicodedata
from html.parser import HTMLParser


def test_landing_copy_presents_public_academic_code_contract() -> None:
    from admilab.public_site import render_landing_form_html

    html = render_landing_form_html()
    text = _normalized_text(html)

    assert "AdmiLab" in html
    assert "simulacros personalizados por temas" in text
    assert "pdf" in text
    assert "codigo academico" in text
    assert "no es cupon" in text
    assert "no consume creditos" in text


def test_landing_references_only_allowed_public_browser_endpoints() -> None:
    from admilab.public_site import render_landing_form_html

    html = render_landing_form_html()
    api_refs = _api_references(html)

    assert "/api/catalog" in html
    assert "/api/codes/encode" in html
    assert "preview_url" in html or "/api/codes/" in html

    unexpected = [
        reference
        for reference in api_refs
        if not _is_allowed_public_browser_endpoint(reference)
    ]
    assert unexpected == []

    assert "/api/users" not in html
    assert "/api/generations/from-code" not in html
    assert "/api/generations/" not in html
    assert "/api/feedback" not in html
    assert "X-AdmiLab-Service-Token" not in html


def test_landing_accessibility_and_layout_contract() -> None:
    from admilab.public_site import render_landing_form_html

    html = render_landing_form_html()
    normalized = _normalized_text(html)

    assert re.search(r"<html\b[^>]*\blang=[\"']es[\"']", html, re.IGNORECASE)
    assert re.search(
        r"<meta\b[^>]*\bname=[\"']viewport[\"'][^>]*>",
        html,
        re.IGNORECASE,
    )

    labels = _labels_by_control(html)
    assert "Universidad" in labels.get("university", "")
    assert "Examen" in labels.get("exam", "")
    assert _contains_any(normalized, ["Cursos y temas", "Seleccion academica"])

    assert _contains_any(
        html,
        [
            'role="status"',
            "role='status'",
            'role="region"',
            "role='region'",
            "aria-live",
        ],
    )
    assert ":focus-visible" in html or "focus-visible" in html
    assert _button_texts(html)
    assert all(text.strip() for text in _button_texts(html))


def test_landing_does_not_depend_on_external_frontend_frameworks() -> None:
    from admilab.public_site import render_landing_form_html

    html = render_landing_form_html()
    lowered = html.lower()

    assert "<script src=" not in lowered
    assert "react" not in lowered
    assert "vue" not in lowered
    assert "svelte" not in lowered
    assert "bootstrap" not in lowered
    assert "tailwind" not in lowered
    assert "cdn.jsdelivr" not in lowered
    assert "unpkg.com" not in lowered


def test_landing_names_catalog_and_code_generation_states() -> None:
    from admilab.public_site import render_landing_form_html

    html = render_landing_form_html()
    normalized = _normalized_text(html)

    assert _contains_any(normalized, ["cargando catalogo", "cargando el catalogo"])
    assert _contains_any(
        normalized,
        ["error de catalogo", "error al cargar catalogo", "no se pudo cargar"],
    )
    assert _contains_any(
        normalized,
        ["catalogo vacio", "catalogo sin universidades", "no hay universidades"],
    )
    assert _contains_any(
        normalized,
        ["universidad sin examenes", "no hay examenes disponibles"],
    )
    assert _contains_any(normalized, ["generando codigo", "preparando codigo"])
    assert _contains_any(
        normalized,
        ["error de encode", "error al generar codigo", "no se pudo generar"],
    )
    assert _contains_any(normalized, ["codigo generado", "codigo academico generado"])


def test_explicit_topics_uses_checkbox_multiselect_with_summary_and_validation() -> None:
    from admilab.public_site import render_landing_form_html

    html = render_landing_form_html()
    normalized = _normalized_text(html)

    assert "explicit_topics" in html
    assert _contains_any(
        html,
        [
            'type="checkbox"',
            "type='checkbox'",
            ".type = 'checkbox'",
            '.type = "checkbox"',
        ],
    )
    assert _contains_any(
        normalized,
        ["lista desplegable", "multiseleccion", "multiselect", "aria-expanded"],
    )
    assert _contains_any(
        normalized,
        ["temas seleccionados", "tema seleccionado", "seleccionados"],
    )
    assert _contains_any(
        normalized,
        ["al menos un tema", "selecciona un tema", "elige un tema"],
    )
    assert re.search(r"\btopics\b", html)
    assert "checked" in html
    assert "node.querySelector('.from_topic').value" not in html


def test_encode_payload_is_academic_topics_only() -> None:
    from admilab.public_site import render_landing_form_html

    html = render_landing_form_html()

    assert re.search(r"\btopics\b", html)
    for field in [
        "user_id",
        "credits",
        "permission",
        "question_ids",
        "selected_questions",
        "bank_question_id",
    ]:
        assert _js_payload_key_absent(html, field), field


def test_preview_uses_preview_url_and_falls_back_to_local_summary() -> None:
    from admilab.public_site import render_landing_form_html

    html = render_landing_form_html()
    normalized = _normalized_text(html)

    assert "preview_url" in html
    assert re.search(r"fetch\s*\([^)]*preview_url", html, re.IGNORECASE | re.DOTALL)
    assert _contains_any(normalized, ["resumen local", "resumen de tu seleccion"])
    assert _contains_any(
        normalized,
        ["preview no disponible", "si el preview falla", "no se pudo cargar preview"],
    )
    assert _contains_any(normalized, ["universidad", "examen", "cursos", "modo"])
    assert "warnings" in html or "advertencias" in normalized


def test_telegram_placeholder_and_contact_stay_inside_public_scope() -> None:
    from admilab.public_site import render_landing_form_html

    html = render_landing_form_html()
    normalized = _normalized_text(html)

    assert "telegram" in normalized
    assert _contains_any(
        normalized,
        [
            "cuando el bot este disponible",
            "cuando telegram este disponible",
            "proximamente",
            "aun no esta listo",
        ],
    )
    assert "bot ya esta listo" not in normalized
    assert "disponible ahora" not in normalized
    assert "/api/feedback" not in html
    assert "X-AdmiLab-Service-Token" not in html


def test_landing_does_not_expose_internal_bank_or_pdf_download_surface() -> None:
    from admilab.public_site import render_landing_form_html

    html = render_landing_form_html()
    lowered = html.lower()

    for forbidden in [
        "/api/users",
        "/api/generations/from-code",
        "/api/generations/",
        "/files/main",
        "/files/answer-key",
        ".sqlite",
        "taxonomy/",
        "src/",
        "data/",
        "image_path",
        "source_path",
        "bank_question",
        "question_ids",
        "selected_questions",
        "traceback",
        "x-admilab-service-token",
    ]:
        assert forbidden not in lowered


def test_landing_route_is_registered() -> None:
    from admilab.api.app import create_app

    app = create_app()
    paths = {route.path for route in app.routes if hasattr(route, "path")}

    assert "/" in paths


class _LabelParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._label_stack: list[dict[str, object]] = []
        self.labels: dict[str, str] = {}
        self.buttons: list[str] = []
        self._button_depth = 0
        self._button_chunks: list[str] = []

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        attrs_by_name = {name: value or "" for name, value in attrs}
        if tag == "label":
            self._label_stack.append(
                {"for": attrs_by_name.get("for"), "chunks": []}
            )
            return
        if self._label_stack and tag in {"input", "select", "textarea"}:
            control_id = attrs_by_name.get("id") or attrs_by_name.get("name")
            if control_id:
                self._label_stack[-1]["for"] = control_id
        if tag == "button":
            self._button_depth += 1
            self._button_chunks = []

    def handle_endtag(self, tag: str) -> None:
        if tag == "label" and self._label_stack:
            label = self._label_stack.pop()
            control_id = label["for"]
            chunks = label["chunks"]
            if isinstance(control_id, str) and isinstance(chunks, list):
                self.labels[control_id] = " ".join(str(chunk) for chunk in chunks)
        if tag == "button" and self._button_depth:
            self.buttons.append(" ".join(self._button_chunks))
            self._button_depth -= 1
            self._button_chunks = []

    def handle_data(self, data: str) -> None:
        if self._label_stack:
            chunks = self._label_stack[-1]["chunks"]
            if isinstance(chunks, list):
                chunks.append(data.strip())
        if self._button_depth:
            self._button_chunks.append(data.strip())


def _labels_by_control(html: str) -> dict[str, str]:
    parser = _LabelParser()
    parser.feed(html)
    return parser.labels


def _button_texts(html: str) -> list[str]:
    parser = _LabelParser()
    parser.feed(html)
    return [re.sub(r"\s+", " ", text).strip() for text in parser.buttons]


def _api_references(html: str) -> set[str]:
    return set(re.findall(r"['\"`](/api/[A-Za-z0-9_./${}-]+)", html))


def _is_allowed_public_browser_endpoint(reference: str) -> bool:
    if reference in {"/api/catalog", "/api/codes/encode"}:
        return True
    if not reference.startswith("/api/codes/") or not reference.endswith("/preview"):
        return False
    parts = reference.split("/")
    return len(parts) == 5 and parts[3] not in {"", "encode"}


def _js_payload_key_absent(html: str, field: str) -> bool:
    quoted_key = re.compile(rf"['\"]{re.escape(field)}['\"]\s*:")
    bare_key = re.compile(rf"\b{re.escape(field)}\s*:")
    return quoted_key.search(html) is None and bare_key.search(html) is None


def _contains_any(value: str, options: list[str]) -> bool:
    normalized_value = _normalized_text(value)
    return any(_normalized_text(option) in normalized_value for option in options)


def _normalized_text(value: str) -> str:
    without_accents = "".join(
        character
        for character in unicodedata.normalize("NFKD", value)
        if not unicodedata.combining(character)
    )
    return re.sub(r"\s+", " ", without_accents).lower()
