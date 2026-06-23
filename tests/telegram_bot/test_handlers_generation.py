from __future__ import annotations

import unittest
from typing import Any

from admilab.telegram_bot.api_client import ApiGenerationResult
from admilab.telegram_bot.models import (
    CreditSummary,
    DownloadedPdf,
    PendingGeneration,
    PreviewCourseSelection,
    PreviewSummary,
    TelegramUserIdentity,
)


NORMALIZED_AD2_CODE = "AD2-UM-V01.01-A*-GR02.03-TE04.07-HJKM"


class TelegramBotGenerationHandlersTests(unittest.TestCase):
    def test_confirm_calls_generate_from_code_once(self) -> None:
        result, api_client = _confirm_success()

        self.assertEqual(1, len(_calls(api_client, "generate_from_code")))
        self.assertTrue(_delivery_message(result))

    def test_generation_receives_api_user_id_from_pending_state(self) -> None:
        _, api_client = _confirm_success(api_user_id="api-user-telegram-42")

        [call] = _calls(api_client, "generate_from_code")
        self.assertEqual("api-user-telegram-42", call["api_user_id"])
        self.assertNotEqual("api-user-telegram-42", call.get("user_id"))

    def test_generation_receives_normalized_ad2_code(self) -> None:
        _, api_client = _confirm_success(normalized_code=NORMALIZED_AD2_CODE)

        [call] = _calls(api_client, "generate_from_code")
        self.assertEqual(NORMALIZED_AD2_CODE, call["code"])

    def test_confirmation_state_shows_generation_progress_or_delivery(self) -> None:
        result, _ = _confirm_success()

        public_text = _normalized(_delivery_message(result))
        self.assertRegex(public_text, r"\b(generando|generacion|entreg|envi)\w*\b")

    def test_successful_generation_downloads_main_pdf(self) -> None:
        _, api_client = _confirm_success()
        self.assertEqual(
            [{"generation_id": "gen_telegram_success"}],
            _calls(api_client, "download_main_pdf"),
        )

    def test_successful_generation_downloads_answer_key_pdf(self) -> None:
        _, api_client = _confirm_success()

        self.assertEqual(
            [{"generation_id": "gen_telegram_success"}],
            _calls(api_client, "download_answer_key_pdf"),
        )

    def test_success_delivers_main_pdf_as_document_output(self) -> None:
        result, _ = _confirm_success()

        main_document = _document_by_kind(result, "main")
        self.assertEqual(
            "AdmiLab_gen_telegram_success.pdf",
            _document_filename(main_document),
        )
        self.assertEqual(b"%PDF-main", _document_content(main_document))

    def test_success_delivers_answer_key_pdf_as_document_output(self) -> None:
        result, _ = _confirm_success()

        answer_document = _document_by_kind(result, "answer_key")
        self.assertEqual(
            "AdmiLab_gen_telegram_success_clave.pdf",
            _document_filename(answer_document),
        )
        self.assertEqual(b"%PDF-answer-key", _document_content(answer_document))

    def test_final_message_confirms_delivery_of_two_pdfs(self) -> None:
        result, _ = _confirm_success()

        public_text = _normalized(_delivery_message(result))
        self.assertRegex(public_text, r"\b(dos|2|principal.*clave|clave.*principal)\b")
        self.assertIn("pdf", public_text)
        self.assertRegex(public_text, r"\b(entreg|envi)\w*\b")

    def test_success_output_does_not_expose_internal_paths_in_filenames_or_captions(
        self,
    ) -> None:
        result, _ = _confirm_success()

        public_texts = [_delivery_message(result)]
        for document in _delivery_documents(result):
            public_texts.append(_document_filename(document))
            public_texts.append(_document_caption(document))

        joined = "\n".join(public_texts)
        self.assertNotRegex(joined, r"(/home/|/tmp/|\\|127\.0\.0\.1|localhost|https?://)")
        self.assertNotIn("generated", _normalized(joined))
        self.assertNotIn("internal", _normalized(joined))


class FakeApiClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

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
        return ApiGenerationResult(
            status="success",
            generation_id="gen_telegram_success",
            main_pdf_url="/home/dnl/Projects/AdmiLab/data/generated/gen_telegram_success.pdf",
            answer_key_pdf_url="/tmp/admilab/internal/gen_telegram_success_clave.pdf",
            credits_spent=1,
            remaining_credits=2,
        )

    def download_main_pdf(self, generation_id: str) -> DownloadedPdf:
        self.calls.append(("download_main_pdf", {"generation_id": generation_id}))
        return DownloadedPdf(
            kind="main",
            filename="/home/dnl/Projects/AdmiLab/data/generated/gen_telegram_success.pdf",
            content=b"%PDF-main",
        )

    def download_answer_key_pdf(self, generation_id: str) -> DownloadedPdf:
        self.calls.append(("download_answer_key_pdf", {"generation_id": generation_id}))
        return DownloadedPdf(
            kind="answer_key",
            filename="/tmp/admilab/internal/gen_telegram_success_clave.pdf",
            content=b"%PDF-answer-key",
        )


def _confirm_success(
    *,
    api_user_id: str = "api-user-42",
    normalized_code: str = NORMALIZED_AD2_CODE,
) -> tuple[Any, FakeApiClient]:
    from admilab.telegram_bot.handlers import TelegramBotHandlers

    identity = _identity()
    api_client = FakeApiClient()
    pending_store: dict[int, Any] = {
        identity.chat_id: _pending(
            identity,
            api_user_id=api_user_id,
            normalized_code=normalized_code,
        )
    }
    handlers = TelegramBotHandlers(api_client, pending_store=pending_store)

    result = handlers.handle_confirm(identity.chat_id)

    return result, api_client


def _calls(api_client: FakeApiClient, name: str) -> list[dict[str, Any]]:
    return [payload for call_name, payload in api_client.calls if call_name == name]


def _delivery_message(result: Any) -> str:
    if isinstance(result, str):
        return result
    if isinstance(result, dict):
        message = result.get("message")
    else:
        message = getattr(result, "message", None)
    if not isinstance(message, str):
        raise AssertionError(
            "handle_confirm(chat_id) must return a delivery result with a public message."
        )
    return message


def _delivery_documents(result: Any) -> list[Any]:
    if isinstance(result, dict):
        documents = result.get("documents")
    else:
        documents = getattr(result, "documents", None)
    if not isinstance(documents, list):
        raise AssertionError("handle_confirm(chat_id) must return a delivery result with documents.")
    return documents


def _document_by_kind(result: Any, kind: str) -> Any:
    matches = [
        document
        for document in _delivery_documents(result)
        if _document_kind(document) == kind
    ]
    if not matches:
        raise AssertionError(f"Expected a delivered {kind!r} document.")
    return matches[0]


def _document_kind(document: Any) -> str | None:
    if isinstance(document, dict):
        return document.get("kind")
    return getattr(document, "kind", None)


def _document_filename(document: Any) -> str:
    if isinstance(document, dict):
        filename = document.get("filename")
    else:
        filename = getattr(document, "filename", None)
    if not isinstance(filename, str):
        raise AssertionError("Delivered documents must expose a public filename.")
    return filename


def _document_caption(document: Any) -> str:
    if isinstance(document, dict):
        caption = document.get("caption", "")
    else:
        caption = getattr(document, "caption", "")
    if caption is None:
        return ""
    if not isinstance(caption, str):
        raise AssertionError("Document captions must be strings when present.")
    return caption


def _document_content(document: Any) -> bytes:
    if isinstance(document, dict):
        content = document.get("content")
    else:
        content = getattr(document, "content", None)
    if not isinstance(content, bytes):
        raise AssertionError("Delivered documents must include PDF bytes.")
    return content


def _pending(
    identity: TelegramUserIdentity,
    *,
    api_user_id: str = "api-user-42",
    normalized_code: str = NORMALIZED_AD2_CODE,
) -> PendingGeneration:
    return PendingGeneration(
        chat_id=identity.chat_id,
        telegram_user_id=identity.telegram_user_id,
        api_user_id=api_user_id,
        normalized_code=normalized_code,
        preview=_preview(code=normalized_code),
        credits=CreditSummary(api_user_id=api_user_id, balance=3, generation_cost=1),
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


def _normalized(message: str) -> str:
    replacements = str.maketrans({"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u"})
    return message.lower().translate(replacements)


if __name__ == "__main__":
    unittest.main()
