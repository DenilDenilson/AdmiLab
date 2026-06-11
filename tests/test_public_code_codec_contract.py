from __future__ import annotations

import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
UNI_TAXONOMY_PATH = PROJECT_ROOT / "taxonomy" / "uni.yaml"
EXAM_PROFILES_PATH = PROJECT_ROOT / "taxonomy" / "exam_profiles.yaml"


class PublicCodeCodecContractTests(unittest.TestCase):
    def test_roundtrip_preserves_academic_selection_only(self) -> None:
        from admilab.public_codes import decode_public_code, encode_public_selection

        code = encode_public_selection(_selection())
        decoded = decode_public_code(code)

        self.assertTrue(code.startswith("AD-"), code)
        self.assertEqual(
            {
                "version": "v1",
                "university": "uni",
                "exam_type": "matematica",
                "taxonomy_version": 1,
                "profiles_version": 1,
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
                            "circunferencia_trigonometrica",
                            "identidades_trigonometricas",
                        ],
                    },
                ],
            },
            decoded,
        )

    def test_compact_roundtrip_preserves_selection_with_context(self) -> None:
        from admilab.public_codes import (
            decode_public_code,
            encode_compact_public_selection,
        )

        code = encode_compact_public_selection(
            _selection(version="v2"),
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
        )
        decoded = decode_public_code(
            code,
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
        )

        self.assertTrue(code.startswith("AD2-"), code)
        self.assertTrue(
            code.startswith("AD2-UM-V01.01-A*-GR02.03-TE04.07-"),
            code,
        )
        self.assertEqual(
            {
                "version": "v2",
                "university": "uni",
                "exam_type": "matematica",
                "taxonomy_version": 1,
                "profiles_version": 1,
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
                            "circunferencia_trigonometrica",
                            "identidades_trigonometricas",
                        ],
                    },
                ],
            },
            decoded,
        )

    def test_compact_code_is_shorter_than_v1(self) -> None:
        from admilab.public_codes import (
            encode_compact_public_selection,
            encode_public_selection,
        )

        v1_code = encode_public_selection(_selection())
        v2_code = encode_compact_public_selection(
            _selection(version="v2"),
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
        )

        self.assertLess(len(v2_code), len(v1_code) // 2)

    def test_checksum_mismatch_fails_with_public_error(self) -> None:
        from admilab.public_codes import (
            PublicCodeError,
            decode_public_code,
            encode_public_selection,
        )

        code = encode_public_selection(_selection())
        replacement = "A" if code[-1] != "A" else "B"
        bad_code = code[:-1] + replacement

        with self.assertRaises(PublicCodeError) as raised:
            decode_public_code(bad_code)

        self.assertEqual("checksum_mismatch", raised.exception.code)

    def test_compact_checksum_mismatch_fails_with_public_error(self) -> None:
        from admilab.public_codes import (
            PublicCodeError,
            decode_public_code,
            encode_compact_public_selection,
        )

        code = encode_compact_public_selection(
            _selection(version="v2"),
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
        )
        replacement = "A" if code[-1] != "A" else "B"
        bad_code = code[:-1] + replacement

        with self.assertRaises(PublicCodeError) as raised:
            decode_public_code(
                bad_code,
                taxonomy_path=UNI_TAXONOMY_PATH,
                profiles_path=EXAM_PROFILES_PATH,
            )

        self.assertEqual("checksum_mismatch", raised.exception.code)

    def test_compact_code_requires_catalog_context(self) -> None:
        from admilab.public_codes import (
            PublicCodeError,
            decode_public_code,
            encode_compact_public_selection,
        )

        code = encode_compact_public_selection(
            _selection(version="v2"),
            taxonomy_path=UNI_TAXONOMY_PATH,
            profiles_path=EXAM_PROFILES_PATH,
        )

        with self.assertRaises(PublicCodeError) as raised:
            decode_public_code(code)

        self.assertEqual("code_context_required", raised.exception.code)

    def test_compact_code_rejects_unknown_academic_codes_with_valid_checksum(self) -> None:
        from admilab.public_codes import PublicCodeError, decode_public_code
        from admilab.public_codes.codec import _checksum

        cases = [
            ("XM-V01.01-A*", "university_unknown"),
            ("UX-V01.01-A*", "exam_unknown"),
            ("UM-V01.01-Z*", "course_unknown"),
            ("UM-V01.01-GR02.99", "topic_unknown"),
        ]
        for body, expected_code in cases:
            with self.subTest(body=body):
                code = f"AD2-{body}-{_checksum(body)}"

                with self.assertRaises(PublicCodeError) as raised:
                    decode_public_code(
                        code,
                        taxonomy_path=UNI_TAXONOMY_PATH,
                        profiles_path=EXAM_PROFILES_PATH,
                    )

                self.assertEqual(expected_code, raised.exception.code)

    def test_malformed_code_fails_with_public_error(self) -> None:
        from admilab.public_codes import PublicCodeError, decode_public_code

        with self.assertRaises(PublicCodeError) as raised:
            decode_public_code("AD-NOT-ENOUGH-PARTS")

        self.assertEqual("code_malformed", raised.exception.code)

    def test_unsupported_version_is_rejected(self) -> None:
        from admilab.public_codes import PublicCodeError, encode_public_selection

        selection = _selection(version="v2")

        with self.assertRaises(PublicCodeError) as raised:
            encode_public_selection(selection)

        self.assertEqual("version_unsupported", raised.exception.code)

    def test_forbidden_exact_question_fields_are_rejected(self) -> None:
        from admilab.public_codes import PublicCodeError, encode_public_selection

        for field in ["bank_question_id", "question_ids", "selected_questions"]:
            with self.subTest(field=field):
                selection = _selection()
                selection["course_selections"][0][field] = ["q001"]

                with self.assertRaises(PublicCodeError) as raised:
                    encode_public_selection(selection)

                self.assertEqual("forbidden_field", raised.exception.code)

    def test_user_credit_and_permission_fields_are_rejected(self) -> None:
        from admilab.public_codes import PublicCodeError, encode_public_selection

        for field in ["user_id", "credits", "used", "permission"]:
            with self.subTest(field=field):
                selection = _selection()
                selection[field] = "not-academic"

                with self.assertRaises(PublicCodeError) as raised:
                    encode_public_selection(selection)

                self.assertEqual("forbidden_field", raised.exception.code)

    def test_equivalent_selection_has_stable_code(self) -> None:
        from admilab.public_codes import decode_public_code, encode_public_selection

        left = _selection()
        right = _selection()
        right["course_selections"] = list(reversed(right["course_selections"]))
        right["course_selections"][0]["topics"] = [
            "identidades_trigonometricas",
            "circunferencia_trigonometrica",
            "identidades_trigonometricas",
        ]

        self.assertEqual(encode_public_selection(left), encode_public_selection(right))
        self.assertEqual(
            decode_public_code(encode_public_selection(left)),
            decode_public_code(encode_public_selection(right)),
        )

    def test_lowercase_code_can_be_decoded(self) -> None:
        from admilab.public_codes import decode_public_code, encode_public_selection

        code = encode_public_selection(_selection())

        self.assertEqual(decode_public_code(code), decode_public_code(code.lower()))


def _selection(**overrides: object) -> dict[str, object]:
    selection: dict[str, object] = {
        "version": "v1",
        "university": "uni",
        "exam_type": "matematica",
        "taxonomy_version": 1,
        "profiles_version": 1,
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
    selection.update(overrides)
    return selection
