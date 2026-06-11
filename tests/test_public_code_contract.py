from __future__ import annotations

import re
import unittest


class PublicCodeContractTests(unittest.TestCase):
    def test_contract_defines_version_prefix_and_checksum(self) -> None:
        from admilab.public_codes import public_code_contract

        contract = public_code_contract()

        self.assertEqual("v1", contract["version"])
        self.assertEqual("v2", contract["default_version"])
        self.assertEqual("AD", contract["prefix"])
        self.assertEqual("AD2", contract["compact_prefix"])
        self.assertEqual("-", contract["separator"])
        self.assertEqual(4, contract["checksum_length"])
        self.assertEqual(["v1", "v2"], contract["supported_versions"])

    def test_contract_uses_readable_public_alphabet(self) -> None:
        from admilab.public_codes import CODE_ALPHABET

        self.assertRegex(CODE_ALPHABET, r"^[A-Z2-9]+$")
        self.assertEqual(len(set(CODE_ALPHABET)), len(CODE_ALPHABET))
        self.assertEqual(32, len(CODE_ALPHABET))
        for confusing in ["0", "1", "I", "L"]:
            self.assertNotIn(confusing, CODE_ALPHABET)

    def test_contract_supports_required_selection_modes(self) -> None:
        from admilab.public_codes import SUPPORTED_SELECTION_MODES

        self.assertEqual(
            {"all_topics", "topic_range", "explicit_topics"},
            set(SUPPORTED_SELECTION_MODES),
        )

    def test_contract_payload_is_academic_only(self) -> None:
        from admilab.public_codes import (
            ACADEMIC_CODE_FORBIDDEN_FIELDS,
            PUBLIC_CODE_PAYLOAD_FIELDS,
        )

        self.assertEqual(
            {
                "version",
                "university",
                "exam_type",
                "taxonomy_version",
                "profiles_version",
                "course_selections",
            },
            set(PUBLIC_CODE_PAYLOAD_FIELDS),
        )
        for forbidden in [
            "user_id",
            "provider_user_id",
            "credits",
            "balance",
            "used",
            "is_used",
            "permission",
            "generation_id",
            "bank_question_id",
            "bank_question_ids",
            "question_ids",
            "selected_questions",
        ]:
            self.assertIn(forbidden, ACADEMIC_CODE_FORBIDDEN_FIELDS)
            self.assertNotIn(forbidden, PUBLIC_CODE_PAYLOAD_FIELDS)

    def test_contract_visible_code_shape(self) -> None:
        from admilab.public_codes import CODE_ALPHABET

        allowed = re.escape(CODE_ALPHABET)
        pattern = re.compile(rf"^AD-[{allowed}]+-[{allowed}]{{4}}$")
        compact_pattern = re.compile(
            rf"^AD2-[A-Z0-9.*-]+-[{allowed}]{{4}}$"
        )

        self.assertRegex("AD-ABCDEFG2-HJKM", pattern)
        self.assertRegex("AD2-UM-V01.01-A*-GR02.03-TE04.07-HJKM", compact_pattern)
