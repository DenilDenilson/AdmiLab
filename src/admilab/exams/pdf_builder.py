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
_QUESTION_HEADER_HEIGHT = 54
_QUESTION_FOOTER_HEIGHT = 34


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

    answer_lines = [
        f"{position}. {_answer_text(question.get('correct_answer'))}"
        for position, question in enumerate(selected_questions, start=1)
    ]
    page.insert_textbox(
        fitz.Rect(margin, y, A4_WIDTH - margin, A4_HEIGHT - 72),
        "\n".join(answer_lines),
        fontsize=12,
        fontname="helv",
        color=(0.12, 0.14, 0.18),
        lineheight=1.35,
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
        safe_value = _safe_text(value, max_length=120)
        if safe_value is None:
            continue
        items.append(f"{_label(field_name)}: {safe_value}")
    return items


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
    return "bank_question_id" in content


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
