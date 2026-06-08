from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from tests.fixtures.bank_factory import object_to_dict


class PublicPdfContentContractTests(unittest.TestCase):
    def test_loads_pdf_cover_message_from_content_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            content_dir = Path(tempdir) / "content"
            _write_content_file(
                content_dir,
                "pdf_cover_message.md",
                "Practica por temas con un simulacro imprimible de AdmiLab.\n",
            )

            result = _load_pdf_cover_message(content_dir=content_dir)

        self.assertEqual(
            "Practica por temas con un simulacro imprimible de AdmiLab.",
            result["message"],
        )
        self.assertEqual([], result["warnings"])

    def test_cover_message_uses_fallback_when_file_does_not_exist(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            content_dir = Path(tempdir) / "content"

            result = _load_pdf_cover_message(content_dir=content_dir)

        self.assertIsInstance(result["message"], str)
        self.assertTrue(result["message"].strip())
        self.assertIn("AdmiLab", result["message"])
        _assert_warning_code(self, result, "pdf_cover_message_missing")

    def test_cover_message_warns_when_file_is_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            content_dir = Path(tempdir) / "content"
            _write_content_file(content_dir, "pdf_cover_message.md", " \n\t\n")

            result = _load_pdf_cover_message(content_dir=content_dir)

        self.assertIsInstance(result["message"], str)
        self.assertTrue(result["message"].strip())
        _assert_warning_code(self, result, "pdf_cover_message_empty")

    def test_loads_pdf_motivational_phrases_from_yaml(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            content_dir = Path(tempdir) / "content"
            _write_content_file(
                content_dir,
                "pdf_motivational_phrases.yaml",
                """
phrases:
  - "Entrena con calma: una pregunta a la vez tambien suma."
  - "La constancia vuelve familiar lo dificil."
""",
            )

            result = _load_pdf_motivational_phrases(content_dir=content_dir)

        self.assertEqual(
            [
                "Entrena con calma: una pregunta a la vez tambien suma.",
                "La constancia vuelve familiar lo dificil.",
            ],
            result["phrases"],
        )
        self.assertEqual([], result["warnings"])

    def test_motivational_phrases_ignore_invalid_or_empty_entries(self) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            content_dir = Path(tempdir) / "content"
            _write_content_file(
                content_dir,
                "pdf_motivational_phrases.yaml",
                """
phrases:
  - "La constancia vuelve familiar lo dificil."
  - ""
  - "   "
  - 42
  - false
""",
            )

            result = _load_pdf_motivational_phrases(content_dir=content_dir)

        self.assertEqual(["La constancia vuelve familiar lo dificil."], result["phrases"])
        _assert_warning_code(self, result, "pdf_motivational_phrase_invalid")

    def test_selects_motivational_phrase_reproducibly_with_generation_id(self) -> None:
        phrases = [
            "Entrena con calma.",
            "La constancia vuelve familiar lo dificil.",
            "Cada simulacro ordena mejor tu practica.",
        ]

        first = _select_motivational_phrase(
            phrases,
            generation_id="exam_20260606T074728Z_8836cd",
        )
        second = _select_motivational_phrase(
            phrases,
            generation_id="exam_20260606T074728Z_8836cd",
        )
        different_generation = _select_motivational_phrase(
            phrases,
            generation_id="exam_20260606T080000Z_a1b2c3",
        )

        self.assertEqual(first["phrase"], second["phrase"])
        self.assertIn(first["phrase"], phrases)
        self.assertIn(different_generation["phrase"], phrases)

    def test_generates_without_motivational_phrase_when_no_valid_phrases_exist(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as tempdir:
            content_dir = Path(tempdir) / "content"
            _write_content_file(
                content_dir,
                "pdf_motivational_phrases.yaml",
                """
phrases:
  - ""
  - 123
""",
            )

            loaded = _load_pdf_motivational_phrases(content_dir=content_dir)
            selected = _select_motivational_phrase(
                loaded["phrases"],
                generation_id="exam_20260606T074728Z_8836cd",
            )

        self.assertEqual([], loaded["phrases"])
        self.assertIsNone(selected["phrase"])
        _assert_warning_code(self, loaded, "pdf_motivational_phrase_invalid")


def _load_pdf_cover_message(*, content_dir: Path) -> dict[str, Any]:
    from admilab.exams.pdf_content import load_pdf_cover_message

    return object_to_dict(load_pdf_cover_message(content_dir=content_dir))


def _load_pdf_motivational_phrases(*, content_dir: Path) -> dict[str, Any]:
    from admilab.exams.pdf_content import load_pdf_motivational_phrases

    return object_to_dict(load_pdf_motivational_phrases(content_dir=content_dir))


def _select_motivational_phrase(
    phrases: list[str],
    *,
    generation_id: str,
    random_seed: int | None = None,
) -> dict[str, Any]:
    from admilab.exams.pdf_content import select_motivational_phrase

    result = select_motivational_phrase(
        phrases,
        generation_id=generation_id,
        random_seed=random_seed,
    )
    if result is None or isinstance(result, str):
        return {"phrase": result}
    return object_to_dict(result)


def _write_content_file(content_dir: Path, filename: str, text: str) -> Path:
    content_dir.mkdir(parents=True, exist_ok=True)
    path = content_dir / filename
    path.write_text(text, encoding="utf-8")
    return path


def _assert_warning_code(
    test_case: unittest.TestCase,
    result: dict[str, Any],
    expected_code: str,
) -> None:
    warnings = result.get("warnings")
    test_case.assertIsInstance(warnings, list)
    codes = [warning.get("code") for warning in warnings if isinstance(warning, dict)]
    test_case.assertIn(expected_code, codes)


if __name__ == "__main__":
    unittest.main()
