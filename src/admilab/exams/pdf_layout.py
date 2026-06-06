"""Pure print layout planning for public exam PDFs."""

from __future__ import annotations

from dataclasses import asdict, dataclass, is_dataclass
from pathlib import Path
from typing import Any, Mapping


A4_PORTRAIT_WIDTH = 595.0
A4_PORTRAIT_HEIGHT = 842.0
DEFAULT_PAGE_MARGIN = 36.0
DEFAULT_COLUMN_GAP = 18.0
DEFAULT_VERTICAL_GAP = 12.0
DEFAULT_MIN_READABLE_SCALE = 0.2
DEFAULT_QUESTION_HEADER_HEIGHT = 20.0
DEFAULT_QUESTION_SEPARATOR_HEIGHT = 6.0
WIDE_ASPECT_RATIO = 2.2
TALL_ASPECT_RATIO = 0.38
FULL_PAGE_SOURCE_EDGE_PX = 3600.0
LAYOUT_VERSION = "004e-print-layout-v1"


@dataclass(frozen=True)
class LayoutMargins:
    """Page margins in PDF points."""

    top: float = DEFAULT_PAGE_MARGIN
    right: float = DEFAULT_PAGE_MARGIN
    bottom: float = DEFAULT_PAGE_MARGIN
    left: float = DEFAULT_PAGE_MARGIN

    def to_dict(self) -> dict[str, float]:
        return {
            "top": self.top,
            "right": self.right,
            "bottom": self.bottom,
            "left": self.left,
        }


@dataclass(frozen=True)
class LayoutRect:
    """A rectangular box in PDF points."""

    x: float
    y: float
    width: float
    height: float

    def to_dict(self) -> dict[str, float]:
        return {
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
        }


@dataclass(frozen=True)
class LayoutColumn:
    """One printable page column."""

    name: str
    rect: LayoutRect

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "rect": self.rect.to_dict(),
        }


@dataclass(frozen=True)
class PageLayoutModel:
    """A4 portrait page model used by the layout planner."""

    width: float
    height: float
    margins: LayoutMargins
    column_gap: float
    columns: list[LayoutColumn]

    @property
    def usable_width(self) -> float:
        return self.width - self.margins.left - self.margins.right

    @property
    def usable_height(self) -> float:
        return self.height - self.margins.top - self.margins.bottom

    def to_dict(self) -> dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "margins": self.margins.to_dict(),
            "usable_width": self.usable_width,
            "usable_height": self.usable_height,
            "column_gap": self.column_gap,
            "columns": [column.to_dict() for column in self.columns],
        }


@dataclass(frozen=True)
class QuestionPlacement:
    """A planned question placement without PDF rendering side effects."""

    position: int
    page_number: int
    layout_mode: str
    column: str
    rect: LayoutRect
    image_rect: LayoutRect
    image_width_px: float
    image_height_px: float
    scale: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "position": self.position,
            "page_number": self.page_number,
            "end_page_number": self.page_number,
            "layout_mode": self.layout_mode,
            "column": self.column,
            "rect": self.rect.to_dict(),
            "image_rect": self.image_rect.to_dict(),
            "image_width_px": self.image_width_px,
            "image_height_px": self.image_height_px,
            "scale": self.scale,
            "continues_on_next_page": False,
        }


@dataclass(frozen=True)
class PrintLayoutPlan:
    """Serializable plan with page, columns, and question placements."""

    page: PageLayoutModel
    placements: list[QuestionPlacement]
    vertical_gap: float
    min_readable_scale: float
    question_header_height: float
    question_separator_height: float

    @property
    def columns(self) -> list[LayoutColumn]:
        return self.page.columns

    @property
    def column_count(self) -> int:
        return len(self.page.columns)

    @property
    def usable_width(self) -> float:
        return self.page.usable_width

    @property
    def usable_height(self) -> float:
        return self.page.usable_height

    @property
    def column_gap(self) -> float:
        return self.page.column_gap

    @property
    def margins(self) -> LayoutMargins:
        return self.page.margins

    def to_dict(self) -> dict[str, Any]:
        return {
            "layout_version": LAYOUT_VERSION,
            "page": self.page.to_dict(),
            "page_model": self.page.to_dict(),
            "columns": [column.to_dict() for column in self.columns],
            "column_count": self.column_count,
            "column_gap": self.column_gap,
            "usable_width": self.usable_width,
            "usable_height": self.usable_height,
            "margins": self.margins.to_dict(),
            "vertical_gap": self.vertical_gap,
            "min_readable_scale": self.min_readable_scale,
            "question_header_height": self.question_header_height,
            "question_separator_height": self.question_separator_height,
            "placements": [placement.to_dict() for placement in self.placements],
        }


@dataclass(frozen=True)
class _ImageSize:
    width: float
    height: float

    @property
    def aspect_ratio(self) -> float:
        return self.width / self.height


@dataclass(frozen=True)
class _ScaledSize:
    width: float
    height: float
    scale: float


@dataclass
class _PageCursor:
    page_number: int
    y_by_column: dict[str, float]
    current_column: str = "left"


def plan_print_layout(
    *,
    questions: list[Any],
    page_width: float = A4_PORTRAIT_WIDTH,
    page_height: float = A4_PORTRAIT_HEIGHT,
    margins: LayoutMargins | Mapping[str, float] | float = DEFAULT_PAGE_MARGIN,
    column_gap: float = DEFAULT_COLUMN_GAP,
    vertical_gap: float = DEFAULT_VERTICAL_GAP,
    min_readable_scale: float = DEFAULT_MIN_READABLE_SCALE,
    question_header_height: float = DEFAULT_QUESTION_HEADER_HEIGHT,
    question_separator_height: float = DEFAULT_QUESTION_SEPARATOR_HEIGHT,
) -> PrintLayoutPlan:
    """Plan an A4 portrait, two-column printable layout for question images."""

    page = _build_page_model(
        page_width=page_width,
        page_height=page_height,
        margins=margins,
        column_gap=column_gap,
    )
    question_header_height = _non_negative_float(
        question_header_height,
        field_name="question_header_height",
    )
    question_separator_height = _non_negative_float(
        question_separator_height,
        field_name="question_separator_height",
    )
    question_chrome_height = _question_chrome_height(
        question_header_height=question_header_height,
        question_separator_height=question_separator_height,
    )
    if question_chrome_height >= page.usable_height:
        raise ValueError("question header and separator leave no room for images")

    cursor = _new_page_cursor(page_number=1, page=page)
    placements: list[QuestionPlacement] = []

    for index, question in enumerate(questions, start=1):
        question_data = _question_to_dict(question)
        position = _question_position(question_data, fallback=index)
        image_size = _question_image_size(question_data, question)
        layout_mode = _classify_layout_mode(
            image_size=image_size,
            page=page,
            min_readable_scale=min_readable_scale,
            question_chrome_height=question_chrome_height,
        )
        placement = _place_question(
            cursor=cursor,
            page=page,
            image_size=image_size,
            position=position,
            layout_mode=layout_mode,
            vertical_gap=vertical_gap,
            question_header_height=question_header_height,
            question_separator_height=question_separator_height,
        )
        placements.append(placement)

    return PrintLayoutPlan(
        page=page,
        placements=placements,
        vertical_gap=vertical_gap,
        min_readable_scale=min_readable_scale,
        question_header_height=question_header_height,
        question_separator_height=question_separator_height,
    )


def _build_page_model(
    *,
    page_width: float,
    page_height: float,
    margins: LayoutMargins | Mapping[str, float] | float,
    column_gap: float,
) -> PageLayoutModel:
    normalized_margins = _normalize_margins(margins)
    usable_width = page_width - normalized_margins.left - normalized_margins.right
    usable_height = page_height - normalized_margins.top - normalized_margins.bottom
    if usable_width <= column_gap:
        raise ValueError("page margins and column gap leave no usable column width")
    if usable_height <= 0:
        raise ValueError("page margins leave no usable page height")

    column_width = (usable_width - column_gap) / 2
    left_column = LayoutColumn(
        name="left",
        rect=LayoutRect(
            x=normalized_margins.left,
            y=normalized_margins.top,
            width=column_width,
            height=usable_height,
        ),
    )
    right_column = LayoutColumn(
        name="right",
        rect=LayoutRect(
            x=normalized_margins.left + column_width + column_gap,
            y=normalized_margins.top,
            width=column_width,
            height=usable_height,
        ),
    )
    return PageLayoutModel(
        width=page_width,
        height=page_height,
        margins=normalized_margins,
        column_gap=column_gap,
        columns=[left_column, right_column],
    )


def _normalize_margins(
    margins: LayoutMargins | Mapping[str, float] | float,
) -> LayoutMargins:
    if isinstance(margins, LayoutMargins):
        return margins
    if isinstance(margins, Mapping):
        return LayoutMargins(
            top=float(margins.get("top", DEFAULT_PAGE_MARGIN)),
            right=float(margins.get("right", DEFAULT_PAGE_MARGIN)),
            bottom=float(margins.get("bottom", DEFAULT_PAGE_MARGIN)),
            left=float(margins.get("left", DEFAULT_PAGE_MARGIN)),
        )
    margin = float(margins)
    return LayoutMargins(top=margin, right=margin, bottom=margin, left=margin)


def _question_chrome_height(
    *,
    question_header_height: float,
    question_separator_height: float,
) -> float:
    header_height = _non_negative_float(
        question_header_height,
        field_name="question_header_height",
    )
    separator_height = _non_negative_float(
        question_separator_height,
        field_name="question_separator_height",
    )
    return header_height + separator_height


def _non_negative_float(value: Any, *, field_name: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field_name} must be a number") from exc
    if number < 0:
        raise ValueError(f"{field_name} must not be negative")
    return number


def _new_page_cursor(*, page_number: int, page: PageLayoutModel) -> _PageCursor:
    return _PageCursor(
        page_number=page_number,
        y_by_column={
            "left": page.margins.top,
            "right": page.margins.top,
        },
        current_column="left",
    )


def _question_to_dict(question: Any) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if isinstance(question, Mapping):
        data.update(dict(question))
    elif hasattr(question, "to_dict"):
        converted = question.to_dict()
        if isinstance(converted, Mapping):
            data.update(dict(converted))
    elif is_dataclass(question):
        converted = asdict(question)
        if isinstance(converted, Mapping):
            data.update(dict(converted))

    for field_name in (
        "position",
        "image_width_px",
        "image_height_px",
        "width_px",
        "height_px",
        "image_width",
        "image_height",
        "width",
        "height",
        "image_size",
        "image_path",
        "bank_image_path",
        "current_image_path",
        "review_current_image_path",
    ):
        if field_name not in data and hasattr(question, field_name):
            data[field_name] = getattr(question, field_name)

    return data


def _question_position(question: Mapping[str, Any], *, fallback: int) -> int:
    raw_position = question.get("position", fallback)
    try:
        position = int(raw_position)
    except (TypeError, ValueError):
        return fallback
    return position if position > 0 else fallback


def _question_image_size(question_data: Mapping[str, Any], question: Any) -> _ImageSize:
    width = _first_number(
        question_data,
        ("image_width_px", "width_px", "image_width", "width"),
    )
    height = _first_number(
        question_data,
        ("image_height_px", "height_px", "image_height", "height"),
    )
    if width is not None and height is not None:
        return _valid_image_size(width=width, height=height)

    size_from_field = _image_size_from_structured_field(question_data)
    if size_from_field is not None:
        return size_from_field

    size_from_path = _image_size_from_path(question_data, question)
    if size_from_path is not None:
        return size_from_path

    raise ValueError(
        "question must expose image_width_px/image_height_px or an image path"
    )


def _first_number(
    data: Mapping[str, Any],
    field_names: tuple[str, ...],
) -> float | None:
    for field_name in field_names:
        number = _as_positive_float(data.get(field_name))
        if number is not None:
            return number
    return None


def _as_positive_float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if number <= 0:
        return None
    return number


def _image_size_from_structured_field(
    data: Mapping[str, Any],
) -> _ImageSize | None:
    raw_size = data.get("image_size")
    if isinstance(raw_size, Mapping):
        width = _first_number(raw_size, ("width_px", "image_width_px", "width"))
        height = _first_number(raw_size, ("height_px", "image_height_px", "height"))
        if width is not None and height is not None:
            return _valid_image_size(width=width, height=height)
    if isinstance(raw_size, (list, tuple)) and len(raw_size) >= 2:
        width = _as_positive_float(raw_size[0])
        height = _as_positive_float(raw_size[1])
        if width is not None and height is not None:
            return _valid_image_size(width=width, height=height)
    return None


def _image_size_from_path(
    question_data: Mapping[str, Any],
    question: Any,
) -> _ImageSize | None:
    for field_name in (
        "image_path",
        "bank_image_path",
        "current_image_path",
        "review_current_image_path",
    ):
        raw_path = question_data.get(field_name)
        if raw_path is None and hasattr(question, field_name):
            raw_path = getattr(question, field_name)
        if raw_path is None:
            continue
        size = _read_image_size(raw_path)
        if size is not None:
            return size
    return None


def _read_image_size(raw_path: Any) -> _ImageSize | None:
    try:
        image_path = Path(raw_path)
    except TypeError:
        return None
    if not image_path.exists() or not image_path.is_file():
        return None
    try:
        from PIL import Image

        with Image.open(image_path) as image:
            width, height = image.size
    except Exception:
        return None
    return _valid_image_size(width=float(width), height=float(height))


def _valid_image_size(*, width: float, height: float) -> _ImageSize:
    normalized_width = _as_positive_float(width)
    normalized_height = _as_positive_float(height)
    if normalized_width is None or normalized_height is None:
        raise ValueError("question image dimensions must be positive")
    return _ImageSize(width=normalized_width, height=normalized_height)


def _classify_layout_mode(
    *,
    image_size: _ImageSize,
    page: PageLayoutModel,
    min_readable_scale: float,
    question_chrome_height: float,
) -> str:
    single_column_width = page.columns[0].rect.width
    max_image_height = page.usable_height - question_chrome_height
    single_scale = _fit_size(
        image_size=image_size,
        max_width=single_column_width,
        max_height=max_image_height,
    ).scale
    page_scale = _fit_size(
        image_size=image_size,
        max_width=page.usable_width,
        max_height=max_image_height,
    ).scale

    if _requires_full_page(
        image_size=image_size,
        page_scale=page_scale,
        min_readable_scale=min_readable_scale,
    ):
        return "full_page"
    if image_size.aspect_ratio >= WIDE_ASPECT_RATIO:
        return "double_column"
    if image_size.aspect_ratio <= TALL_ASPECT_RATIO:
        return "full_page"
    if single_scale < min_readable_scale <= page_scale:
        return "double_column"
    if single_scale < min_readable_scale:
        return "full_page"
    return "single_column"


def _requires_full_page(
    *,
    image_size: _ImageSize,
    page_scale: float,
    min_readable_scale: float,
) -> bool:
    if page_scale < min_readable_scale:
        return True
    return max(image_size.width, image_size.height) >= FULL_PAGE_SOURCE_EDGE_PX


def _place_question(
    *,
    cursor: _PageCursor,
    page: PageLayoutModel,
    image_size: _ImageSize,
    position: int,
    layout_mode: str,
    vertical_gap: float,
    question_header_height: float,
    question_separator_height: float,
) -> QuestionPlacement:
    if layout_mode == "single_column":
        return _place_single_column_question(
            cursor=cursor,
            page=page,
            image_size=image_size,
            position=position,
            vertical_gap=vertical_gap,
            question_header_height=question_header_height,
            question_separator_height=question_separator_height,
        )
    if layout_mode == "double_column":
        return _place_spanning_question(
            cursor=cursor,
            page=page,
            image_size=image_size,
            position=position,
            layout_mode="double_column",
            column="both",
            vertical_gap=vertical_gap,
            question_header_height=question_header_height,
            question_separator_height=question_separator_height,
        )
    return _place_full_page_question(
        cursor=cursor,
        page=page,
        image_size=image_size,
        position=position,
        vertical_gap=vertical_gap,
        question_header_height=question_header_height,
        question_separator_height=question_separator_height,
    )


def _place_single_column_question(
    *,
    cursor: _PageCursor,
    page: PageLayoutModel,
    image_size: _ImageSize,
    position: int,
    vertical_gap: float,
    question_header_height: float,
    question_separator_height: float,
) -> QuestionPlacement:
    question_chrome_height = _question_chrome_height(
        question_header_height=question_header_height,
        question_separator_height=question_separator_height,
    )
    scaled = _fit_size(
        image_size=image_size,
        max_width=page.columns[0].rect.width,
        max_height=page.usable_height - question_chrome_height,
    )
    block_height = question_chrome_height + scaled.height
    if not _fits_in_column(cursor, page, block_height):
        _advance_single_column(cursor, page)
    if not _fits_in_column(cursor, page, block_height):
        _advance_to_next_page(cursor, page)

    column = _column_by_name(page, cursor.current_column)
    block_rect = LayoutRect(
        x=column.rect.x,
        y=cursor.y_by_column[cursor.current_column],
        width=column.rect.width,
        height=block_height,
    )
    image_rect = LayoutRect(
        x=block_rect.x + (block_rect.width - scaled.width) / 2,
        y=block_rect.y + question_header_height + question_separator_height,
        width=scaled.width,
        height=scaled.height,
    )
    placement = _build_placement(
        position=position,
        page_number=cursor.page_number,
        layout_mode="single_column",
        column=cursor.current_column,
        rect=block_rect,
        image_rect=image_rect,
        image_size=image_size,
        scale=scaled.scale,
    )
    cursor.y_by_column[cursor.current_column] = (
        block_rect.y + block_rect.height + vertical_gap
    )
    return placement


def _place_spanning_question(
    *,
    cursor: _PageCursor,
    page: PageLayoutModel,
    image_size: _ImageSize,
    position: int,
    layout_mode: str,
    column: str,
    vertical_gap: float,
    question_header_height: float,
    question_separator_height: float,
) -> QuestionPlacement:
    question_chrome_height = _question_chrome_height(
        question_header_height=question_header_height,
        question_separator_height=question_separator_height,
    )
    scaled = _fit_size(
        image_size=image_size,
        max_width=page.usable_width,
        max_height=page.usable_height - question_chrome_height,
    )
    block_height = question_chrome_height + scaled.height
    y_position = max(cursor.y_by_column.values())
    if not _fits_from_y(page, y_position, block_height):
        _advance_to_next_page(cursor, page)
        y_position = page.margins.top

    block_rect = LayoutRect(
        x=page.margins.left,
        y=y_position,
        width=page.usable_width,
        height=block_height,
    )
    image_rect = LayoutRect(
        x=block_rect.x + (block_rect.width - scaled.width) / 2,
        y=block_rect.y + question_header_height + question_separator_height,
        width=scaled.width,
        height=scaled.height,
    )
    placement = _build_placement(
        position=position,
        page_number=cursor.page_number,
        layout_mode=layout_mode,
        column=column,
        rect=block_rect,
        image_rect=image_rect,
        image_size=image_size,
        scale=scaled.scale,
    )
    next_y = block_rect.y + block_rect.height + vertical_gap
    cursor.y_by_column["left"] = next_y
    cursor.y_by_column["right"] = next_y
    cursor.current_column = "left"
    return placement


def _place_full_page_question(
    *,
    cursor: _PageCursor,
    page: PageLayoutModel,
    image_size: _ImageSize,
    position: int,
    vertical_gap: float,
    question_header_height: float,
    question_separator_height: float,
) -> QuestionPlacement:
    if _page_has_content(cursor, page):
        _advance_to_next_page(cursor, page)

    placement = _place_spanning_question(
        cursor=cursor,
        page=page,
        image_size=image_size,
        position=position,
        layout_mode="full_page",
        column="full_page",
        vertical_gap=vertical_gap,
        question_header_height=question_header_height,
        question_separator_height=question_separator_height,
    )
    consumed_y = page.margins.top + page.usable_height + vertical_gap
    cursor.y_by_column["left"] = consumed_y
    cursor.y_by_column["right"] = consumed_y
    cursor.current_column = "left"
    return placement


def _fits_in_column(
    cursor: _PageCursor,
    page: PageLayoutModel,
    height: float,
) -> bool:
    return _fits_from_y(page, cursor.y_by_column[cursor.current_column], height)


def _fits_from_y(page: PageLayoutModel, y_position: float, height: float) -> bool:
    return y_position + height <= page.height - page.margins.bottom + 0.0001


def _advance_single_column(cursor: _PageCursor, page: PageLayoutModel) -> None:
    if cursor.current_column == "left":
        cursor.current_column = "right"
    else:
        _advance_to_next_page(cursor, page)


def _advance_to_next_page(cursor: _PageCursor, page: PageLayoutModel) -> None:
    next_cursor = _new_page_cursor(page_number=cursor.page_number + 1, page=page)
    cursor.page_number = next_cursor.page_number
    cursor.y_by_column = next_cursor.y_by_column
    cursor.current_column = next_cursor.current_column


def _page_has_content(cursor: _PageCursor, page: PageLayoutModel) -> bool:
    return any(y > page.margins.top for y in cursor.y_by_column.values())


def _column_by_name(page: PageLayoutModel, name: str) -> LayoutColumn:
    for column in page.columns:
        if column.name == name:
            return column
    raise ValueError(f"unknown layout column: {name}")


def _fit_size(
    *,
    image_size: _ImageSize,
    max_width: float,
    max_height: float,
) -> _ScaledSize:
    scale = min(max_width / image_size.width, max_height / image_size.height)
    return _ScaledSize(
        width=image_size.width * scale,
        height=image_size.height * scale,
        scale=scale,
    )


def _build_placement(
    *,
    position: int,
    page_number: int,
    layout_mode: str,
    column: str,
    rect: LayoutRect,
    image_rect: LayoutRect,
    image_size: _ImageSize,
    scale: float,
) -> QuestionPlacement:
    return QuestionPlacement(
        position=position,
        page_number=page_number,
        layout_mode=layout_mode,
        column=column,
        rect=rect,
        image_rect=image_rect,
        image_width_px=image_size.width,
        image_height_px=image_size.height,
        scale=scale,
    )


__all__ = [
    "A4_PORTRAIT_HEIGHT",
    "A4_PORTRAIT_WIDTH",
    "DEFAULT_COLUMN_GAP",
    "DEFAULT_MIN_READABLE_SCALE",
    "DEFAULT_PAGE_MARGIN",
    "DEFAULT_QUESTION_HEADER_HEIGHT",
    "DEFAULT_QUESTION_SEPARATOR_HEIGHT",
    "DEFAULT_VERTICAL_GAP",
    "LAYOUT_VERSION",
    "LayoutColumn",
    "LayoutMargins",
    "LayoutRect",
    "PageLayoutModel",
    "PrintLayoutPlan",
    "QuestionPlacement",
    "plan_print_layout",
]
