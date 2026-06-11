from __future__ import annotations

import unittest
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[1]
UNI_TAXONOMY_PATH = PROJECT_ROOT / "taxonomy" / "uni.yaml"
EXAM_PROFILES_PATH = PROJECT_ROOT / "taxonomy" / "exam_profiles.yaml"


class PublicCodePreviewContractTests(unittest.TestCase):
    def test_encode_request_fills_current_versions_and_preview_url(self) -> None:
        from admilab.public_codes import decode_public_code
        from admilab.public_codes.preview import encode_public_selection_request

        result = encode_public_selection_request(
            _selection_without_versions(),
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
        )

        self.assertTrue(result["code"].startswith("AD2-"), result)
        self.assertEqual("v2", result["version"])
        self.assertEqual(
            f"/api/codes/{result['code']}/preview",
            result["preview_url"],
        )
        decoded = decode_public_code(
            result["code"],
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
        )
        self.assertEqual(1, decoded["taxonomy_version"])
        self.assertEqual(1, decoded["profiles_version"])

    def test_preview_returns_readable_summary_without_bank(self) -> None:
        from admilab.public_codes.preview import (
            build_public_code_preview,
            encode_public_selection_request,
        )

        code = encode_public_selection_request(
            _selection_without_versions(),
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
        )["code"]

        preview = build_public_code_preview(
            code,
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
            bank_db_path=PROJECT_ROOT / "data" / "does-not-exist.sqlite",
        )

        self.assertTrue(preview["ok"], preview)
        self.assertEqual({"id": "uni", "label": "UNI"}, preview["university"])
        self.assertEqual("matematica", preview["exam"]["id"])
        self.assertEqual(40, preview["total_questions"])
        self.assertIsNone(preview["can_generate"])
        self.assertIsNone(preview["availability"])

        courses = _entries_by_id(preview["courses"])
        self.assertEqual("all_topics", courses["algebra"]["mode"])
        self.assertEqual("topic_range", courses["geometria"]["mode"])
        self.assertEqual("explicit_topics", courses["trigonometria"]["mode"])
        self.assertEqual(10, courses["algebra"]["quota"])
        self.assertGreater(len(courses["algebra"]["topics"]), 0)

    def test_preview_reports_version_mismatch_as_warning(self) -> None:
        from admilab.public_codes import encode_public_selection
        from admilab.public_codes.preview import build_public_code_preview

        selection = _selection_without_versions()
        selection["taxonomy_version"] = 999
        selection["profiles_version"] = 999
        code = encode_public_selection(selection)

        preview = build_public_code_preview(
            code,
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
        )

        warning_codes = {warning["code"] for warning in preview["warnings"]}
        self.assertIn("taxonomy_version_mismatch", warning_codes)
        self.assertIn("profiles_version_mismatch", warning_codes)


def _selection_without_versions() -> dict[str, Any]:
    return {
        "university": "uni",
        "exam_type": "matematica",
        "course_selections": [
            {"course": "algebra", "mode": "all_topics"},
            {
                "course": "geometria",
                "mode": "topic_range",
                "from_topic": "triangulos",
                "to_topic": "poligonos",
            },
            {
                "course": "trigonometria",
                "mode": "explicit_topics",
                "topics": [
                    "identidades_trigonometricas",
                    "circunferencia_trigonometrica",
                ],
            },
        ],
    }


def _entries_by_id(entries: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {entry["id"]: entry for entry in entries}
