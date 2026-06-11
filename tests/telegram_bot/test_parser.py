from __future__ import annotations

import unittest


VALID_AD2_CODE = "AD2-UM-V01.01-A*-GR02.03-TE04.07-HJKM"


class TelegramBotParserTests(unittest.TestCase):
    def test_parse_known_commands(self) -> None:
        from admilab.telegram_bot.parser import parse_user_input

        for command in ["start", "help", "credits", "cancel", "generate"]:
            with self.subTest(command=command):
                parsed = parse_user_input(f"/{command}")

                self.assertEqual("known_command", parsed.kind)
                self.assertEqual(command, parsed.command)
                self.assertIsNone(parsed.normalized_code)

    def test_parse_unknown_command(self) -> None:
        from admilab.telegram_bot.parser import parse_user_input

        parsed = parse_user_input("/saldo")

        self.assertEqual("unknown_command", parsed.kind)
        self.assertEqual("saldo", parsed.command)
        self.assertIsNone(parsed.normalized_code)

    def test_parse_empty_text(self) -> None:
        from admilab.telegram_bot.parser import parse_user_input

        for text in ["", "   \n  "]:
            with self.subTest(text=repr(text)):
                parsed = parse_user_input(text)

                self.assertEqual("unrecognized_text", parsed.kind)
                self.assertIsNone(parsed.command)
                self.assertIsNone(parsed.normalized_code)

    def test_parse_valid_ad2_code_pasted_as_text_is_unrecognized(self) -> None:
        from admilab.telegram_bot.parser import parse_user_input

        parsed = parse_user_input(VALID_AD2_CODE)

        self.assertEqual("unrecognized_text", parsed.kind)
        self.assertIsNone(parsed.command)
        self.assertIsNone(parsed.normalized_code)

    def test_parse_generate_command_with_valid_ad2_code(self) -> None:
        from admilab.telegram_bot.parser import parse_user_input

        parsed = parse_user_input(f"/generate {VALID_AD2_CODE.lower()}")

        self.assertEqual("academic_code", parsed.kind)
        self.assertEqual("generate", parsed.command)
        self.assertEqual(VALID_AD2_CODE, parsed.normalized_code)

    def test_parse_generate_command_with_missing_or_bad_code_never_calls_preview_intent(
        self,
    ) -> None:
        from admilab.telegram_bot.parser import parse_user_input

        for text in ["/generate", "/generate hola", "/generate AD2_MAL"]:
            with self.subTest(text=text):
                parsed = parse_user_input(text)

                self.assertEqual("known_command", parsed.kind)
                self.assertEqual("generate", parsed.command)
                self.assertIsNone(parsed.normalized_code)

    def test_normalize_ad2_code_uppercases_lowercase_text(self) -> None:
        from admilab.telegram_bot.parser import normalize_academic_code

        self.assertEqual(VALID_AD2_CODE, normalize_academic_code(VALID_AD2_CODE.lower()))

    def test_normalize_ad2_code_trims_external_spaces(self) -> None:
        from admilab.telegram_bot.parser import normalize_academic_code

        self.assertEqual(
            VALID_AD2_CODE,
            normalize_academic_code(f"  \n {VALID_AD2_CODE} \t "),
        )

    def test_misspelled_ad2_code_is_not_accepted(self) -> None:
        from admilab.telegram_bot.parser import normalize_academic_code, parse_user_input

        bad_code = "AD2_UM_V01.01_A*_GR02.03_TE04.07_HJKM"

        self.assertIsNone(normalize_academic_code(bad_code))
        parsed = parse_user_input(bad_code)
        self.assertEqual("unrecognized_text", parsed.kind)
        self.assertIsNone(parsed.normalized_code)

    def test_plain_text_that_does_not_look_like_code_is_unrecognized(self) -> None:
        from admilab.telegram_bot.parser import normalize_academic_code, parse_user_input

        text = "quiero preguntas de algebra"

        self.assertIsNone(normalize_academic_code(text))
        parsed = parse_user_input(text)
        self.assertEqual("unrecognized_text", parsed.kind)
        self.assertIsNone(parsed.command)
        self.assertIsNone(parsed.normalized_code)

    def test_paths_internal_urls_and_exact_question_ids_are_not_codes(self) -> None:
        from admilab.telegram_bot.parser import normalize_academic_code, parse_user_input

        unsafe_inputs = [
            "/home/dnl/Projects/AdmiLab/data/generated/result.pdf",
            "http://127.0.0.1:8016/api/codes/"
            f"{VALID_AD2_CODE}/preview",
            "/api/generations/exam_20260610T153000Z_tg/files/main",
            "bank_question_id=q001",
            "question_ids=q001,q002",
            "q001",
        ]

        for text in unsafe_inputs:
            with self.subTest(text=text):
                self.assertIsNone(normalize_academic_code(text))
                parsed = parse_user_input(text)
                self.assertNotEqual("academic_code", parsed.kind)
                self.assertIsNone(parsed.normalized_code)


if __name__ == "__main__":
    unittest.main()
