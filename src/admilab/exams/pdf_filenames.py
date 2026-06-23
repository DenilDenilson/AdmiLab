"""Public filenames for generated exam PDFs."""

from __future__ import annotations

import re
import unicodedata
from datetime import date, datetime
from typing import Any


_UNSAFE_CHARS_PATTERN = re.compile(r"[^A-Za-z0-9-]+")
_REPEATED_UNDERSCORES_PATTERN = re.compile(r"_+")


def build_public_pdf_filenames(
    *,
    university_label: object,
    exam_label: object,
    generated_at: object,
    generation_id: object,
    **_ignored: Any,
) -> dict[str, str]:
    """Build JSON-ready public filenames for the main PDF and answer key PDF."""

    university = _safe_filename_component(university_label, fallback="Universidad")
    exam = _safe_filename_component(exam_label, fallback="Simulacro")
    generated_date = _safe_filename_component(
        _format_generated_date(generated_at),
        fallback="fecha",
    )
    generation_suffix = _safe_generation_suffix(generation_id)

    base_parts = ["AdmiLab", university, exam, generated_date, generation_suffix]
    answer_key_parts = [
        "AdmiLab",
        university,
        exam,
        "Clave",
        generated_date,
        generation_suffix,
    ]

    return {
        "main_pdf_filename": f"{'_'.join(base_parts)}.pdf",
        "answer_key_pdf_filename": f"{'_'.join(answer_key_parts)}.pdf",
    }


def _format_generated_date(value: object) -> str:
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()

    text = str(value).strip()
    if not text:
        return "fecha"

    if len(text) >= 10 and re.match(r"^\d{4}-\d{2}-\d{2}", text):
        return text[:10]

    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return _safe_filename_component(text, fallback="fecha")[:16]


def _safe_generation_suffix(generation_id: object) -> str:
    text = str(generation_id).strip()
    suffix = text.rsplit("_", 1)[-1] if "_" in text else text
    return _safe_filename_component(suffix, fallback="codigo")[:16]


def _safe_filename_component(value: object, *, fallback: str) -> str:
    text = unicodedata.normalize("NFKD", str(value))
    ascii_text = text.encode("ascii", "ignore").decode("ascii")
    safe_text = _UNSAFE_CHARS_PATTERN.sub("_", ascii_text.strip())
    safe_text = _REPEATED_UNDERSCORES_PATTERN.sub("_", safe_text).strip("_-")
    return safe_text or fallback
