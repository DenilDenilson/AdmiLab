"""Separate public answer-key PDF builder for generated exams."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Mapping

from .models import ExamMessage, SelectedQuestion
from .pdf_builder import A4_HEIGHT, A4_WIDTH, BaseExamPdfBuildResult
from .pdf_public_document import build_public_exam_document


PDF_TITLE = "AdmiLab Clave de respuestas"
TEXT_COLOR = (0.10, 0.12, 0.16)
MUTED_TEXT_COLOR = (0.34, 0.38, 0.44)
LINE_COLOR = (0.82, 0.84, 0.86)
ACCENT_COLOR = (0.06, 0.46, 0.43)
PAGE_MARGIN = 56.0
HEADER_TOP = 68.0
ROW_HEIGHT = 18.0
ROWS_PER_PAGE = 31
COLUMN_COUNT = 3
ANSWER_MISSING_TEXT = "sin clave"
_TECHNICAL_PLACEHOLDERS = {
    "",
    "none",
    "null",
    "undefined",
    "unknown",
    "n/a",
    "na",
    "sin_dato",
}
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
    "approved/images",
    "candidates/",
    "/tmp/",
    "solution",
)


def build_public_answer_key_pdf(
    *,
    output_pdf_path: str | Path,
    generation_id: str,
    generated_at: Any | None = None,
    request: Any | None = None,
    selected_questions: list[SelectedQuestion | dict[str, Any]] | None = None,
    taxonomy: dict[str, Any] | None = None,
) -> BaseExamPdfBuildResult:
    """Build a separate public answer-key PDF with local question numbering."""

    output_path = Path(output_pdf_path)
    result = BaseExamPdfBuildResult(output_pdf_path=str(output_path))
    safe_generation_id = _clean_text(generation_id)
    if safe_generation_id is None:
        result.errors.append(
            _error("generation_id_required", "generation_id is required", "generation_id")
        )
        return result

    questions = list(selected_questions or [])
    request_data = _object_to_dict(request)

    try:
        public_document = build_public_exam_document(
            selected_questions=questions,
            request=request_data,
            taxonomy=taxonomy,
            generation_id=safe_generation_id,
        )
        header_lines = _header_lines(
            university=public_document.cover.university,
            exam_type=public_document.cover.exam_type,
            generated_at=generated_at,
            generation_id=public_document.generation_id,
        )
        answer_lines = [
            f"{item.position}. {_answer_text(item.correct_answer)}"
            for item in public_document.answer_key.items
        ]

        temp_path = _temporary_pdf_path(output_path)
        _remove_file_if_exists(temp_path)
        _write_answer_key_pdf(
            temp_path,
            header_lines=header_lines,
            answer_lines=answer_lines,
        )
        result.page_count = _pdf_page_count(temp_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path.replace(output_path)
    except Exception as exc:  # PyMuPDF can raise several exception types.
        _remove_file_if_exists(_temporary_pdf_path(output_path))
        result.page_count = 0
        result.errors.append(
            _error(
                "public_answer_key_pdf_write_failed",
                f"public answer-key PDF could not be written: {exc}",
                "output_pdf_path",
            )
        )

    return result


def _write_answer_key_pdf(
    output_pdf_path: Path,
    *,
    header_lines: list[str],
    answer_lines: list[str],
) -> None:
    try:
        import fitz
    except ModuleNotFoundError as exc:
        raise RuntimeError("PyMuPDF is required to build answer-key PDFs") from exc

    output_pdf_path.parent.mkdir(parents=True, exist_ok=True)
    document = fitz.open()
    try:
        chunks = _answer_line_chunks(answer_lines)
        for page_number, chunk in enumerate(chunks, start=1):
            page = document.new_page(width=A4_WIDTH, height=A4_HEIGHT)
            start_y = _render_header(
                page,
                fitz,
                header_lines=header_lines,
                page_number=page_number,
                page_count=len(chunks),
            )
            _render_answer_lines(page, fitz, answer_lines=chunk, start_y=start_y)

        document.set_metadata({"title": PDF_TITLE})
        document.save(output_pdf_path)
    finally:
        document.close()


def _render_header(
    page: Any,
    fitz: Any,
    *,
    header_lines: list[str],
    page_number: int,
    page_count: int,
) -> float:
    x = PAGE_MARGIN
    y = HEADER_TOP

    page.insert_text(
        (x, y),
        "AdmiLab",
        fontsize=24,
        fontname="helv",
        color=TEXT_COLOR,
    )
    page.insert_text(
        (x, y + 26),
        "Clave de respuestas",
        fontsize=15,
        fontname="helv",
        color=ACCENT_COLOR,
    )
    y += 58

    metadata = "\n".join(header_lines)
    if metadata:
        page.insert_textbox(
            fitz.Rect(x, y, A4_WIDTH - PAGE_MARGIN, y + 70),
            metadata,
            fontsize=9.2,
            fontname="helv",
            color=MUTED_TEXT_COLOR,
            lineheight=1.22,
        )
    y += 78

    page.draw_line(
        (x, y),
        (A4_WIDTH - PAGE_MARGIN, y),
        color=LINE_COLOR,
        width=0.6,
    )
    y += 24

    if page_count > 1:
        page.insert_text(
            (A4_WIDTH - PAGE_MARGIN - 70, HEADER_TOP + 4),
            f"{page_number}/{page_count}",
            fontsize=8.5,
            fontname="helv",
            color=MUTED_TEXT_COLOR,
        )

    return y


def _render_answer_lines(
    page: Any,
    fitz: Any,
    *,
    answer_lines: list[str],
    start_y: float,
) -> None:
    if not answer_lines:
        page.insert_text(
            (PAGE_MARGIN, start_y),
            "Sin preguntas seleccionadas.",
            fontsize=10.5,
            fontname="helv",
            color=MUTED_TEXT_COLOR,
        )
        return

    column_gap = 24.0
    usable_width = A4_WIDTH - (PAGE_MARGIN * 2)
    column_width = (usable_width - (column_gap * (COLUMN_COUNT - 1))) / COLUMN_COUNT
    rows_per_column = max(1, ROWS_PER_PAGE)

    for offset, line in enumerate(answer_lines):
        column = offset // rows_per_column
        row = offset % rows_per_column
        x = PAGE_MARGIN + (column * (column_width + column_gap))
        y = start_y + (row * ROW_HEIGHT)
        page.insert_textbox(
            fitz.Rect(x, y, x + column_width, y + ROW_HEIGHT),
            line,
            fontsize=10.5,
            fontname="helv",
            color=TEXT_COLOR,
            lineheight=1.05,
        )


def _header_lines(
    *,
    university: Any,
    exam_type: Any,
    generated_at: Any,
    generation_id: str,
) -> list[str]:
    lines: list[str] = []
    if (value := _public_text(university, max_length=80)) is not None:
        lines.append(f"Universidad: {value}")
    if (value := _public_text(exam_type, max_length=120)) is not None:
        lines.append(f"Examen: {value}")
    if (value := _public_text(generated_at, max_length=80)) is not None:
        lines.append(f"Fecha: {value}")
    lines.append(f"Codigo: {generation_id}")
    return lines


def _answer_line_chunks(answer_lines: list[str]) -> list[list[str]]:
    lines_per_page = ROWS_PER_PAGE * COLUMN_COUNT
    if not answer_lines:
        return [[]]
    return [
        answer_lines[start : start + lines_per_page]
        for start in range(0, len(answer_lines), lines_per_page)
    ]


def _answer_text(value: Any) -> str:
    text = _public_text(value, max_length=40)
    return text if text is not None else ANSWER_MISSING_TEXT


def _public_text(value: Any, *, max_length: int) -> str | None:
    text = _clean_text(value)
    if text is None or _contains_forbidden_visible_text(text):
        return None
    return text[:max_length]


def _clean_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if text.lower() in _TECHNICAL_PLACEHOLDERS:
        return None
    return text


def _contains_forbidden_visible_text(value: str) -> bool:
    normalized = value.lower().replace("\\", "/")
    return any(token in normalized for token in _FORBIDDEN_VISIBLE_TEXT_TOKENS)


def _pdf_page_count(output_pdf_path: Path) -> int:
    import fitz

    with fitz.open(output_pdf_path) as document:
        return int(document.page_count)


def _temporary_pdf_path(output_pdf_path: Path) -> Path:
    return output_pdf_path.with_name(f".{output_pdf_path.name}.tmp")


def _remove_file_if_exists(path: Path) -> None:
    try:
        if path.exists():
            path.unlink()
    except OSError:
        pass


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


def _error(code: str, message: str, field_name: str) -> ExamMessage:
    return ExamMessage(
        severity="error",
        code=code,
        message=message,
        field=field_name,
    )


__all__ = ["build_public_answer_key_pdf"]
