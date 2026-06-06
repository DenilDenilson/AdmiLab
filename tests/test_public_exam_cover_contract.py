from __future__ import annotations

import dataclasses
import unittest
from pathlib import Path
from typing import Any


CONTENT_DIR = Path("content")
GENERATION_ID = "exam_20260606T074728Z_8836cd"


class PublicExamCoverContractTests(unittest.TestCase):
    def test_public_cover_includes_identity_summary_and_editorial_blocks(self) -> None:
        cover = _build_public_cover_page(
            generation_id=GENERATION_ID,
            generated_at="2026-06-06",
            request=_cover_request(alias="Dani - Bloque Junio"),
            content_dir=CONTENT_DIR,
        )

        page = _page(cover)
        text = _visible_text(cover)

        self.assertEqual((595, 842), _rounded_page_size(page))
        self.assertGreater(float(page["height"]), float(page["width"]))
        for expected_fragment in [
            "AdmiLab",
            "AdmiLab.pe",
            "UNI",
            "Simulacro personalizado",
            "Aritmetica",
            "Algebra",
            "Razones y proporciones",
            "Funciones",
            "12",
            "2026-06-06",
            "Dani - Bloque Junio",
            "8836cd",
            "AdmiLab ayuda a practicar por temas",
            "Estamos preparando mejoras",
        ]:
            self.assertIn(expected_fragment, text)

    def test_public_cover_without_alias_does_not_show_technical_placeholder(
        self,
    ) -> None:
        cover = _build_public_cover_page(
            generation_id=GENERATION_ID,
            generated_at="2026-06-06",
            request=_cover_request(alias=None),
            content_dir=CONTENT_DIR,
        )

        text = _visible_text(cover)

        for forbidden_fragment in [
            "None",
            "none",
            "null",
            "NULL",
            "undefined",
            "N/A",
            "sin_dato",
        ]:
            self.assertNotIn(forbidden_fragment, text)

    def test_dynamic_request_uses_university_acronym_without_breaking_topics(
        self,
    ) -> None:
        cover = _build_public_cover_page(
            generation_id=GENERATION_ID,
            generated_at="2026-06-06",
            request={
                "university": "uni",
                "exam_type": "simulacro_personalizado",
                "course_quotas": [{"course": "aritmetica", "quota": 4}],
                "topic_selections": [
                    {
                        "course": "aritmetica",
                        "mode": "topic_range",
                        "from_topic": "razones_y_proporciones",
                        "to_topic": "razones_y_proporciones",
                    }
                ],
                "total_quota": 4,
            },
            content_dir=CONTENT_DIR,
        )

        text = _visible_text(cover)

        self.assertIn("Universidad: UNI", text)
        self.assertNotIn("Universidad: Uni", text)
        self.assertIn("Aritmetica", text)
        self.assertIn("Razones y Proporciones", text)


def _build_public_cover_page(**kwargs: Any) -> dict[str, Any]:
    from admilab.exams.pdf_cover import build_public_cover_page

    return _to_json_ready(build_public_cover_page(**kwargs))


def _cover_request(*, alias: str | None) -> dict[str, Any]:
    return {
        "university": "UNI",
        "exam_type": "Simulacro personalizado",
        "course": ["Aritmetica", "Algebra"],
        "topic_summary": "Aritmetica: Razones y proporciones; Algebra: Funciones",
        "question_count": 12,
        "alias": alias,
    }


def _page(cover: dict[str, Any]) -> dict[str, Any]:
    page = cover.get("page")
    if page is None:
        page = cover.get("page_model")
    if page is None:
        raise AssertionError("cover page must expose page or page_model")
    page_data = _to_json_ready(page)
    if not isinstance(page_data, dict):
        raise AssertionError(f"cover page model must be a mapping: {page_data!r}")
    return page_data


def _rounded_page_size(page: dict[str, Any]) -> tuple[int, int]:
    if "width" in page and "height" in page:
        return (round(float(page["width"])), round(float(page["height"])))
    size = page.get("size")
    if isinstance(size, (list, tuple)) and len(size) == 2:
        return (round(float(size[0])), round(float(size[1])))
    raise AssertionError(f"page must expose width/height or size: {page}")


def _visible_text(cover: dict[str, Any]) -> str:
    fragments: list[str] = []
    for key in ("text", "lines", "sections"):
        if key in cover:
            fragments.extend(_collect_visible_text(cover[key]))
    if not fragments:
        raise AssertionError("cover must expose visible text via text, lines, or sections")
    return "\n".join(fragments)


def _collect_visible_text(value: Any) -> list[str]:
    value = _to_json_ready(value)
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return [str(value)]
    if isinstance(value, list):
        fragments: list[str] = []
        for item in value:
            fragments.extend(_collect_visible_text(item))
        return fragments
    if isinstance(value, dict):
        fragments = []
        for item in value.values():
            fragments.extend(_collect_visible_text(item))
        return fragments
    return [str(value)]


def _to_json_ready(value: Any) -> Any:
    if dataclasses.is_dataclass(value):
        return dataclasses.asdict(value)
    if hasattr(value, "to_dict"):
        return value.to_dict()
    return value


if __name__ == "__main__":
    unittest.main()
