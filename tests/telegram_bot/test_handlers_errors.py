from __future__ import annotations

import unittest
from typing import Any

from admilab.telegram_bot.api_client import ApiGenerationResult
from admilab.telegram_bot.errors import (
    ApiClientError,
    CodePreviewUnavailableError,
    GenerationFailedError,
    InsufficientCreditsError,
    PdfDownloadFailedError,
)
from admilab.telegram_bot.models import (
    CreditSummary,
    DownloadedPdf,
    PendingGeneration,
    PreviewCourseSelection,
    PreviewSummary,
    TelegramUserIdentity,
)


NORMALIZED_AD2_CODE = "AD2-UM-V01.01-A*-GR02.03-TE04.07-HJKM"
UNSUPPORTED_VERSION_CODE = "AD2-UM-V99.01-A*-GR02.03-TE04.07-HJKM"
BAD_CHECKSUM_CODE = "AD2-UM-V01.01-A*-GR02.03-TE04.07-XXXX"


class TelegramBotErrorHandlersTests(unittest.TestCase):
    def test_preview_with_invalid_checksum_returns_safe_error_without_pending(self) -> None:
        error = CodePreviewUnavailableError(
            "checksum failed for AD2 code",
            code="invalid_public_code_checksum",
        )

        message, api_client, pending_store = _handle_code_with_error(
            BAD_CHECKSUM_CODE,
            preview_error=error,
        )

        self.assertIn("codigo ad2", _normalized(message))
        self.assertEqual(["preview_code"], _call_names(api_client))
        self.assertEqual({}, pending_store)
        _assert_public_error(self, message)

    def test_preview_with_unsupported_version_returns_safe_error_without_pending(self) -> None:
        error = CodePreviewUnavailableError(
            "unsupported AD2 version v99",
            code="unsupported_public_code_version",
        )

        message, api_client, pending_store = _handle_code_with_error(
            UNSUPPORTED_VERSION_CODE,
            preview_error=error,
        )

        self.assertIn("codigo ad2", _normalized(message))
        self.assertEqual(["preview_code"], _call_names(api_client))
        self.assertEqual({}, pending_store)
        _assert_public_error(self, message)

    def test_preview_api_down_returns_safe_error_without_pending(self) -> None:
        error = ApiClientError("connection refused at http://127.0.0.1:8016")

        message, api_client, pending_store = _handle_code_with_error(
            NORMALIZED_AD2_CODE,
            preview_error=error,
        )

        self.assertIn("no pude comunicarme", _normalized(message))
        self.assertEqual(["preview_code"], _call_names(api_client))
        self.assertEqual({}, pending_store)
        _assert_public_error(self, message)

    def test_user_creation_failure_returns_safe_error_without_pending(self) -> None:
        error = ApiClientError("POST /api/users failed with token service-secret")

        message, api_client, pending_store = _handle_code_with_error(
            NORMALIZED_AD2_CODE,
            user_error=error,
        )

        self.assertIn("no pude comunicarme", _normalized(message))
        self.assertEqual(["preview_code", "create_or_get_telegram_user"], _call_names(api_client))
        self.assertEqual({}, pending_store)
        _assert_public_error(self, message)

    def test_credit_lookup_failure_returns_safe_error_without_pending(self) -> None:
        error = ApiClientError("GET /api/users/42/credits failed from /tmp/debug.log")

        message, api_client, pending_store = _handle_code_with_error(
            NORMALIZED_AD2_CODE,
            credits_error=error,
        )

        self.assertIn("no pude comunicarme", _normalized(message))
        self.assertEqual(
            ["preview_code", "create_or_get_telegram_user", "get_credits"],
            _call_names(api_client),
        )
        self.assertEqual({}, pending_store)
        _assert_public_error(self, message)

    def test_insufficient_credits_from_api_clears_pending_and_does_not_download(self) -> None:
        error = InsufficientCreditsError(
            "user 42 has 0 credits in /home/dnl/Projects/AdmiLab/data/public.db",
            code="insufficient_credits",
        )

        message, api_client, pending_store = _confirm_with_error(generate_error=error)

        normalized = _normalized(message)
        self.assertIn("creditos suficientes", normalized)
        self.assertIn("no se genero", normalized)
        self.assertEqual(["generate_from_code"], _call_names(api_client))
        self.assertEqual({}, pending_store)
        _assert_public_error(self, message)

    def test_generation_failure_clears_pending_and_does_not_download(self) -> None:
        error = GenerationFailedError(
            "generation failed at /tmp/admilab/generated/raw-output",
            code="generation_failed",
        )

        message, api_client, pending_store = _confirm_with_error(generate_error=error)

        self.assertIn("no se pudo generar", _normalized(message))
        self.assertEqual(["generate_from_code"], _call_names(api_client))
        self.assertEqual({}, pending_store)
        _assert_public_error(self, message)

    def test_main_pdf_unavailable_clears_pending_and_skips_answer_key_download(self) -> None:
        error = PdfDownloadFailedError(
            "main PDF missing at /home/dnl/Projects/AdmiLab/data/generated/main.pdf",
            code="pdf_download_failed",
        )

        message, api_client, pending_store = _confirm_with_error(main_pdf_error=error)

        self.assertIn("problema al preparar los pdfs", _normalized(message))
        self.assertEqual(["generate_from_code", "download_main_pdf"], _call_names(api_client))
        self.assertEqual({}, pending_store)
        _assert_public_error(self, message)

    def test_answer_key_pdf_unavailable_clears_pending_after_main_download(self) -> None:
        error = PdfDownloadFailedError(
            "answer key PDF missing at http://localhost:8016/internal/key.pdf",
            code="pdf_download_failed",
        )

        message, api_client, pending_store = _confirm_with_error(answer_key_error=error)

        self.assertIn("problema al preparar los pdfs", _normalized(message))
        self.assertEqual(
            ["generate_from_code", "download_main_pdf", "download_answer_key_pdf"],
            _call_names(api_client),
        )
        self.assertEqual({}, pending_store)
        _assert_public_error(self, message)

    def test_timeout_during_generation_clears_pending_without_delivery(self) -> None:
        error = ApiClientError("request timed out after 12.5s", code="api_timeout")

        message, api_client, pending_store = _confirm_with_error(generate_error=error)

        self.assertRegex(_normalized(message), r"\b(demorando|tiempo|intentalo)\b")
        self.assertEqual(["generate_from_code"], _call_names(api_client))
        self.assertEqual({}, pending_store)
        _assert_public_error(self, message)


class FakeApiClient:
    def __init__(
        self,
        *,
        preview_error: Exception | None = None,
        user_error: Exception | None = None,
        credits_error: Exception | None = None,
        generate_error: Exception | None = None,
        main_pdf_error: Exception | None = None,
        answer_key_error: Exception | None = None,
        credits: CreditSummary | None = None,
    ) -> None:
        self.preview_error = preview_error
        self.user_error = user_error
        self.credits_error = credits_error
        self.generate_error = generate_error
        self.main_pdf_error = main_pdf_error
        self.answer_key_error = answer_key_error
        self.credits = credits or CreditSummary(api_user_id="api-user-42", balance=3)
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def preview_code(self, code: str) -> PreviewSummary:
        self.calls.append(("preview_code", {"code": code}))
        if self.preview_error is not None:
            raise self.preview_error
        return _preview(code=code)

    def create_or_get_telegram_user(self, identity: TelegramUserIdentity) -> dict[str, Any]:
        self.calls.append(("create_or_get_telegram_user", {"identity": identity}))
        if self.user_error is not None:
            raise self.user_error
        return {"id": "api-user-42", "provider": "telegram"}

    def get_credits(self, user_id: int | str) -> CreditSummary:
        self.calls.append(("get_credits", {"user_id": user_id}))
        if self.credits_error is not None:
            raise self.credits_error
        return self.credits

    def generate_from_code(
        self,
        user_id: int | str | None = None,
        code: str | None = None,
        *,
        api_user_id: int | str | None = None,
        alias: str | None = None,
    ) -> ApiGenerationResult:
        self.calls.append(
            (
                "generate_from_code",
                {
                    "user_id": user_id,
                    "api_user_id": api_user_id,
                    "code": code,
                    "alias": alias,
                },
            )
        )
        if self.generate_error is not None:
            raise self.generate_error
        return ApiGenerationResult(
            status="success",
            generation_id="gen_error_path",
            main_pdf_url="/api/generations/gen_error_path/files/main",
            answer_key_pdf_url="/api/generations/gen_error_path/files/answer-key",
            credits_spent=1,
            remaining_credits=2,
        )

    def download_main_pdf(self, generation_id: str) -> DownloadedPdf:
        self.calls.append(("download_main_pdf", {"generation_id": generation_id}))
        if self.main_pdf_error is not None:
            raise self.main_pdf_error
        return DownloadedPdf(
            kind="main",
            filename="internal-main.pdf",
            content=b"%PDF-main",
        )

    def download_answer_key_pdf(self, generation_id: str) -> DownloadedPdf:
        self.calls.append(("download_answer_key_pdf", {"generation_id": generation_id}))
        if self.answer_key_error is not None:
            raise self.answer_key_error
        return DownloadedPdf(
            kind="answer_key",
            filename="internal-answer-key.pdf",
            content=b"%PDF-answer-key",
        )


def _handle_code_with_error(
    code: str,
    **api_errors: Exception | None,
) -> tuple[str, FakeApiClient, dict[int, Any]]:
    from admilab.telegram_bot.handlers import TelegramBotHandlers

    api_client = FakeApiClient(**api_errors)
    pending_store: dict[int, Any] = {}
    handlers = TelegramBotHandlers(api_client, pending_store=pending_store)

    message = handlers.handle_text(_identity(), f"/generate {code}")

    if not isinstance(message, str):
        raise AssertionError("Error preview flow must return a public text message.")
    return message, api_client, pending_store


def _confirm_with_error(
    **api_errors: Exception | None,
) -> tuple[str, FakeApiClient, dict[int, Any]]:
    from admilab.telegram_bot.handlers import TelegramBotHandlers

    identity = _identity()
    pending_store: dict[int, Any] = {identity.chat_id: _pending(identity)}
    api_client = FakeApiClient(**api_errors)
    handlers = TelegramBotHandlers(api_client, pending_store=pending_store)

    message = handlers.handle_confirm(identity.chat_id)

    if not isinstance(message, str):
        raise AssertionError("Error generation flow must return a public text message.")
    return message, api_client, pending_store


def _pending(identity: TelegramUserIdentity) -> PendingGeneration:
    return PendingGeneration(
        chat_id=identity.chat_id,
        telegram_user_id=identity.telegram_user_id,
        api_user_id="api-user-42",
        normalized_code=NORMALIZED_AD2_CODE,
        preview=_preview(),
        credits=CreditSummary(api_user_id="api-user-42", balance=3),
        created_at="2026-06-10T07:30:00-05:00",
    )


def _preview(code: str = NORMALIZED_AD2_CODE) -> PreviewSummary:
    return PreviewSummary(
        code=code,
        university="UNI",
        exam_type="admision",
        profile_name="Matematica",
        question_count=40,
        course_selections=[
            PreviewCourseSelection(
                course="algebra",
                selection_mode="topic_range",
                question_count=10,
                topics=["Ecuaciones"],
            )
        ],
        warnings=[],
    )


def _identity(
    *,
    telegram_user_id: int = 123456789,
    chat_id: int = 987654321,
) -> TelegramUserIdentity:
    return TelegramUserIdentity(
        telegram_user_id=telegram_user_id,
        chat_id=chat_id,
        username="postulante_uni",
        first_name="Ana",
        last_name="Quispe",
        language_code="es",
    )


def _call_names(api_client: FakeApiClient) -> list[str]:
    return [name for name, _payload in api_client.calls]


def _normalized(message: str) -> str:
    replacements = str.maketrans({"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u"})
    return message.lower().translate(replacements)


def _assert_public_error(test_case: unittest.TestCase, message: str) -> None:
    test_case.assertNotRegex(
        message,
        r"(?i)(traceback|exception|stack trace|token|secret|bearer|/home/|/tmp/|"
        r"127\.0\.0\.1|localhost|https?://|\.py\b|\.db\b|\.sqlite\b)",
    )


if __name__ == "__main__":
    unittest.main()
