from __future__ import annotations

import re
import unicodedata
import unittest

from admilab.telegram_bot.models import (
    CreditSummary,
    DownloadedPdf,
    GenerationResult,
    PendingGeneration,
    PreviewCourseSelection,
    PreviewSummary,
)


VALID_AD2_CODE = "AD2-UM-V01.01-A*-GR02.03-TE04.07-HJKM"


class TelegramBotPublicMessagesTests(unittest.TestCase):
    def test_start_explains_custom_pdf_simulacros(self) -> None:
        from admilab.telegram_bot.messages import start_message

        message = start_message()
        normalized = _normalize(message)

        self.assertIn("simulacro", normalized)
        self.assertIn("pdf", normalized)
        self.assertIn("personaliz", normalized)
        self.assertIn("tema", normalized)
        _assert_not_quiz_online(self, message)
        _assert_supportive_for_applicant(self, message)

    def test_start_asks_user_to_paste_ad2_code(self) -> None:
        from admilab.telegram_bot.messages import start_message

        message = start_message()
        normalized = _normalize(message)

        self.assertIn("ad2", normalized)
        self.assertIn("/generate", message)
        self.assertRegex(normalized, r"\b(envia|usa|manda|comparte)\b")
        self.assertIn("no es cupon", normalized)

    def test_help_lists_supported_commands(self) -> None:
        from admilab.telegram_bot.messages import help_message

        message = help_message()

        for command in ["/start", "/help", "/generate", "/credits", "/cancel"]:
            self.assertIn(command, message)
        _assert_not_quiz_online(self, message)

    def test_plain_text_guidance_says_bot_only_answers_commands(self) -> None:
        from admilab.telegram_bot.messages import commands_only_message

        message = commands_only_message()
        normalized = _normalize(message)

        self.assertIn("comandos", normalized)
        self.assertIn("/generate", message)
        self.assertIn("/help", message)

    def test_messages_clarify_ad2_code_is_not_coupon(self) -> None:
        from admilab.telegram_bot.messages import (
            invalid_code_message,
            preview_summary_message,
            start_message,
        )

        messages = [
            start_message(),
            invalid_code_message(),
            preview_summary_message(_preview_summary()),
        ]

        self.assertTrue(
            any("no es cupon" in _normalize(message) for message in messages),
            messages,
        )
        for message in messages:
            _assert_no_payment_or_coupon_promise(self, message)

    def test_messages_clarify_generation_uses_credits(self) -> None:
        from admilab.telegram_bot.messages import (
            confirmation_message,
            credits_message,
        )

        messages = [
            credits_message(_credit_summary(balance=3)),
            confirmation_message(_pending_generation(balance=3)),
        ]

        for message in messages:
            normalized = _normalize(message)
            self.assertIn("credito", normalized)
            self.assertRegex(normalized, r"\b(usa|consume|descuenta|cuesta)\b")

    def test_messages_do_not_repeat_credit_cost_in_every_response(self) -> None:
        from admilab.telegram_bot.messages import (
            api_error_message,
            confirmation_message,
            credits_message,
            delivery_success_message,
            help_message,
            invalid_code_message,
            preview_summary_message,
            start_message,
        )

        messages = [
            start_message(),
            help_message(),
            invalid_code_message(),
            preview_summary_message(_preview_summary()),
            credits_message(_credit_summary(balance=3)),
            confirmation_message(_pending_generation(balance=3)),
            delivery_success_message(_generation_result()),
            api_error_message("timeout while calling internal service"),
        ]

        cost_mentions = [
            message for message in messages if _mentions_credit_cost(message)
        ]

        self.assertLessEqual(len(cost_mentions), 2, cost_mentions)
        self.assertFalse(_mentions_credit_cost(start_message()))
        self.assertFalse(_mentions_credit_cost(help_message()))
        self.assertFalse(_mentions_credit_cost(delivery_success_message(_generation_result())))

    def test_messages_do_not_promise_real_payments_topups_or_unlimited_free_use(
        self,
    ) -> None:
        from admilab.telegram_bot.messages import (
            confirmation_message,
            credits_message,
            help_message,
            start_message,
        )

        for message in [
            start_message(),
            help_message(),
            credits_message(_credit_summary(balance=0)),
            confirmation_message(_pending_generation(balance=1)),
        ]:
            _assert_no_payment_or_coupon_promise(self, message)
            _assert_no_unlimited_free_use(self, message)

    def test_messages_sound_supportive_for_applicant(self) -> None:
        from admilab.telegram_bot.messages import (
            confirmation_message,
            help_message,
            start_message,
        )

        for message in [
            start_message(),
            help_message(),
            confirmation_message(_pending_generation(balance=2)),
        ]:
            _assert_supportive_for_applicant(self, message)

    def test_messages_do_not_present_telegram_as_online_quiz(self) -> None:
        from admilab.telegram_bot.messages import (
            confirmation_message,
            credits_message,
            help_message,
            preview_summary_message,
            start_message,
        )

        for message in [
            start_message(),
            help_message(),
            preview_summary_message(_preview_summary()),
            credits_message(_credit_summary(balance=3)),
            confirmation_message(_pending_generation(balance=3)),
        ]:
            _assert_not_quiz_online(self, message)

    def test_api_errors_do_not_contain_stack_traces_tokens_or_internal_paths(
        self,
    ) -> None:
        from admilab.telegram_bot.messages import api_error_message

        unsafe_error = (
            "Traceback (most recent call last):\n"
            '  File "/home/dnl/Projects/AdmiLab/src/admilab/api/app.py", line 42\n'
            "RuntimeError: service-token=secret-token data/generated/exam.pdf"
        )

        message = api_error_message(unsafe_error)

        _assert_no_private_leaks(self, message)
        self.assertIn("AdmiLab", message)
        self.assertRegex(_normalize(message), r"\b(intenta|prueba|vuelve)\b")


def _preview_summary() -> PreviewSummary:
    return PreviewSummary(
        code=VALID_AD2_CODE,
        university="UNI",
        exam_type="admision",
        profile_name="Matematica",
        question_count=20,
        course_selections=[
            PreviewCourseSelection(
                course="algebra",
                topics=["Ecuaciones", "Factorizacion"],
                question_count=10,
            ),
            PreviewCourseSelection(
                course="geometria",
                topics=["Triangulos"],
                question_count=10,
            ),
        ],
    )


def _credit_summary(balance: int) -> CreditSummary:
    return CreditSummary(
        api_user_id="user_telegram_123",
        balance=balance,
        generation_cost=1,
        currency_label="AdmiCredito",
    )


def _pending_generation(balance: int) -> PendingGeneration:
    return PendingGeneration(
        chat_id=987654321,
        telegram_user_id=123456789,
        api_user_id="user_telegram_123",
        normalized_code=VALID_AD2_CODE,
        preview=_preview_summary(),
        credits=_credit_summary(balance),
    )


def _generation_result() -> GenerationResult:
    return GenerationResult(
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
        credits_spent=1,
        remaining_credits=2,
    )


def _normalize(message: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", message)
    ascii_text = "".join(char for char in ascii_text if not unicodedata.combining(char))
    return ascii_text.lower()


def _mentions_credit_cost(message: str) -> bool:
    normalized = _normalize(message)
    return bool(
        re.search(r"\b1\s+admicredito\b", normalized)
        or re.search(r"\b1\s+credito\b", normalized)
        or re.search(r"\bcosto\s*:\s*1\b", normalized)
        or re.search(r"\bcuesta\s+1\b", normalized)
    )


def _assert_supportive_for_applicant(
    testcase: unittest.TestCase,
    message: str,
) -> None:
    normalized = _normalize(message)
    testcase.assertTrue(
        any(
            snippet in normalized
            for snippet in [
                "postulante",
                "preparacion",
                "practica",
                "estudio",
                "admision",
            ]
        ),
        message,
    )


def _assert_not_quiz_online(testcase: unittest.TestCase, message: str) -> None:
    normalized = _normalize(message)
    for forbidden in [
        "quiz online",
        "cuestionario en linea",
        "responde aqui",
        "resolver en telegram",
        "pregunta por pregunta",
        "te evaluo por chat",
    ]:
        testcase.assertNotIn(forbidden, normalized)


def _assert_no_payment_or_coupon_promise(
    testcase: unittest.TestCase,
    message: str,
) -> None:
    normalized = _normalize(message)
    for forbidden in [
        "paga aqui",
        "pagar aqui",
        "pago confirmado",
        "pago real",
        "recarga aqui",
        "recargar aqui",
        "compra creditos",
        "comprar creditos",
        "descuento",
        "codigo promocional",
        "cupon aplicado",
    ]:
        testcase.assertNotIn(forbidden, normalized)


def _assert_no_unlimited_free_use(testcase: unittest.TestCase, message: str) -> None:
    normalized = _normalize(message)
    for forbidden in [
        "gratis ilimitado",
        "ilimitado gratis",
        "simulacros ilimitados",
        "creditos ilimitados",
        "sin limite",
    ]:
        testcase.assertNotIn(forbidden, normalized)


def _assert_no_private_leaks(testcase: unittest.TestCase, message: str) -> None:
    for private_snippet in [
        "Traceback",
        "RuntimeError",
        "secret-token",
        "service-token",
        "/home/dnl/Projects/AdmiLab",
        "/src/admilab",
        "data/generated",
        ".py\", line",
    ]:
        testcase.assertNotIn(private_snippet, message)


if __name__ == "__main__":
    unittest.main()
