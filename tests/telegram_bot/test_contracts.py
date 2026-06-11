from __future__ import annotations

import dataclasses
import unittest
from typing import Any


class TelegramBotContractsTests(unittest.TestCase):
    def test_package_exports_internal_contracts(self) -> None:
        import admilab.telegram_bot as telegram_bot

        for name in [
            "ApiClientError",
            "BotDomainError",
            "CreditSummary",
            "DownloadedPdf",
            "GenerationResult",
            "InsufficientCreditsError",
            "InvalidUserInputError",
            "ParsedUserInput",
            "PendingGeneration",
            "PreviewCourseSelection",
            "PreviewSummary",
            "TelegramUserIdentity",
        ]:
            self.assertTrue(hasattr(telegram_bot, name), name)

    def test_telegram_user_identity_serializes_user_and_chat(self) -> None:
        from admilab.telegram_bot.models import TelegramUserIdentity

        identity = TelegramUserIdentity(
            chat_id=987654321,
            telegram_user_id=123456789,
            username="postulante_uni",
            first_name="Ana",
            last_name="Quispe",
            language_code="es",
        )

        data = _as_dict(identity)

        self.assertEqual(987654321, data["chat_id"])
        self.assertEqual(123456789, data["telegram_user_id"])
        self.assertEqual("postulante_uni", data["username"])
        self.assertEqual("Ana", data["first_name"])
        self.assertEqual("Quispe", data["last_name"])
        self.assertEqual("es", data["language_code"])
        _assert_no_private_leaks(self, repr(identity))

    def test_parsed_user_input_represents_commands_codes_and_unknown_text(self) -> None:
        from admilab.telegram_bot.models import ParsedUserInput

        command = ParsedUserInput(
            kind="known_command",
            raw_text="/credits",
            command="credits",
        )
        code = ParsedUserInput(
            kind="academic_code",
            raw_text="  ad2-uni-math  ",
            normalized_code="AD2-UNI-MATH",
        )
        unknown = ParsedUserInput(
            kind="unrecognized_text",
            raw_text="quiero preguntas de algebra",
        )

        self.assertEqual("known_command", command.kind)
        self.assertEqual("credits", command.command)
        self.assertIsNone(command.normalized_code)
        self.assertEqual("academic_code", code.kind)
        self.assertEqual("AD2-UNI-MATH", code.normalized_code)
        self.assertIsNone(code.command)
        self.assertEqual("unrecognized_text", unknown.kind)
        self.assertIsNone(unknown.command)
        self.assertIsNone(unknown.normalized_code)

    def test_preview_summary_carries_academic_selection_and_warnings(self) -> None:
        from admilab.telegram_bot.models import PreviewCourseSelection, PreviewSummary

        preview = PreviewSummary(
            code="AD2-UNI-MATH",
            university="UNI",
            exam_type="matematica",
            profile_name="Matematica",
            question_count=40,
            course_selections=[
                PreviewCourseSelection(
                    course="algebra",
                    selection_mode="all_topics",
                    question_count=10,
                    topics=["Ecuaciones", "Factorizacion"],
                ),
                PreviewCourseSelection(
                    course="geometria",
                    selection_mode="topic_range",
                    question_count=10,
                    topics=["Triangulos", "Poligonos"],
                ),
            ],
            warnings=[
                "La taxonomia cambio desde que se creo el codigo.",
            ],
        )

        data = _as_dict(preview)

        self.assertEqual("AD2-UNI-MATH", data["code"])
        self.assertEqual("UNI", data["university"])
        self.assertEqual("matematica", data["exam_type"])
        self.assertEqual("Matematica", data["profile_name"])
        self.assertEqual(40, data["question_count"])
        self.assertEqual(
            ["algebra", "geometria"],
            [c["course"] for c in data["course_selections"]],
        )
        self.assertEqual(
            ["all_topics", "topic_range"],
            [c["selection_mode"] for c in data["course_selections"]],
        )
        self.assertEqual(
            ["La taxonomia cambio desde que se creo el codigo."],
            data["warnings"],
        )

    def test_credit_summary_exposes_balance_and_generation_cost(self) -> None:
        from admilab.telegram_bot.models import CreditSummary

        enough = CreditSummary(api_user_id="42", balance=7, generation_cost=1)
        empty = CreditSummary(api_user_id="43", balance=0, generation_cost=1)

        enough_data = _as_dict(enough)
        empty_data = _as_dict(empty)

        self.assertEqual("42", enough_data["api_user_id"])
        self.assertEqual(7, enough_data["balance"])
        self.assertEqual(1, enough_data["generation_cost"])
        self.assertTrue(enough_data["can_generate"])
        self.assertFalse(empty_data["can_generate"])

    def test_pending_generation_keeps_confirmation_context_without_api_calls(self) -> None:
        from admilab.telegram_bot.models import (
            CreditSummary,
            PendingGeneration,
            PreviewCourseSelection,
            PreviewSummary,
            TelegramUserIdentity,
        )

        identity = TelegramUserIdentity(
            chat_id=987654321,
            telegram_user_id=123456789,
            username="postulante_uni",
            first_name="Ana",
        )
        preview = PreviewSummary(
            code="AD2-UNI-MATH",
            university="UNI",
            exam_type="matematica",
            profile_name="Matematica",
            question_count=40,
            course_selections=[
                PreviewCourseSelection(
                    course="algebra",
                    selection_mode="all_topics",
                    question_count=10,
                    topics=["Ecuaciones"],
                )
            ],
            warnings=[],
        )
        credits = CreditSummary(api_user_id="42", balance=7, generation_cost=1)

        pending = PendingGeneration(
            chat_id=identity.chat_id,
            telegram_user_id=identity.telegram_user_id,
            normalized_code="AD2-UNI-MATH",
            preview=preview,
            api_user_id="42",
            credits=credits,
            created_at="2026-06-10T15:30:00-05:00",
        )
        data = _as_dict(pending)

        self.assertEqual(987654321, data["chat_id"])
        self.assertEqual(123456789, data["telegram_user_id"])
        self.assertEqual("AD2-UNI-MATH", data["normalized_code"])
        self.assertEqual("42", data["api_user_id"])
        self.assertEqual(7, data["credits"]["balance"])
        self.assertEqual("UNI", data["preview"]["university"])
        _assert_no_private_leaks(self, repr(pending))

    def test_generation_result_uses_public_urls_and_public_filenames(self) -> None:
        from admilab.telegram_bot.models import DownloadedPdf, GenerationResult

        result = GenerationResult(
            generation_id="exam_20260610T153000Z_tg",
            main_pdf=DownloadedPdf(
                kind="main",
                filename="AdmiLab_UNI_Matematica.pdf",
                content=b"%PDF-1.7 main",
            ),
            answer_key_pdf=DownloadedPdf(
                kind="answer_key",
                filename="AdmiLab_UNI_Matematica_Clave.pdf",
                content=b"%PDF-1.7 key",
            ),
            remaining_credits=6,
        )

        data = _as_dict(result)

        self.assertEqual("exam_20260610T153000Z_tg", data["generation_id"])
        self.assertEqual(
            "/api/generations/exam_20260610T153000Z_tg/files/main",
            data["main_pdf_url"],
        )
        self.assertEqual(
            "/api/generations/exam_20260610T153000Z_tg/files/answer-key",
            data["answer_key_pdf_url"],
        )
        self.assertEqual("AdmiLab_UNI_Matematica.pdf", data["main_pdf"]["filename"])
        self.assertEqual(
            "AdmiLab_UNI_Matematica_Clave.pdf",
            data["answer_key_pdf"]["filename"],
        )
        self.assertEqual(6, data["remaining_credits"])
        self.assertNotIn("content", data["main_pdf"])
        self.assertEqual(13, data["main_pdf"]["content_size"])
        _assert_no_private_leaks(self, data)
        _assert_no_private_leaks(self, repr(result))

    def test_domain_errors_are_structured_and_safe_to_show(self) -> None:
        from admilab.telegram_bot.errors import (
            BotDomainError,
            InsufficientCreditsError,
            InvalidUserInputError,
        )

        error = BotDomainError(
            "service-token=secret-token at "
            "/home/dnl/Projects/AdmiLab/data/generated/result.pdf",
            code="api_timeout",
            public_message="No pude conectar con AdmiLab. Intentalo de nuevo.",
        )
        invalid = InvalidUserInputError(code="invalid_input")
        insufficient = InsufficientCreditsError(code="insufficient_credits")

        self.assertEqual("api_timeout", error.code)
        self.assertEqual(
            "No pude conectar con AdmiLab. Intentalo de nuevo.",
            str(error),
        )
        self.assertEqual("invalid_input", invalid.code)
        self.assertEqual("insufficient_credits", insufficient.code)
        _assert_no_private_leaks(self, _as_dict(error))
        _assert_no_private_leaks(self, repr(error))
        _assert_no_private_leaks(self, str(invalid))


def _as_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "to_dict"):
        data = value.to_dict()
        if not isinstance(data, dict):
            raise AssertionError(f"Expected to_dict() to return dict: {data!r}")
        return data
    if dataclasses.is_dataclass(value):
        return dataclasses.asdict(value)
    raise AssertionError("Expected a dict, dataclass, or object with to_dict().")


def _assert_no_private_leaks(testcase: unittest.TestCase, payload: Any) -> None:
    text = str(payload)
    for private_snippet in [
        "secret-token",
        "service-token",
        "/home/dnl/Projects/AdmiLab",
        "data/generated",
        "main_pdf_path",
        "answer_key_pdf_path",
        "manifest_path",
    ]:
        testcase.assertNotIn(private_snippet, text)


if __name__ == "__main__":
    unittest.main()
