from __future__ import annotations

import dataclasses
import unittest
from typing import Any

from admilab.telegram_bot.api_client import ApiGenerationResult
from admilab.telegram_bot.errors import ApiClientError, GenerationFailedError
from admilab.telegram_bot.models import (
    CreditSummary,
    DownloadedPdf,
    PendingGeneration,
    PreviewCourseSelection,
    PreviewSummary,
    TelegramUserIdentity,
)


TELEGRAM_TOKEN = "123456789:telegram-super-secret-token"
SERVICE_TOKEN = "api-service-super-secret-token"
NORMALIZED_AD2_CODE = "AD2-UM-V01.01-A*-GR02.03-TE04.07-HJKM"
INTERNAL_MAIN_PATH = "/home/dnl/Projects/AdmiLab/data/generated/gen_security/main.pdf"
INTERNAL_KEY_PATH = "/tmp/admilab/generated/gen_security/answer_key.pdf"


class TelegramBotSecurityTests(unittest.TestCase):
    def test_public_messages_do_not_contain_telegram_bot_token(self) -> None:
        result = _confirm_success()
        messages = _all_public_messages(result)

        for message in messages:
            self.assertNotIn(TELEGRAM_TOKEN, message)
            self.assertNotIn("ADMILAB_TELEGRAM_BOT_TOKEN", message)

    def test_public_messages_do_not_contain_api_service_token(self) -> None:
        result = _confirm_success()
        messages = _all_public_messages(result)

        for message in messages:
            self.assertNotIn(SERVICE_TOKEN, message)
            self.assertNotIn("ADMILAB_API_SERVICE_TOKEN", message)

    def test_sanitized_errors_do_not_contain_tokens(self) -> None:
        error = GenerationFailedError(
            f"POST failed with {TELEGRAM_TOKEN} and bearer {SERVICE_TOKEN}",
            code="generation_failed",
        )

        message = _confirm_error(generate_error=error)

        _assert_no_private_leaks(self, message)
        self.assertIn("no se pudo generar", _normalized(message))

    def test_api_client_errors_do_not_expose_tokens_in_visible_error_text(self) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient, ApiResponse
        from admilab.telegram_bot.settings import TelegramBotSettings

        class ExplodingTransport:
            def request(self, *_args: Any, **_kwargs: Any) -> ApiResponse:
                raise RuntimeError(
                    f"raw traceback Authorization Bearer {SERVICE_TOKEN} {TELEGRAM_TOKEN}"
                )

        client = AdmiLabApiClient(
            TelegramBotSettings(
                telegram_bot_token=TELEGRAM_TOKEN,
                api_base_url="https://api.admilab.test",
                api_service_token=SERVICE_TOKEN,
            ),
            transport=ExplodingTransport(),
        )

        with self.assertRaises(ApiClientError) as raised:
            client.get_credits("api-user-42")

        visible_error = f"{raised.exception!r}\n{raised.exception}\n{raised.exception.to_dict()}"
        _assert_no_private_leaks(self, visible_error)

    def test_errors_do_not_contain_internal_pdf_paths(self) -> None:
        error = GenerationFailedError(
            f"could not write {INTERNAL_MAIN_PATH} or {INTERNAL_KEY_PATH}",
            code="generation_failed",
        )

        message = _confirm_error(generate_error=error)

        _assert_no_private_leaks(self, message)
        self.assertNotRegex(message, r"(?i)(main\.pdf|answer_key\.pdf)")

    def test_sent_filenames_do_not_use_internal_paths(self) -> None:
        result = _confirm_success()

        for document in _documents(result):
            filename = _document_filename(document)
            self.assertTrue(filename.startswith("AdmiLab_"), filename)
            self.assertTrue(filename.endswith(".pdf"), filename)
            _assert_no_private_leaks(self, filename)
            self.assertNotRegex(filename, r"[/\\]")

    def test_bot_does_not_accept_exact_question_ids(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store={})

        for unsafe_input in ["12345", "q-12345", "question:12345", "pregunta 12345"]:
            message = handlers.handle_text(_identity(), unsafe_input)

            self.assertIsInstance(message, str)
            self.assertIn("codigo ad2", _normalized(message))
            self.assertEqual([], api_client.calls)
            _assert_no_private_leaks(self, message)

    def test_bot_does_not_expose_individual_questions(self) -> None:
        from admilab.telegram_bot.messages import build_preview_summary_message

        preview = PreviewSummary(
            code=NORMALIZED_AD2_CODE,
            university="UNI",
            exam_type="Admision",
            question_count=2,
            course_selections=[
                PreviewCourseSelection(
                    course="Algebra",
                    topics=[
                        "Pregunta 18432: resolver x^2 + 1 = 0",
                        "question_id=UNI-2024-I-17",
                    ],
                    question_count=2,
                )
            ],
            warnings=["individual question id 18432 should stay internal"],
        )

        message = build_preview_summary_message(
            preview,
            CreditSummary(api_user_id="api-user-42", balance=7),
        )

        self.assertIn("resumen del simulacro", _normalized(message))
        self.assertNotRegex(
            _normalized(message),
            r"(pregunta\s+\d+|question[_ -]?id|uni-2024-i-17|resolver x\^2)",
        )

    def test_bot_does_not_show_complete_raw_api_responses(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient(
            preview=_preview(
                warnings=[
                    (
                        "raw response: "
                        "{'questions': [{'id': 123, 'answer': 'A'}], "
                        f"'token': '{SERVICE_TOKEN}', 'path': '{INTERNAL_MAIN_PATH}'}}"
                    )
                ],
            )
        )
        handlers = TelegramBotHandlers(api_client, pending_store={})

        message = handlers.handle_text(_identity(), NORMALIZED_AD2_CODE)

        self.assertIsInstance(message, str)
        _assert_no_private_leaks(self, message)
        self.assertNotRegex(_normalized(message), r"(raw response|questions|answer|token|path)")

    def test_bot_does_not_allow_bulk_download_requests(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store={})

        for unsafe_input in [
            "/download_all",
            "/export_bank",
            "/bulk_download 1000",
            "descargar todo el banco",
        ]:
            message = handlers.handle_text(_identity(), unsafe_input)

            self.assertIsInstance(message, str)
            self.assertEqual([], api_client.calls)
            _assert_no_private_leaks(self, message)
            self.assertNotRegex(_normalized(message), r"(descargando|exportando|banco completo)")


class FakeApiClient:
    def __init__(
        self,
        *,
        preview: PreviewSummary | None = None,
        generate_error: Exception | None = None,
    ) -> None:
        self.preview = preview or _preview()
        self.generate_error = generate_error
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def preview_code(self, code: str) -> PreviewSummary:
        self.calls.append(("preview_code", {"code": code}))
        return dataclasses.replace(self.preview, code=code)

    def create_or_get_telegram_user(self, identity: TelegramUserIdentity) -> dict[str, Any]:
        self.calls.append(("create_or_get_telegram_user", {"identity": identity}))
        return {"id": "api-user-42", "provider": "telegram"}

    def get_credits(self, user_id: int | str) -> CreditSummary:
        self.calls.append(("get_credits", {"user_id": user_id}))
        return CreditSummary(api_user_id=str(user_id), balance=7)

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
            generation_id="gen_security",
            main_pdf_url=INTERNAL_MAIN_PATH,
            answer_key_pdf_url=INTERNAL_KEY_PATH,
            credits_spent=1,
            remaining_credits=6,
        )

    def download_main_pdf(self, generation_id: str) -> DownloadedPdf:
        self.calls.append(("download_main_pdf", {"generation_id": generation_id}))
        return DownloadedPdf(
            kind="main",
            filename=INTERNAL_MAIN_PATH,
            content=b"%PDF-main",
        )

    def download_answer_key_pdf(self, generation_id: str) -> DownloadedPdf:
        self.calls.append(("download_answer_key_pdf", {"generation_id": generation_id}))
        return DownloadedPdf(
            kind="answer_key",
            filename=INTERNAL_KEY_PATH,
            content=b"%PDF-answer-key",
        )


def _confirm_success() -> Any:
    from admilab.telegram_bot.handlers import TelegramBotHandlers

    identity = _identity()
    handlers = TelegramBotHandlers(
        FakeApiClient(),
        pending_store={identity.chat_id: _pending(identity)},
    )
    return handlers.handle_confirm(identity.chat_id)


def _confirm_error(*, generate_error: Exception) -> str:
    from admilab.telegram_bot.handlers import TelegramBotHandlers

    identity = _identity()
    handlers = TelegramBotHandlers(
        FakeApiClient(generate_error=generate_error),
        pending_store={identity.chat_id: _pending(identity)},
    )
    message = handlers.handle_confirm(identity.chat_id)
    if not isinstance(message, str):
        raise AssertionError("Expected generation error to return public text.")
    return message


def _all_public_messages(result: Any) -> list[str]:
    from admilab.telegram_bot.messages import (
        build_api_error_message,
        build_credits_message,
        build_help_message,
        build_invalid_code_message,
        build_preview_summary_message,
        build_start_message,
    )

    preview = _preview(
        warnings=[
            f"internal token {SERVICE_TOKEN}",
            f"telegram token {TELEGRAM_TOKEN}",
            f"generated at {INTERNAL_MAIN_PATH}",
        ]
    )
    credits = CreditSummary(api_user_id="api-user-42", balance=7)
    messages = [
        build_start_message(),
        build_help_message(),
        build_credits_message(credits),
        build_invalid_code_message(),
        build_preview_summary_message(preview, credits),
        build_api_error_message(
            ApiClientError(
                f"traceback token={SERVICE_TOKEN} telegram={TELEGRAM_TOKEN}",
                code="api_unavailable",
            )
        ),
    ]
    if isinstance(result, str):
        messages.append(result)
    else:
        for attr_name in ["in_progress_message", "success_message", "message"]:
            value = getattr(result, attr_name, None)
            if isinstance(value, str):
                messages.append(value)
    for document in _documents(result):
        messages.append(_document_filename(document))
    return messages


def _documents(result: Any) -> list[Any]:
    if isinstance(result, str):
        return []
    documents = getattr(result, "documents", None)
    if not isinstance(documents, list):
        raise AssertionError("Expected delivery result to expose document list.")
    return documents


def _document_filename(document: Any) -> str:
    filename = getattr(document, "filename", None)
    if not isinstance(filename, str):
        raise AssertionError("Expected document filename to be public text.")
    return filename


def _pending(identity: TelegramUserIdentity) -> PendingGeneration:
    return PendingGeneration(
        chat_id=identity.chat_id,
        telegram_user_id=identity.telegram_user_id,
        api_user_id="api-user-42",
        normalized_code=NORMALIZED_AD2_CODE,
        preview=_preview(),
        credits=CreditSummary(api_user_id="api-user-42", balance=7),
    )


def _preview(*, warnings: list[str] | None = None) -> PreviewSummary:
    return PreviewSummary(
        code=NORMALIZED_AD2_CODE,
        university="UNI",
        exam_type="Admision",
        profile_name="Matematica",
        question_count=40,
        course_selections=[
            PreviewCourseSelection(
                course="Algebra",
                selection_mode="topic_range",
                question_count=20,
                topics=["Ecuaciones", "Polinomios"],
            )
        ],
        warnings=warnings or [],
    )


def _identity() -> TelegramUserIdentity:
    return TelegramUserIdentity(
        telegram_user_id=123456789,
        chat_id=987654321,
        username="postulante_uni",
        first_name="Ana",
        last_name="Quispe",
        language_code="es",
    )


def _normalized(message: str) -> str:
    replacements = str.maketrans({"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u"})
    return message.lower().translate(replacements)


def _assert_no_private_leaks(test_case: unittest.TestCase, payload: Any) -> None:
    text = str(payload)
    for private_snippet in [
        TELEGRAM_TOKEN,
        SERVICE_TOKEN,
        "ADMILAB_TELEGRAM_BOT_TOKEN",
        "ADMILAB_API_SERVICE_TOKEN",
        "/home/dnl/Projects/AdmiLab",
        "/tmp/admilab",
        "data/generated",
        "Authorization",
        "Bearer",
        "Traceback",
    ]:
        test_case.assertNotIn(private_snippet, text)


if __name__ == "__main__":
    unittest.main()
