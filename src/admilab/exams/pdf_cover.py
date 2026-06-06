"""Public cover page planning for generated exam PDFs."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from datetime import date, datetime
from pathlib import Path
import re
from typing import Any, Mapping

from .pdf_content import (
    DEFAULT_PDF_CONTENT_DIR,
    PDF_MOTIVATIONAL_PHRASES_FILENAME,
    load_pdf_cover_message,
    load_pdf_motivational_phrases,
    select_motivational_phrase,
)
from .pdf_layout import (
    A4_PORTRAIT_HEIGHT,
    A4_PORTRAIT_WIDTH,
    DEFAULT_PAGE_MARGIN,
)


COVER_LAYOUT_VERSION = "004e-public-cover-v1"
COVER_COLUMN_GAP = 0.0
MAX_VISIBLE_TOPIC_ITEMS = 4
KNOWN_UNIVERSITY_ACRONYMS = {
    "uni": "UNI",
}
TECHNICAL_PLACEHOLDERS = frozenset(
    (
        "",
        "none",
        "null",
        "undefined",
        "unknown",
        "n/a",
        "na",
        "sin_dato",
    )
)
BRAND = {
    "name": "AdmiLab",
    "site": "AdmiLab.pe",
}
THEME = {
    "ink": "#111827",
    "muted": "#4B5563",
    "accent": "#0F766E",
    "line": "#D1D5DB",
    "background": "#FFFFFF",
}


def build_public_cover_page(
    *,
    generation_id: str,
    request: Any,
    generated_at: Any | None = None,
    content_dir: str | Path = DEFAULT_PDF_CONTENT_DIR,
    random_seed: int | None = None,
) -> dict[str, Any]:
    """Build a serializable A4 portrait cover page plan.

    The result is intentionally a data model, not a rendered PDF page. Later PDF
    builders can consume the same sections and layout hints.
    """

    request_data = _object_to_dict(request)
    cover_content = load_pdf_cover_message(content_dir=content_dir)
    editorial_sections = _editorial_sections(cover_content.message)
    motivational = _load_optional_motivational_phrase(
        content_dir=content_dir,
        generation_id=generation_id,
        random_seed=random_seed,
    )

    sections = [
        _section("brand", None, [BRAND["name"], BRAND["site"]]),
        _summary_section(
            request_data=request_data,
            generation_id=generation_id,
            generated_at=generated_at,
        ),
        *editorial_sections,
    ]
    if motivational["phrase"] is not None:
        sections.append(
            _section(
                "motivational_phrase",
                "Frase",
                [motivational["phrase"]],
            )
        )

    warnings = [
        *_messages_to_dict(cover_content.warnings),
        *motivational["warnings"],
    ]
    text = _collect_section_text(sections)
    page = _cover_page_model()

    return {
        "cover_version": COVER_LAYOUT_VERSION,
        "page": page,
        "page_model": page,
        "brand": dict(BRAND),
        "theme": dict(THEME),
        "generation_id": str(generation_id),
        "code": _generation_code(generation_id),
        "sections": sections,
        "text": text,
        "editorial_content": {
            "cover_message": cover_content.message,
            "motivational_phrase": motivational["phrase"],
        },
        "warnings": warnings,
    }


def _cover_page_model() -> dict[str, Any]:
    margin = float(DEFAULT_PAGE_MARGIN)
    margins = {
        "top": margin,
        "right": margin,
        "bottom": margin,
        "left": margin,
    }
    usable_width = A4_PORTRAIT_WIDTH - margins["left"] - margins["right"]
    usable_height = A4_PORTRAIT_HEIGHT - margins["top"] - margins["bottom"]
    column = {
        "name": "main",
        "rect": {
            "x": margins["left"],
            "y": margins["top"],
            "width": usable_width,
            "height": usable_height,
        },
    }
    return {
        "width": A4_PORTRAIT_WIDTH,
        "height": A4_PORTRAIT_HEIGHT,
        "size": [A4_PORTRAIT_WIDTH, A4_PORTRAIT_HEIGHT],
        "orientation": "portrait",
        "margins": margins,
        "usable_width": usable_width,
        "usable_height": usable_height,
        "column_gap": COVER_COLUMN_GAP,
        "column_count": 1,
        "columns": [column],
    }


def _summary_section(
    *,
    request_data: Mapping[str, Any],
    generation_id: str,
    generated_at: Any | None,
) -> dict[str, Any]:
    exam_type = _clean_text(request_data.get("exam_type"))
    title = _humanize_label(exam_type) or "Simulacro personalizado"
    lines = _clean_lines(
        [
            _label_line("Universidad", _university_label(request_data.get("university"))),
            _label_line("Tipo", _humanize_label(exam_type)),
            _label_line("Cursos", _courses_summary(request_data)),
            _label_line("Temas", _topic_summary(request_data)),
            _label_line("Preguntas", _question_count(request_data)),
            _label_line("Fecha", _format_generated_at(generated_at)),
            _label_line("Alias", _clean_text(request_data.get("alias"))),
            _label_line("Generacion", generation_id),
            _label_line("Codigo", _generation_code(generation_id)),
        ]
    )
    return _section("exam_summary", title, lines)


def _courses_summary(request_data: Mapping[str, Any]) -> str | None:
    direct_courses = _text_list(request_data.get("course"))
    if not direct_courses:
        direct_courses = _text_list(request_data.get("courses"))
    if direct_courses:
        return _join_human_values(direct_courses)

    quota_courses: list[str] = []
    for quota in _iter_mappings(request_data.get("course_quotas")):
        course = _clean_text(quota.get("course"))
        if course is None:
            continue
        quota_value = _positive_int(quota.get("quota"))
        label = _humanize_label(course)
        if quota_value is not None:
            label = f"{label} ({quota_value})"
        quota_courses.append(label)

    if quota_courses:
        return _join_human_values(quota_courses)
    return None


def _topic_summary(request_data: Mapping[str, Any]) -> str | None:
    direct_summary = _clean_text(request_data.get("topic_summary"))
    if direct_summary is not None:
        return direct_summary

    direct_topics = _text_list(request_data.get("topic"))
    if not direct_topics:
        direct_topics = _text_list(request_data.get("topics"))
    if direct_topics:
        return _join_human_values(direct_topics)

    selection_lines = [
        summary
        for selection in _topic_selections(request_data.get("topic_selections"))
        if (summary := _topic_selection_summary(selection)) is not None
    ]
    if selection_lines:
        return "; ".join(selection_lines)
    return None


def _topic_selection_summary(selection: Mapping[str, Any]) -> str | None:
    course = _humanize_label(selection.get("course"))
    mode = _clean_text(selection.get("mode"))

    if mode == "topic_range":
        topic_range = _range_label(
            selection.get("from_topic"),
            selection.get("to_topic"),
        )
        return _scoped_summary(course, topic_range)

    if mode == "subtopic_range":
        topic = _humanize_label(selection.get("topic"))
        subtopic_range = _range_label(
            selection.get("from_subtopic"),
            selection.get("to_subtopic"),
        )
        value = ", ".join(_clean_lines([topic, subtopic_range])) or None
        return _scoped_summary(course, value)

    selected_topics = _named_items(selection.get("selected_topics"))
    if selected_topics:
        return _scoped_summary(course, _compact_items(selected_topics))

    selected_subtopics = _named_items(selection.get("selected_subtopics"))
    if selected_subtopics:
        return _scoped_summary(course, _compact_items(selected_subtopics))

    if mode == "all_topics":
        return _scoped_summary(course, "todos los temas")
    return course


def _topic_selections(value: Any) -> list[Mapping[str, Any]]:
    if isinstance(value, Mapping):
        selections: list[Mapping[str, Any]] = []
        for course, selection in value.items():
            selection_data = _object_to_dict(selection)
            if "course" not in selection_data:
                clean_course = _clean_text(course)
                if clean_course is not None:
                    selection_data["course"] = clean_course
            if selection_data:
                selections.append(selection_data)
        return selections

    return list(_iter_mappings(value))


def _editorial_sections(message: str) -> list[dict[str, Any]]:
    sections = _markdown_sections(message)
    if not sections:
        sections = [_section("cover_message", "Mensaje", [message])]

    has_communication = any(section["kind"] == "communication" for section in sections)
    if not has_communication:
        sections.append(
            _section(
                "communication",
                "Novedades",
                ["Revisa AdmiLab.pe para novedades y comunicacion del proyecto."],
            )
        )
    return sections


def _markdown_sections(message: str) -> list[dict[str, Any]]:
    parsed: list[dict[str, Any]] = []
    current_title: str | None = None
    current_lines: list[str] = []

    for raw_line in str(message).splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("#"):
            _append_markdown_section(parsed, current_title, current_lines)
            current_title = line.lstrip("#").strip() or "Mensaje"
            current_lines = []
            continue
        current_lines.append(_strip_inline_markdown(line))

    _append_markdown_section(parsed, current_title, current_lines)
    return parsed


def _append_markdown_section(
    parsed: list[dict[str, Any]],
    title: str | None,
    lines: list[str],
) -> None:
    clean_title = _clean_text(title)
    clean_lines = _clean_lines(lines)
    if clean_title is None and not clean_lines:
        return

    title_text = clean_title or "Mensaje"
    parsed.append(
        _section(
            _editorial_kind(title_text),
            title_text,
            clean_lines,
        )
    )


def _editorial_kind(title: str) -> str:
    normalized = _normalize_for_match(title)
    if "novedad" in normalized or "comunicacion" in normalized:
        return "communication"
    return "cover_message"


def _load_optional_motivational_phrase(
    *,
    content_dir: str | Path,
    generation_id: str,
    random_seed: int | None,
) -> dict[str, Any]:
    path = Path(content_dir) / PDF_MOTIVATIONAL_PHRASES_FILENAME
    if not path.exists():
        return {"phrase": None, "warnings": []}

    loaded = load_pdf_motivational_phrases(content_dir=content_dir)
    selected = select_motivational_phrase(
        loaded.phrases,
        generation_id=str(generation_id),
        random_seed=random_seed,
    )
    return {
        "phrase": _clean_text(selected.phrase),
        "warnings": _messages_to_dict(loaded.warnings),
    }


def _section(kind: str, title: str | None, lines: list[str]) -> dict[str, Any]:
    section: dict[str, Any] = {
        "kind": kind,
        "lines": _clean_lines(lines),
    }
    clean_title = _clean_text(title)
    if clean_title is not None:
        section["title"] = clean_title
    return section


def _label_line(label: str, value: Any) -> str | None:
    clean_value = _clean_text(value)
    if clean_value is None:
        return None
    return f"{label}: {clean_value}"


def _clean_lines(values: list[Any]) -> list[str]:
    return [text for value in values if (text := _clean_text(value)) is not None]


def _collect_section_text(sections: list[dict[str, Any]]) -> list[str]:
    fragments: list[str] = []
    for section in sections:
        title = _clean_text(section.get("title"))
        if title is not None:
            fragments.append(title)
        fragments.extend(_clean_lines(list(section.get("lines", []))))
    return fragments


def _object_to_dict(value: Any) -> dict[str, Any]:
    if value is None:
        return {}
    if isinstance(value, Mapping):
        return dict(value)
    if is_dataclass(value):
        converted = asdict(value)
        return converted if isinstance(converted, dict) else {}
    if hasattr(value, "to_dict"):
        converted = value.to_dict()
        return converted if isinstance(converted, dict) else {}
    if hasattr(value, "__dict__"):
        return {
            key: item
            for key, item in vars(value).items()
            if not key.startswith("_")
        }
    return {}


def _iter_mappings(value: Any) -> list[dict[str, Any]]:
    if value is None:
        return []
    if isinstance(value, Mapping):
        return [_object_to_dict(value)]
    if isinstance(value, (list, tuple, set)):
        return [
            item_data
            for item in value
            if (item_data := _object_to_dict(item))
        ]
    item_data = _object_to_dict(value)
    return [item_data] if item_data else []


def _text_list(value: Any) -> list[str]:
    if isinstance(value, (list, tuple, set)):
        return [
            text
            for item in value
            if (text := _humanize_label(item)) is not None
        ]
    text = _humanize_label(value)
    return [text] if text is not None else []


def _named_items(value: Any) -> list[str]:
    labels: list[str] = []
    for item in _iter_mappings(value):
        label = (
            _humanize_label(item.get("label"))
            or _humanize_label(item.get("name"))
            or _humanize_label(item.get("topic"))
            or _humanize_label(item.get("subtopic"))
            or _humanize_label(item.get("id"))
        )
        if label is not None:
            labels.append(label)
    return labels


def _compact_items(items: list[str]) -> str | None:
    clean_items = _clean_lines(items)
    if not clean_items:
        return None
    if len(clean_items) <= MAX_VISIBLE_TOPIC_ITEMS:
        return _join_human_values(clean_items)

    visible = clean_items[:MAX_VISIBLE_TOPIC_ITEMS]
    remaining = len(clean_items) - MAX_VISIBLE_TOPIC_ITEMS
    return f"{_join_human_values(visible)} y {remaining} mas"


def _range_label(from_value: Any, to_value: Any) -> str | None:
    start = _humanize_label(from_value)
    end = _humanize_label(to_value)
    if start is not None and end is not None:
        if start == end:
            return start
        return f"{start} a {end}"
    return start or end


def _scoped_summary(scope: str | None, value: str | None) -> str | None:
    clean_scope = _clean_text(scope)
    clean_value = _clean_text(value)
    if clean_scope is not None and clean_value is not None:
        return f"{clean_scope}: {clean_value}"
    return clean_scope or clean_value


def _join_human_values(values: list[str]) -> str | None:
    clean_values = _clean_lines(values)
    if not clean_values:
        return None
    return ", ".join(clean_values)


def _question_count(request_data: Mapping[str, Any]) -> str | None:
    for field in ("question_count", "total_quota", "total_questions"):
        value = _positive_int(request_data.get(field))
        if value is not None:
            return str(value)

    quotas = [
        quota
        for quota in (
            _positive_int(item.get("quota"))
            for item in _iter_mappings(request_data.get("course_quotas"))
        )
        if quota is not None
    ]
    if quotas:
        return str(sum(quotas))
    return None


def _positive_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    if number <= 0:
        return None
    return number


def _format_generated_at(value: Any | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()

    text = _clean_text(value)
    if text is None:
        return None
    if len(text) >= 10 and re.match(r"^\d{4}-\d{2}-\d{2}", text):
        return text[:10]
    return text


def _generation_code(generation_id: str) -> str:
    clean_generation_id = _clean_text(generation_id) or "AdmiLab"
    parts = [
        part
        for part in re.split(r"[_\-\s]+", clean_generation_id)
        if part.strip()
    ]
    if parts:
        return parts[-1]
    return clean_generation_id[-8:]


def _humanize_label(value: Any) -> str | None:
    text = _clean_text(value)
    if text is None:
        return None
    if text.isupper() and len(text) <= 8:
        return text
    normalized = re.sub(r"[_\-]+", " ", text).strip()
    if not normalized:
        return None
    if normalized != text or normalized.islower():
        return _title_label(normalized)
    return normalized


def _university_label(value: Any) -> str | None:
    text = _clean_text(value)
    if text is None:
        return None

    normalized_key = _normalize_for_match(text).replace("-", "_").replace(" ", "_")
    acronym = KNOWN_UNIVERSITY_ACRONYMS.get(normalized_key)
    if acronym is not None:
        return acronym

    if re.fullmatch(r"[A-Za-z]{2,5}", text):
        return text.upper()
    return _humanize_label(text)


def _title_label(value: str) -> str:
    lowercase_words = {"a", "de", "del", "el", "en", "la", "las", "los", "y"}
    words = value.split()
    titled: list[str] = []
    for index, word in enumerate(words):
        lower = word.lower()
        if index > 0 and lower in lowercase_words:
            titled.append(lower)
        else:
            titled.append(lower[:1].upper() + lower[1:])
    return " ".join(titled)


def _strip_inline_markdown(value: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", value)
    text = text.replace("**", "").replace("__", "").replace("*", "")
    return text.strip()


def _normalize_for_match(value: str) -> str:
    text = value.lower()
    replacements = {
        "á": "a",
        "é": "e",
        "í": "i",
        "ó": "o",
        "ú": "u",
        "ñ": "n",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)
    return text


def _messages_to_dict(messages: list[Any]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for message in messages:
        if hasattr(message, "to_dict"):
            converted = message.to_dict()
        elif is_dataclass(message):
            converted = asdict(message)
        elif isinstance(message, Mapping):
            converted = dict(message)
        else:
            converted = {"message": str(message)}
        if isinstance(converted, dict):
            results.append(_drop_none(converted))
    return results


def _drop_none(value: dict[str, Any]) -> dict[str, Any]:
    return {key: item for key, item in value.items() if item is not None}


def _clean_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if text.lower() in TECHNICAL_PLACEHOLDERS:
        return None
    return text
