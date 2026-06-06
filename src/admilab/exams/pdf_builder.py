"""Base PDF builder for local exam generation."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .image_validator import validate_selected_question_images
from .models import ExamFilters, ExamGenerationRequest, ExamMessage, SelectedQuestion


A4_WIDTH = 595
A4_HEIGHT = 842
PDF_TITLE = "AdmiLab Exam"
_DISPLAY_FIELDS = (
    "university",
    "question_count",
    "course",
    "topic",
    "subtopic",
    "difficulty",
    "source_name",
    "question_year",
    "exam_period",
    "has_correct_answer",
)
_QUESTION_IMAGE_MARGIN = 48
_QUESTION_HEADER_HEIGHT = 112
_QUESTION_FOOTER_HEIGHT = 34
_FORBIDDEN_VISIBLE_TEXT_TOKENS = (
    "bank_question_id",
    "candidate_id",
    "external_id",
    "bank_image_path",
    "source_path",
    "original_image_path",
    "review_current_image_path",
    "image_sha256",
    "data/",
    "/data/",
    "\\data\\",
    "approved/images/",
    "/approved/images/",
    "candidates/",
    "/candidates/",
)


@dataclass
class BaseExamPdfBuildResult:
    """JSON-ready result for the base exam PDF builder."""

    output_pdf_path: str | None = None
    page_count: int = 0
    errors: list[ExamMessage] = field(default_factory=list)
    warnings: list[ExamMessage] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "output_pdf_path": self.output_pdf_path,
            "page_count": self.page_count,
            "errors": [error.to_dict() for error in self.errors],
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


def build_base_exam_pdf(
    *,
    output_pdf_path: str | Path,
    generation_id: str,
    generated_at: str | datetime | None = None,
    request: ExamGenerationRequest | ExamFilters | dict[str, Any] | None = None,
    alias: str | None = None,
    watermark_text: str | None = None,
) -> BaseExamPdfBuildResult:
    """Build a simple cover-only A4 exam PDF."""

    result = BaseExamPdfBuildResult(output_pdf_path=str(output_pdf_path))
    safe_generation_id = _safe_text(generation_id, max_length=96)
    if safe_generation_id is None:
        result.errors.append(
            _error("generation_id_required", "generation_id is required", "generation_id")
        )
        return result

    request_data = _request_to_dict(request)
    safe_alias = _safe_text(alias or request_data.get("alias"), max_length=80)
    safe_watermark = _safe_text(
        watermark_text or request_data.get("watermark_text"),
        max_length=80,
    )
    generated_at_text = _format_generated_at(generated_at)
    cover_lines = _cover_lines(
        generation_id=safe_generation_id,
        generated_at=generated_at_text,
        request_data=request_data,
        alias=safe_alias,
    )

    if _contains_forbidden_pdf_text(cover_lines):
        result.errors.append(
            _error(
                "pdf_contains_forbidden_text",
                "base PDF content must not expose internal question identifiers",
                "request",
            )
        )
        return result

    try:
        _write_base_pdf(
            Path(output_pdf_path),
            cover_lines=cover_lines,
            watermark_text=safe_watermark or safe_alias,
        )
        result.page_count = _pdf_page_count(Path(output_pdf_path))
    except Exception as exc:  # PyMuPDF raises several exception types.
        result.errors.append(
            _error(
                "base_pdf_write_failed",
                f"base exam PDF could not be written: {exc}",
                "output_pdf_path",
            )
        )

    return result


def build_exam_pdf_base(
    *,
    output_pdf_path: str | Path,
    generation_id: str,
    generated_at: str | datetime | None = None,
    request: ExamGenerationRequest | ExamFilters | dict[str, Any] | None = None,
    alias: str | None = None,
    watermark_text: str | None = None,
) -> BaseExamPdfBuildResult:
    """Alias for build_base_exam_pdf."""

    return build_base_exam_pdf(
        output_pdf_path=output_pdf_path,
        generation_id=generation_id,
        generated_at=generated_at,
        request=request,
        alias=alias,
        watermark_text=watermark_text,
    )


def build_exam_pdf(
    *,
    output_pdf_path: str | Path,
    generation_id: str,
    selected_questions: list[SelectedQuestion | dict[str, Any]],
    generated_at: str | datetime | None = None,
    request: ExamGenerationRequest | ExamFilters | dict[str, Any] | None = None,
    include_answer_key: bool | None = None,
    alias: str | None = None,
    watermark_text: str | None = None,
) -> BaseExamPdfBuildResult:
    """Build an exam PDF with a cover and one full question image per page."""

    result = BaseExamPdfBuildResult(output_pdf_path=str(output_pdf_path))
    safe_generation_id = _safe_text(generation_id, max_length=96)
    if safe_generation_id is None:
        result.errors.append(
            _error("generation_id_required", "generation_id is required", "generation_id")
        )
        return result

    image_validation = validate_selected_question_images(selected_questions)
    if not image_validation.ok:
        result.errors.extend(image_validation.errors)
        result.warnings.extend(image_validation.warnings)
        return result

    request_data = _request_to_dict(request)
    should_include_answer_key = _include_answer_key_value(
        include_answer_key,
        request_data,
    )
    safe_alias = _safe_text(alias or request_data.get("alias"), max_length=80)
    safe_watermark = _safe_text(
        watermark_text or request_data.get("watermark_text"),
        max_length=80,
    )
    cover_lines = _cover_lines(
        generation_id=safe_generation_id,
        generated_at=_format_generated_at(generated_at),
        request_data=request_data,
        alias=safe_alias,
    )

    question_rows = _selected_questions_to_dicts(selected_questions)
    if _contains_forbidden_pdf_text(cover_lines):
        result.errors.append(
            _error(
                "pdf_contains_forbidden_text",
                "exam PDF content must not expose internal question identifiers",
                "request",
            )
        )
        return result

    output_path = Path(output_pdf_path)
    temp_path = _temporary_pdf_path(output_path)
    try:
        _write_exam_pdf(
            temp_path,
            cover_lines=cover_lines,
            watermark_text=safe_watermark or safe_alias,
            generation_id=safe_generation_id,
            selected_questions=question_rows,
            include_answer_key=should_include_answer_key,
        )
        result.page_count = _pdf_page_count(temp_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path.replace(output_path)
    except Exception as exc:  # PyMuPDF raises several exception types.
        _remove_file_if_exists(temp_path)
        result.page_count = 0
        result.errors.append(
            _error(
                "exam_pdf_write_failed",
                f"exam PDF could not be written: {exc}",
                "output_pdf_path",
            )
        )

    return result


def _write_base_pdf(
    output_pdf_path: Path,
    *,
    cover_lines: list[str],
    watermark_text: str | None,
) -> None:
    try:
        import fitz
    except ModuleNotFoundError as exc:
        raise RuntimeError("PyMuPDF is required to build exam PDFs") from exc

    output_pdf_path.parent.mkdir(parents=True, exist_ok=True)

    document = fitz.open()
    try:
        page = document.new_page(width=A4_WIDTH, height=A4_HEIGHT)
        margin = 56
        y = 86

        page.insert_text(
            (margin, y),
            "AdmiLab",
            fontsize=26,
            fontname="helv",
            color=(0.10, 0.12, 0.16),
        )
        y += 42
        page.insert_text(
            (margin, y),
            "Simulacro personalizado",
            fontsize=18,
            fontname="helv",
            color=(0.18, 0.22, 0.28),
        )
        y += 44

        body = "\n".join(cover_lines)
        page.insert_textbox(
            fitz.Rect(margin, y, A4_WIDTH - margin, A4_HEIGHT - 120),
            body,
            fontsize=11,
            fontname="helv",
            color=(0.12, 0.14, 0.18),
            lineheight=1.25,
        )

        if watermark_text is not None:
            page.insert_text(
                (margin, A4_HEIGHT - 56),
                watermark_text,
                fontsize=9,
                fontname="helv",
                color=(0.55, 0.55, 0.55),
            )

        document.set_metadata({"title": PDF_TITLE})
        document.save(output_pdf_path)
    finally:
        document.close()


def _write_exam_pdf(
    output_pdf_path: Path,
    *,
    cover_lines: list[str],
    watermark_text: str | None,
    generation_id: str,
    selected_questions: list[dict[str, Any]],
    include_answer_key: bool,
) -> None:
    try:
        import fitz
    except ModuleNotFoundError as exc:
        raise RuntimeError("PyMuPDF is required to build exam PDFs") from exc

    output_pdf_path.parent.mkdir(parents=True, exist_ok=True)

    document = fitz.open()
    try:
        _add_cover_page(document, fitz, cover_lines, watermark_text)
        for position, question in enumerate(selected_questions, start=1):
            _add_question_page(document, fitz, position, question, generation_id)
        if include_answer_key:
            _add_answer_key_page(document, fitz, selected_questions, generation_id)

        document.set_metadata({"title": PDF_TITLE})
        document.save(output_pdf_path)
    finally:
        document.close()


def _add_cover_page(
    document: Any,
    fitz: Any,
    cover_lines: list[str],
    watermark_text: str | None,
) -> None:
    page = document.new_page(width=A4_WIDTH, height=A4_HEIGHT)
    margin = 56
    y = 86

    page.insert_text(
        (margin, y),
        "AdmiLab",
        fontsize=26,
        fontname="helv",
        color=(0.10, 0.12, 0.16),
    )
    y += 42
    page.insert_text(
        (margin, y),
        "Simulacro personalizado",
        fontsize=18,
        fontname="helv",
        color=(0.18, 0.22, 0.28),
    )
    y += 44

    page.insert_textbox(
        fitz.Rect(margin, y, A4_WIDTH - margin, A4_HEIGHT - 120),
        "\n".join(cover_lines),
        fontsize=11,
        fontname="helv",
        color=(0.12, 0.14, 0.18),
        lineheight=1.25,
    )

    if watermark_text is not None:
        page.insert_text(
            (margin, A4_HEIGHT - 56),
            watermark_text,
            fontsize=9,
            fontname="helv",
            color=(0.55, 0.55, 0.55),
        )


def _add_question_page(
    document: Any,
    fitz: Any,
    position: int,
    question: dict[str, Any],
    generation_id: str,
) -> None:
    page = document.new_page(width=A4_WIDTH, height=A4_HEIGHT)
    margin = _QUESTION_IMAGE_MARGIN
    image_path = Path(str(question["bank_image_path"]))

    page.insert_text(
        (margin, 40),
        f"Pregunta {position}",
        fontsize=13,
        fontname="helv",
        color=(0.12, 0.14, 0.18),
    )
    page.insert_text(
        (A4_WIDTH - margin - 180, 40),
        generation_id,
        fontsize=8,
        fontname="helv",
        color=(0.45, 0.45, 0.45),
    )

    traceability_lines = _question_traceability_lines(question)
    if traceability_lines:
        page.insert_textbox(
            fitz.Rect(margin, 52, A4_WIDTH - margin, _QUESTION_HEADER_HEIGHT - 8),
            "\n".join(traceability_lines),
            fontsize=8,
            fontname="helv",
            color=(0.18, 0.22, 0.28),
            lineheight=1.18,
        )

    image_rect = _fit_image_rect(
        fitz,
        image_path,
        fitz.Rect(
            margin,
            _QUESTION_HEADER_HEIGHT,
            A4_WIDTH - margin,
            A4_HEIGHT - _QUESTION_FOOTER_HEIGHT,
        ),
    )
    page.insert_image(image_rect, filename=str(image_path), keep_proportion=True)

    page.insert_text(
        (margin, A4_HEIGHT - 18),
        f"AdmiLab - {generation_id}",
        fontsize=8,
        fontname="helv",
        color=(0.45, 0.45, 0.45),
    )


def _add_answer_key_page(
    document: Any,
    fitz: Any,
    selected_questions: list[dict[str, Any]],
    generation_id: str,
) -> None:
    answer_lines = [
        f"{position}. {_answer_text(question.get('correct_answer'))}"
        for position, question in enumerate(selected_questions, start=1)
    ]
    lines_per_page = _answer_key_lines_per_page()
    for start in range(0, max(1, len(answer_lines)), lines_per_page):
        _add_answer_key_page_chunk(
            document,
            fitz,
            generation_id,
            answer_lines[start : start + lines_per_page],
        )


def _add_answer_key_page_chunk(
    document: Any,
    fitz: Any,
    generation_id: str,
    answer_lines: list[str],
) -> None:
    page = document.new_page(width=A4_WIDTH, height=A4_HEIGHT)
    margin = 56
    y = 82

    page.insert_text(
        (margin, y),
        "Clave de respuestas",
        fontsize=20,
        fontname="helv",
        color=(0.12, 0.14, 0.18),
    )
    y += 42
    page.insert_text(
        (margin, y),
        generation_id,
        fontsize=9,
        fontname="helv",
        color=(0.45, 0.45, 0.45),
    )
    y += 34

    column_count = 3
    line_height = 17
    bottom = A4_HEIGHT - 72
    rows_per_column = max(1, int((bottom - y) / line_height))
    column_width = (A4_WIDTH - (margin * 2)) / column_count
    for offset, line in enumerate(answer_lines):
        column = offset // rows_per_column
        row = offset % rows_per_column
        if column >= column_count:
            break
        page.insert_text(
            (margin + (column * column_width), y + (row * line_height)),
            line,
            fontsize=11,
            fontname="helv",
            color=(0.12, 0.14, 0.18),
        )


def _fit_image_rect(fitz: Any, image_path: Path, bounds: Any) -> Any:
    pixmap = fitz.Pixmap(str(image_path))
    try:
        image_width = pixmap.width
        image_height = pixmap.height
    finally:
        pixmap = None

    scale = min(bounds.width / image_width, bounds.height / image_height)
    width = image_width * scale
    height = image_height * scale
    x0 = bounds.x0 + (bounds.width - width) / 2
    y0 = bounds.y0 + (bounds.height - height) / 2
    return fitz.Rect(x0, y0, x0 + width, y0 + height)


def _answer_key_lines_per_page() -> int:
    start_y = 82 + 42 + 34
    bottom = A4_HEIGHT - 72
    line_height = 17
    column_count = 3
    rows_per_column = max(1, int((bottom - start_y) / line_height))
    return rows_per_column * column_count


def _pdf_page_count(output_pdf_path: Path) -> int:
    import fitz

    with fitz.open(output_pdf_path) as document:
        return int(document.page_count)


def _cover_lines(
    *,
    generation_id: str,
    generated_at: str,
    request_data: dict[str, Any],
    alias: str | None,
) -> list[str]:
    lines = [
        f"Generation ID: {generation_id}",
        f"Generated at: {generated_at}",
    ]
    if alias is not None:
        lines.append(f"Alias: {alias}")

    if _is_dynamic_request(request_data):
        lines.extend(_dynamic_request_items(request_data))
    else:
        display_items = _display_request_items(request_data)
        if display_items:
            lines.append("")
            lines.append("Filtros")
            lines.extend(display_items)
    return lines


def _display_request_items(request_data: dict[str, Any]) -> list[str]:
    items: list[str] = []
    for field_name in _DISPLAY_FIELDS:
        value = request_data.get(field_name)
        if value is None:
            continue
        safe_value = _safe_visible_text(value, max_length=120)
        if safe_value is None:
            continue
        items.append(f"{_label(field_name)}: {safe_value}")
    return items


def _dynamic_request_items(request_data: dict[str, Any]) -> list[str]:
    lines: list[str] = []

    profile_lines = _dynamic_profile_lines(request_data)
    if profile_lines:
        lines.append("")
        lines.append("Perfil de examen")
        lines.extend(profile_lines)

    quota_lines = _dynamic_quota_lines(request_data)
    if quota_lines:
        lines.append("")
        lines.append("Resumen de cuotas y rangos")
        lines.extend(quota_lines)

    availability_lines = _dynamic_availability_lines(request_data)
    if availability_lines:
        lines.append("")
        lines.append("Disponibilidad")
        lines.extend(availability_lines)

    return lines


def _dynamic_profile_lines(request_data: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    for label, field_name in (
        ("Universidad", "university"),
        ("Tipo de examen", "exam_type"),
        ("Clase de examen", "exam_kind"),
        ("Modo de perfil", "profile_mode"),
    ):
        line = _visible_key_value(label, request_data.get(field_name), max_length=96)
        if line is not None:
            lines.append(line)

    total = request_data.get("total_quota", request_data.get("total_questions"))
    total_line = _visible_key_value("Total de preguntas", total, max_length=24)
    if total_line is not None:
        lines.append(total_line)
    return lines


def _dynamic_quota_lines(request_data: dict[str, Any]) -> list[str]:
    course_quotas = _course_quota_entries(request_data.get("course_quotas"))
    selections = _topic_selection_map(request_data.get("topic_selections"))
    lines: list[str] = []

    for quota_entry in course_quotas:
        course = _safe_visible_text(quota_entry.get("course"), max_length=80)
        quota = _safe_visible_text(quota_entry.get("quota"), max_length=16)
        if course is None:
            continue

        parts = [course]
        if quota is not None:
            parts.append(f"cuota {quota}")

        selection_summary = _topic_selection_summary(selections.get(course))
        if selection_summary is not None:
            parts.append(selection_summary)

        topic_quota_summary = _embedded_topic_quota_summary(quota_entry.get("topics"))
        if topic_quota_summary is not None:
            parts.append(topic_quota_summary)

        lines.append("; ".join(parts))

    return _limit_lines(lines, max_lines=18)


def _dynamic_availability_lines(request_data: dict[str, Any]) -> list[str]:
    availability = request_data.get("availability_snapshot")
    if not isinstance(availability, dict):
        availability = request_data.get("availability")
    if not isinstance(availability, dict):
        return []

    lines: list[str] = []
    required = _safe_visible_text(availability.get("total_required"), max_length=16)
    available = _safe_visible_text(availability.get("total_available"), max_length=16)
    if required is not None or available is not None:
        parts: list[str] = []
        if available is not None:
            parts.append(f"{available} disponibles")
        if required is not None:
            parts.append(f"{required} requeridas")
        if isinstance(availability.get("can_generate"), bool):
            parts.append(
                "puede generar: si"
                if availability.get("can_generate")
                else "puede generar: no"
            )
        lines.append("; ".join(parts))

    courses = availability.get("courses")
    if isinstance(courses, list):
        for course_entry in courses:
            if not isinstance(course_entry, dict):
                continue
            course_line = _availability_course_line(course_entry)
            if course_line is not None:
                lines.append(course_line)
            topics = course_entry.get("topics")
            if isinstance(topics, list):
                for topic_entry in topics:
                    if not isinstance(topic_entry, dict):
                        continue
                    topic_line = _availability_topic_line(topic_entry)
                    if topic_line is not None:
                        lines.append(topic_line)

    return _limit_lines(lines, max_lines=20)


def _availability_course_line(course_entry: dict[str, Any]) -> str | None:
    course = _safe_visible_text(course_entry.get("course"), max_length=80)
    if course is None:
        return None

    parts = [course]
    quota = _safe_visible_text(course_entry.get("quota"), max_length=16)
    available = _safe_visible_text(course_entry.get("available"), max_length=16)
    if available is not None:
        parts.append(f"{available} disponibles")
    if quota is not None:
        parts.append(f"cuota {quota}")
    return "; ".join(parts)


def _availability_topic_line(topic_entry: dict[str, Any]) -> str | None:
    topic = _safe_visible_text(topic_entry.get("topic"), max_length=80)
    if topic is None:
        return None

    parts = [f"Topic {topic}"]
    available = _safe_visible_text(topic_entry.get("available"), max_length=16)
    quota = _safe_visible_text(topic_entry.get("quota_required"), max_length=16)
    if available is not None:
        parts.append(f"{available} disponibles")
    if quota is not None:
        parts.append(f"cuota {quota}")
    return "; ".join(parts)


def _course_quota_entries(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        return [
            {"course": course, "quota": quota}
            for course, quota in value.items()
        ]
    if not isinstance(value, list):
        return []

    entries: list[dict[str, Any]] = []
    for entry in value:
        if isinstance(entry, dict):
            entries.append(dict(entry))
    return entries


def _topic_selection_map(value: Any) -> dict[str, dict[str, Any]]:
    if isinstance(value, dict):
        selections: dict[str, dict[str, Any]] = {}
        for course, selection in value.items():
            safe_course = _safe_visible_text(course, max_length=80)
            if safe_course is None or not isinstance(selection, dict):
                continue
            selections[safe_course] = dict(selection)
        return selections

    if not isinstance(value, list):
        return {}

    selections = {}
    for selection in value:
        if not isinstance(selection, dict):
            continue
        course = _safe_visible_text(selection.get("course"), max_length=80)
        if course is None:
            continue
        selections[course] = dict(selection)
    return selections


def _topic_selection_summary(selection: dict[str, Any] | None) -> str | None:
    if not isinstance(selection, dict):
        return None

    parts: list[str] = []
    mode = _safe_visible_text(selection.get("mode"), max_length=40)
    if mode is not None:
        parts.append(f"modo {mode}")

    range_text = _range_summary(
        selection.get("from_topic"),
        selection.get("to_topic"),
    )
    if range_text is not None:
        parts.append(f"rango {range_text}")

    subtopic_range_text = _range_summary(
        selection.get("from_subtopic"),
        selection.get("to_subtopic"),
    )
    if subtopic_range_text is not None:
        parts.append(f"rango subtopics {subtopic_range_text}")

    topic_names = _selection_names(
        selection.get("selected_topics"),
        keys=("topic", "id"),
        max_items=6,
    )
    if topic_names:
        parts.append(f"topics {', '.join(topic_names)}")

    subtopic_names = _selection_names(
        selection.get("selected_subtopics"),
        keys=("subtopic", "id"),
        max_items=6,
    )
    if subtopic_names:
        parts.append(f"subtopics {', '.join(subtopic_names)}")

    return "; ".join(parts) or None


def _embedded_topic_quota_summary(value: Any) -> str | None:
    entries = _topic_quota_entries(value)
    if not entries:
        return None

    parts: list[str] = []
    for entry in entries[:6]:
        topic = _safe_visible_text(entry.get("topic"), max_length=60)
        quota = _safe_visible_text(entry.get("quota"), max_length=16)
        if topic is None or quota is None:
            continue
        parts.append(f"{topic}={quota}")
    if len(entries) > 6:
        parts.append(f"+{len(entries) - 6} mas")
    if not parts:
        return None
    return f"cuotas por topic {', '.join(parts)}"


def _topic_quota_entries(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, dict):
        return [
            {"topic": topic, "quota": quota}
            for topic, quota in value.items()
        ]
    if not isinstance(value, list):
        return []
    return [dict(entry) for entry in value if isinstance(entry, dict)]


def _selection_names(
    value: Any,
    *,
    keys: tuple[str, ...],
    max_items: int,
) -> list[str]:
    if not isinstance(value, list):
        return []

    names: list[str] = []
    seen: set[str] = set()
    for entry in value:
        raw_name = entry
        if isinstance(entry, dict):
            raw_name = None
            for key in keys:
                raw_name = entry.get(key)
                if raw_name is not None:
                    break

        name = _safe_visible_text(raw_name, max_length=80)
        if name is None or name in seen:
            continue
        seen.add(name)
        names.append(name)
        if len(names) >= max_items:
            break

    if isinstance(value, list) and len(value) > max_items:
        names.append(f"+{len(value) - max_items} mas")
    return names


def _range_summary(from_value: Any, to_value: Any) -> str | None:
    from_text = _safe_visible_text(from_value, max_length=80)
    to_text = _safe_visible_text(to_value, max_length=80)
    if from_text is None and to_text is None:
        return None
    if from_text is None:
        return to_text
    if to_text is None or to_text == from_text:
        return from_text
    return f"{from_text} -> {to_text}"


def _question_traceability_lines(question: dict[str, Any]) -> list[str]:
    taxonomy_parts = _question_traceability_parts(
        question,
        (
            ("Curso", "course"),
            ("Topic", "topic"),
            ("Subtopic", "subtopic"),
        ),
    )
    source_parts = _question_traceability_parts(
        question,
        (
            ("Fuente", "source_name"),
            ("Anio", "question_year"),
            ("Periodo", "exam_period"),
            ("Numero original", "question_number"),
        ),
    )

    lines: list[str] = []
    if taxonomy_parts:
        lines.append(" | ".join(taxonomy_parts))
    if source_parts:
        lines.append(" | ".join(source_parts))
    return lines


def _question_traceability_parts(
    question: dict[str, Any],
    fields: tuple[tuple[str, str], ...],
) -> list[str]:
    parts: list[str] = []
    for label, field_name in fields:
        value = _safe_visible_text(question.get(field_name), max_length=96)
        if value is not None:
            parts.append(f"{label}: {value}")
    return parts


def _request_to_dict(
    request: ExamGenerationRequest | ExamFilters | dict[str, Any] | None,
) -> dict[str, Any]:
    if request is None:
        return {}
    if isinstance(request, (ExamGenerationRequest, ExamFilters)):
        return request.to_dict()
    if isinstance(request, dict):
        return dict(request)
    if hasattr(request, "to_dict"):
        data = request.to_dict()
        if isinstance(data, dict):
            return data
    return {}


def _selected_questions_to_dicts(
    selected_questions: list[SelectedQuestion | dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for question in selected_questions:
        if isinstance(question, SelectedQuestion):
            rows.append(question.to_dict())
        elif isinstance(question, dict):
            rows.append(dict(question))
    return rows


def _include_answer_key_value(
    explicit_value: bool | None,
    request_data: dict[str, Any],
) -> bool:
    if explicit_value is not None:
        return bool(explicit_value)
    value = request_data.get("include_answer_key")
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "si"}
    return False


def _format_generated_at(value: str | datetime | None) -> str:
    if value is None:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return _safe_text(value, max_length=80) or ""


def _contains_forbidden_pdf_text(lines: list[str]) -> bool:
    content = "\n".join(lines).lower()
    return any(token in content for token in _FORBIDDEN_VISIBLE_TEXT_TOKENS)


def _temporary_pdf_path(output_pdf_path: Path) -> Path:
    return output_pdf_path.with_name(f".{output_pdf_path.name}.tmp")


def _remove_file_if_exists(path: Path) -> None:
    try:
        if path.exists():
            path.unlink()
    except OSError:
        pass


def _safe_text(value: Any, *, max_length: int) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    cleaned = "".join(
        " " if character in "\n\r\t" else character
        for character in text
        if ord(character) >= 32 or character in "\n\r\t"
    )
    cleaned = " ".join(cleaned.split())
    return cleaned[:max_length].rstrip() or None


def _safe_visible_text(value: Any, *, max_length: int) -> str | None:
    text = _safe_text(value, max_length=max_length)
    if text is None or _contains_forbidden_visible_value(text):
        return None
    return text


def _visible_key_value(label: str, value: Any, *, max_length: int) -> str | None:
    safe_value = _safe_visible_text(value, max_length=max_length)
    if safe_value is None:
        return None
    return f"{label}: {safe_value}"


def _contains_forbidden_visible_value(value: str) -> bool:
    normalized = value.lower()
    if any(token in normalized for token in _FORBIDDEN_VISIBLE_TEXT_TOKENS):
        return True
    return value.startswith("/") or value.startswith("~") or ":\\" in value


def _is_dynamic_request(request_data: dict[str, Any]) -> bool:
    return any(
        field_name in request_data
        for field_name in (
            "exam_type",
            "course_quotas",
            "topic_selections",
            "availability",
            "availability_snapshot",
        )
    )


def _limit_lines(lines: list[str], *, max_lines: int) -> list[str]:
    if len(lines) <= max_lines:
        return lines
    remaining = len(lines) - max_lines
    return lines[:max_lines] + [f"+{remaining} lineas adicionales"]


def _answer_text(value: Any) -> str:
    return _safe_text(value, max_length=80) or "sin clave"


def _label(field_name: str) -> str:
    return field_name.replace("_", " ").title()


def _error(code: str, message: str, field_name: str) -> ExamMessage:
    return ExamMessage(
        severity="error",
        code=code,
        message=message,
        field=field_name,
    )


__all__ = [
    "A4_HEIGHT",
    "A4_WIDTH",
    "BaseExamPdfBuildResult",
    "build_base_exam_pdf",
    "build_exam_pdf",
    "build_exam_pdf_base",
]
