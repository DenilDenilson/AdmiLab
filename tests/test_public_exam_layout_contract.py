from __future__ import annotations

import dataclasses
import math
import unittest
from collections import Counter
from typing import Any


class PublicExamLayoutContractTests(unittest.TestCase):
    def test_uses_a4_portrait_two_column_page_model(self) -> None:
        layout = _plan_print_layout([_question(1, 800, 600)])

        page = _page(layout)

        self.assertEqual((595, 842), _rounded_page_size(page))
        self.assertGreater(float(page["height"]), float(page["width"]))
        self.assertEqual(2, _column_count(layout))

    def test_normal_question_uses_one_column(self) -> None:
        layout = _plan_print_layout([_question(1, 800, 600)])

        placement = _placement_by_position(layout, 1)

        self.assertEqual("single_column", placement["layout_mode"])
        self.assertEqual("left", placement["column"])
        self.assertLessEqual(_rect(placement)["width"], _single_column_width(layout))

    def test_wide_question_uses_both_columns(self) -> None:
        layout = _plan_print_layout([_question(1, 2200, 500)])

        placement = _placement_by_position(layout, 1)

        self.assertEqual("double_column", placement["layout_mode"])
        self.assertEqual("both", placement["column"])
        self.assertGreater(_rect(placement)["width"], _single_column_width(layout))
        self.assertLessEqual(_rect(placement)["width"], _usable_page_width(layout))

    def test_very_tall_question_uses_both_columns_or_full_page(self) -> None:
        layout = _plan_print_layout([_question(1, 700, 2800)])

        placement = _placement_by_position(layout, 1)

        self.assertIn(placement["layout_mode"], {"double_column", "full_page"})
        self.assertIn(placement["column"], {"both", "full_page"})

    def test_exceptionally_large_question_uses_full_page(self) -> None:
        layout = _plan_print_layout([_question(1, 2600, 4200)])

        placement = _placement_by_position(layout, 1)

        self.assertEqual("full_page", placement["layout_mode"])
        self.assertEqual("full_page", placement["column"])

    def test_flow_fills_left_then_right_then_new_page(self) -> None:
        layout = _plan_print_layout(
            [_question(position, 900, 700) for position in range(1, 21)]
        )

        placements = _placements(layout)
        positions = [placement["position"] for placement in placements]
        page_one = [
            placement
            for placement in placements
            if placement["page_number"] == 1
            and placement["layout_mode"] == "single_column"
        ]

        self.assertEqual(list(range(1, 21)), positions)
        first_right_index = next(
            index
            for index, placement in enumerate(page_one)
            if placement["column"] == "right"
        )
        self.assertGreater(first_right_index, 0)
        self.assertTrue(
            all(
                placement["column"] == "left"
                for placement in page_one[:first_right_index]
            )
        )
        self.assertTrue(
            all(
                placement["column"] == "right"
                for placement in page_one[first_right_index:]
            )
        )

        first_page_two = next(
            placement for placement in placements if placement["page_number"] == 2
        )
        self.assertEqual("left", first_page_two["column"])

    def test_preserves_question_image_aspect_ratio(self) -> None:
        layout = _plan_print_layout([_question(1, 900, 600)])

        image_rect = _image_rect(_placement_by_position(layout, 1))

        self.assertTrue(
            math.isclose(
                image_rect["width"] / image_rect["height"],
                900 / 600,
                rel_tol=0.001,
            )
        )

    def test_does_not_split_a_question_between_pages(self) -> None:
        layout = _plan_print_layout(
            [
                _question(1, 800, 600),
                _question(2, 700, 2800),
                _question(3, 900, 700),
            ]
        )

        placements = _placements(layout)
        position_counts = Counter(placement["position"] for placement in placements)

        self.assertEqual({1: 1, 2: 1, 3: 1}, dict(position_counts))
        for placement in placements:
            self.assertEqual(
                placement["page_number"],
                placement.get("end_page_number", placement["page_number"]),
            )
            self.assertFalse(placement.get("continues_on_next_page", False))
            _assert_rect_fits_inside_page(self, _rect(placement), _page(layout))


def _plan_print_layout(questions: list[dict[str, Any]]) -> dict[str, Any]:
    from admilab.exams.pdf_layout import plan_print_layout

    return _as_dict(plan_print_layout(questions=questions))


def _question(position: int, image_width_px: int, image_height_px: int) -> dict[str, Any]:
    return {
        "position": position,
        "display_metadata": f"{position}. Aritmetica - UNI",
        "image_width_px": image_width_px,
        "image_height_px": image_height_px,
    }


def _page(layout: dict[str, Any]) -> dict[str, Any]:
    page = layout.get("page")
    if page is None:
        page = layout.get("page_model")
    if page is None:
        raise AssertionError("layout must expose page or page_model")
    return _as_dict(page)


def _placements(layout: dict[str, Any]) -> list[dict[str, Any]]:
    placements = layout.get("placements")
    if placements is None:
        raise AssertionError("layout must expose placements")
    return [_as_dict(placement) for placement in placements]


def _placement_by_position(layout: dict[str, Any], position: int) -> dict[str, Any]:
    for placement in _placements(layout):
        if placement.get("position") == position:
            return placement
    raise AssertionError(f"layout must include a placement for question {position}")


def _column_count(layout: dict[str, Any]) -> int:
    if "column_count" in layout:
        return int(layout["column_count"])
    if "columns" in layout and isinstance(layout["columns"], int):
        return int(layout["columns"])
    columns = layout.get("columns")
    if isinstance(columns, list):
        return len(columns)
    page = _page(layout)
    if "columns" in page and isinstance(page["columns"], int):
        return int(page["columns"])
    if "columns" in page and isinstance(page["columns"], list):
        return len(page["columns"])
    raise AssertionError("layout must expose a two-column page model")


def _single_column_width(layout: dict[str, Any]) -> float:
    columns = layout.get("columns")
    if isinstance(columns, list) and columns:
        return float(_rect(columns[0])["width"])
    page = _page(layout)
    if isinstance(page.get("columns"), list) and page["columns"]:
        return float(_rect(page["columns"][0])["width"])
    usable_width = _usable_page_width(layout)
    column_gap = float(layout.get("column_gap", page.get("column_gap", 0)))
    return (usable_width - column_gap) / 2


def _usable_page_width(layout: dict[str, Any]) -> float:
    page = _page(layout)
    if "usable_width" in layout:
        return float(layout["usable_width"])
    if "usable_width" in page:
        return float(page["usable_width"])
    margins = _margins(layout)
    return float(page["width"]) - margins["left"] - margins["right"]


def _margins(layout: dict[str, Any]) -> dict[str, float]:
    page = _page(layout)
    raw_margins = layout.get("margins", page.get("margins", 48))
    if isinstance(raw_margins, dict):
        return {
            "left": float(raw_margins.get("left", 0)),
            "right": float(raw_margins.get("right", 0)),
            "top": float(raw_margins.get("top", 0)),
            "bottom": float(raw_margins.get("bottom", 0)),
        }
    margin = float(raw_margins)
    return {"left": margin, "right": margin, "top": margin, "bottom": margin}


def _rect(value: Any) -> dict[str, float]:
    data = _as_dict(value)
    if "rect" in data:
        data = _as_dict(data["rect"])
    required = {"x", "y", "width", "height"}
    if not required.issubset(data):
        raise AssertionError("placement rectangles must expose x, y, width, and height")
    return {
        "x": float(data["x"]),
        "y": float(data["y"]),
        "width": float(data["width"]),
        "height": float(data["height"]),
    }


def _image_rect(placement: dict[str, Any]) -> dict[str, float]:
    for key in ("image_rect", "image_box", "rendered_image_rect"):
        if key in placement:
            return _rect(placement[key])
    raise AssertionError("placements must expose the rendered image rectangle")


def _rounded_page_size(page: dict[str, Any]) -> tuple[int, int]:
    return (round(float(page["width"])), round(float(page["height"])))


def _assert_rect_fits_inside_page(
    test_case: unittest.TestCase,
    rect: dict[str, float],
    page: dict[str, Any],
) -> None:
    test_case.assertGreaterEqual(rect["x"], 0)
    test_case.assertGreaterEqual(rect["y"], 0)
    test_case.assertLessEqual(rect["x"] + rect["width"], float(page["width"]))
    test_case.assertLessEqual(rect["y"] + rect["height"], float(page["height"]))


def _as_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "to_dict"):
        result = value.to_dict()
        if not isinstance(result, dict):
            raise AssertionError("to_dict() must return a dict")
        return result
    if dataclasses.is_dataclass(value):
        return dataclasses.asdict(value)
    raise AssertionError("Expected a dict, dataclass, or object with to_dict().")


if __name__ == "__main__":
    unittest.main()
