"""Printable public PDF builder for generated exams."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, Mapping

from .image_validator import validate_selected_question_images
from .models import ExamMessage, SelectedQuestion
from .pdf_builder import BaseExamPdfBuildResult
from .pdf_cover import build_public_cover_page
from .pdf_layout import PrintLayoutPlan, QuestionPlacement, plan_print_layout
from .pdf_public_document import PublicExamQuestion, build_public_exam_document


PDF_TITLE = "AdmiLab Public Exam"
COVER_TITLE_COLOR = (0.07, 0.09, 0.12)
COVER_ACCENT_COLOR = (0.06, 0.46, 0.43)
TEXT_COLOR = (0.10, 0.12, 0.16)
MUTED_TEXT_COLOR = (0.33, 0.37, 0.43)
LINE_COLOR = (0.82, 0.84, 0.86)
COVER_MARGIN = 54.0
COVER_LINE_HEIGHT = 1.22
QUESTION_HEADER_FONT_SIZE = 8.5
QUESTION_HEADER_TOP_PADDING = 2.0
QUESTION_LINE_WIDTH = 0.45
PDF_COMPRESSION_OPTIONS = {
    "garbage": 4,
    "deflate": True,
    "deflate_images": True,
    "deflate_fonts": True,
}


def build_public_exam_pdf(
    *,
    output_pdf_path: str | Path,
    generation_id: str,
    generated_at: Any | None = None,
    request: Any | None = None,
    selected_questions: list[SelectedQuestion | dict[str, Any]] | None = None,
    taxonomy: dict[str, Any] | None = None,
    content_dir: str | Path = "content",
    include_answer_key: bool | None = None,
) -> BaseExamPdfBuildResult:
    """Build the printable public exam PDF without embedding the answer key."""

    del include_answer_key

    output_path = Path(output_pdf_path)
    result = BaseExamPdfBuildResult(output_pdf_path=str(output_path))
    safe_generation_id = _clean_text(generation_id)
    if safe_generation_id is None:
        result.errors.append(
            _error("generation_id_required", "generation_id is required", "generation_id")
        )
        return result

    questions = list(selected_questions or [])
    image_validation = validate_selected_question_images(questions)
    result.warnings.extend(image_validation.warnings)
    if not image_validation.ok:
        result.errors.extend(image_validation.errors)
        return result

    request_data = _object_to_dict(request)

    try:
        public_document = build_public_exam_document(
            selected_questions=questions,
            request=request_data,
            taxonomy=taxonomy,
            generation_id=safe_generation_id,
        )
        cover_page = build_public_cover_page(
            generation_id=safe_generation_id,
            generated_at=generated_at,
            request=request_data,
            content_dir=content_dir,
            random_seed=_optional_int(request_data.get("random_seed")),
        )
        result.warnings.extend(_cover_warnings(cover_page))

        layout_questions = _layout_questions(
            public_questions=public_document.questions,
            selected_questions=questions,
        )
        layout = plan_print_layout(questions=layout_questions)

        temp_path = _temporary_pdf_path(output_path)
        _remove_file_if_exists(temp_path)
        _write_public_exam_pdf(
            temp_path,
            cover_page=cover_page,
            layout=layout,
            layout_questions=layout_questions,
        )
        result.page_count = _pdf_page_count(temp_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        temp_path.replace(output_path)
    except Exception as exc:  # PyMuPDF and image rendering raise varied errors.
        _remove_file_if_exists(_temporary_pdf_path(output_path))
        result.page_count = 0
        result.errors.append(
            _error(
                "public_exam_pdf_write_failed",
                f"public exam PDF could not be written: {exc}",
                "output_pdf_path",
            )
        )

    return result


def _write_public_exam_pdf(
    output_pdf_path: Path,
    *,
    cover_page: Mapping[str, Any],
    layout: PrintLayoutPlan,
    layout_questions: list[dict[str, Any]],
) -> None:
    try:
        import fitz
    except ModuleNotFoundError as exc:
        raise RuntimeError("PyMuPDF is required to build public exam PDFs") from exc

    output_pdf_path.parent.mkdir(parents=True, exist_ok=True)
    document = fitz.open()
    try:
        _render_cover_page(document, fitz, cover_page)
        questions_by_position = {
            int(question["position"]): question for question in layout_questions
        }
        question_pages: dict[int, Any] = {}

        for placement in layout.placements:
            page = _question_page(
                document=document,
                layout=layout,
                question_pages=question_pages,
                layout_page_number=int(placement.page_number),
            )
            question = questions_by_position[int(placement.position)]
            _render_question(page, fitz, placement, layout, question)

        document.set_metadata({"title": PDF_TITLE})
        _save_pdf(document, output_pdf_path)
    finally:
        document.close()


def _save_pdf(document: Any, output_pdf_path: Path) -> None:
    document.save(output_pdf_path, **PDF_COMPRESSION_OPTIONS)


def _render_cover_page(document: Any, fitz: Any, cover_page: Mapping[str, Any]) -> None:
    page_model = _mapping(cover_page.get("page")) or _mapping(cover_page.get("page_model"))
    width = float(page_model.get("width", 595.0))
    height = float(page_model.get("height", 842.0))
    page = document.new_page(width=width, height=height)
    x = min(COVER_MARGIN, width * 0.10)
    y = 72.0

    page.insert_text(
        (x, y),
        "AdmiLab",
        fontsize=30,
        fontname="helv",
        color=COVER_TITLE_COLOR,
    )
    page.insert_text(
        (x, y + 26),
        "AdmiLab.pe",
        fontsize=10.5,
        fontname="helv",
        color=COVER_ACCENT_COLOR,
    )
    y += 72.0

    for section in _cover_sections(cover_page):
        if section.get("kind") == "brand":
            continue
        title = _clean_text(section.get("title"))
        lines = _clean_lines(section.get("lines"))
        if title is not None:
            y = _insert_wrapped_text(
                page,
                fitz,
                text=title,
                rect=fitz.Rect(x, y, width - x, y + 30),
                fontsize=15,
                color=TEXT_COLOR,
                fontname="helv",
            )
            y += 5
        for line in lines:
            y = _insert_wrapped_text(
                page,
                fitz,
                text=line,
                rect=fitz.Rect(x, y, width - x, min(height - 54, y + 42)),
                fontsize=10.2,
                color=MUTED_TEXT_COLOR,
                fontname="helv",
            )
            y += 3
        if title is not None or lines:
            y += 14


def _render_question(
    page: Any,
    fitz: Any,
    placement: QuestionPlacement,
    layout: PrintLayoutPlan,
    question: Mapping[str, Any],
) -> None:
    block = placement.rect
    image = placement.image_rect
    header_y = block.y + QUESTION_HEADER_TOP_PADDING
    metadata = str(question["display_metadata"])

    page.insert_textbox(
        fitz.Rect(
            block.x,
            header_y,
            block.x + block.width,
            block.y + layout.question_header_height,
        ),
        metadata,
        fontsize=QUESTION_HEADER_FONT_SIZE,
        fontname="helv",
        color=TEXT_COLOR,
        lineheight=1.05,
    )

    separator_y = block.y + layout.question_header_height + 1.5
    page.draw_line(
        (block.x, separator_y),
        (block.x + block.width, separator_y),
        color=LINE_COLOR,
        width=QUESTION_LINE_WIDTH,
    )

    page.insert_image(
        fitz.Rect(
            image.x,
            image.y,
            image.x + image.width,
            image.y + image.height,
        ),
        filename=str(question["bank_image_path"]),
        keep_proportion=True,
    )


def _question_page(
    *,
    document: Any,
    layout: PrintLayoutPlan,
    question_pages: dict[int, Any],
    layout_page_number: int,
) -> Any:
    while len(question_pages) < layout_page_number:
        next_page_number = len(question_pages) + 1
        question_pages[next_page_number] = document.new_page(
            width=layout.page.width,
            height=layout.page.height,
        )
    return question_pages[layout_page_number]


def _insert_wrapped_text(
    page: Any,
    fitz: Any,
    *,
    text: str,
    rect: Any,
    fontsize: float,
    color: tuple[float, float, float],
    fontname: str,
) -> float:
    page.insert_textbox(
        rect,
        text,
        fontsize=fontsize,
        fontname=fontname,
        color=color,
        lineheight=COVER_LINE_HEIGHT,
    )
    line_count = _estimated_wrapped_lines(text, rect.width, fontsize)
    return rect.y0 + (line_count * fontsize * COVER_LINE_HEIGHT)


def _layout_questions(
    *,
    public_questions: list[PublicExamQuestion],
    selected_questions: list[SelectedQuestion | dict[str, Any]],
) -> list[dict[str, Any]]:
    layout_questions: list[dict[str, Any]] = []
    for public_question, selected_question in zip(public_questions, selected_questions):
        selected_data = _object_to_dict(selected_question)
        layout_questions.append(
            {
                "position": public_question.position,
                "display_metadata": public_question.display_metadata,
                "bank_image_path": selected_data.get("bank_image_path"),
            }
        )
    return layout_questions


def _cover_sections(cover_page: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    sections = cover_page.get("sections")
    if isinstance(sections, list):
        return [_mapping(section) for section in sections if _mapping(section)]
    text_lines = _clean_lines(cover_page.get("text"))
    return [{"kind": "cover_text", "lines": text_lines}] if text_lines else []


def _cover_warnings(cover_page: Mapping[str, Any]) -> list[ExamMessage]:
    warnings = cover_page.get("warnings")
    if not isinstance(warnings, list):
        return []
    return [_message_from_mapping(warning) for warning in warnings]


def _message_from_mapping(value: Any) -> ExamMessage:
    data = _mapping(value)
    severity = str(data.get("severity") or "warning")
    if severity not in {"error", "warning"}:
        severity = "warning"
    return ExamMessage(
        severity=severity,  # type: ignore[arg-type]
        code=str(data.get("code") or "public_pdf_warning"),
        message=str(data.get("message") or "public PDF warning"),
        field=_clean_text(data.get("field")),
    )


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


def _estimated_wrapped_lines(text: str, width: float, fontsize: float) -> int:
    average_character_width = max(1.0, fontsize * 0.52)
    characters_per_line = max(1, int(width / average_character_width))
    return max(1, (len(text) // characters_per_line) + 1)


def _clean_lines(value: Any) -> list[str]:
    if isinstance(value, (list, tuple, set)):
        return [text for item in value if (text := _clean_text(item)) is not None]
    text = _clean_text(value)
    return [text] if text is not None else []


def _clean_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _optional_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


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


def _mapping(value: Any) -> dict[str, Any]:
    if isinstance(value, Mapping):
        return dict(value)
    if is_dataclass(value):
        converted = asdict(value)
        return converted if isinstance(converted, dict) else {}
    if hasattr(value, "to_dict"):
        converted = value.to_dict()
        return converted if isinstance(converted, dict) else {}
    return {}


def _error(code: str, message: str, field_name: str) -> ExamMessage:
    return ExamMessage(
        severity="error",
        code=code,
        message=message,
        field=field_name,
    )


__all__ = ["build_public_exam_pdf"]
