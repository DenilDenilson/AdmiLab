from __future__ import annotations

import unittest
from typing import Any

from admilab.telegram_bot.api_client import ApiGenerationResult
from admilab.telegram_bot.models import (
    CreditSummary,
    PendingGeneration,
    PreviewCourseSelection,
    PreviewSummary,
    TelegramUserIdentity,
)


NORMALIZED_AD2_CODE = "AD2-UM-V01.01-A*-GR02.03-TE04.07-HJKM"


class TelegramBotConfirmationHandlersTests(unittest.TestCase):
    def test_preview_does_not_generate_without_explicit_confirmation(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store={})

        handlers.handle_academic_code(_identity(), NORMALIZED_AD2_CODE)

        self.assertEqual([], _generation_calls(api_client))

    def test_confirm_requires_pending_state(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store={})

        message = _handle_confirm(handlers, chat_id=987654321)

        self.assertEqual([], _generation_calls(api_client))
        self.assertRegex(_normalized(message), r"\b(no|falta|sin)\b")
        self.assertRegex(_normalized(message), r"\b(pendiente|codigo ad2|resumen)\b")

    def test_cancel_callback_clears_pending_state(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        identity = _identity()
        pending_store: dict[int, Any] = {identity.chat_id: _pending(identity)}
        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store=pending_store)

        message = _handle_cancel(handlers, identity.chat_id)

        self.assertEqual({}, pending_store)
        self.assertEqual([], _generation_calls(api_client))
        self.assertRegex(_normalized(message), r"\b(cancel|limpi|anulad)\w*\b")

    def test_confirm_uses_normalized_ad2_code(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        identity = _identity()
        pending_store: dict[int, Any] = {
            identity.chat_id: _pending(
                identity,
                normalized_code=NORMALIZED_AD2_CODE,
                preview=_preview(code="ad2-um-v01.01-a*-gr02.03-te04.07-hjkm"),
            )
        }
        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store=pending_store)

        _handle_confirm(handlers, identity.chat_id)

        self.assertEqual([NORMALIZED_AD2_CODE], [call["code"] for call in _generation_calls(api_client)])

    def test_confirm_uses_api_user_from_pending_state(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        identity = _identity(telegram_user_id=123456789, chat_id=987654321)
        pending_store: dict[int, Any] = {
            identity.chat_id: _pending(identity, api_user_id="api-user-42")
        }
        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store=pending_store)

        _handle_confirm(handlers, identity.chat_id)

        self.assertEqual(
            ["api-user-42"],
            [call["user_id"] for call in _generation_calls(api_client)],
        )
        self.assertNotIn(
            identity.telegram_user_id,
            [call["user_id"] for call in _generation_calls(api_client)],
        )

    def test_double_confirmation_does_not_trigger_two_generations(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        identity = _identity()
        pending_store: dict[int, Any] = {identity.chat_id: _pending(identity)}
        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store=pending_store)

        first_message = _handle_confirm(handlers, identity.chat_id)
        second_message = _handle_confirm(handlers, identity.chat_id)

        self.assertEqual(1, len(_generation_calls(api_client)))
        self.assertNotEqual("", first_message.strip())
        self.assertRegex(_normalized(second_message), r"\b(no|ya|pendiente|confirmad)\w*\b")

    def test_confirm_with_expired_pending_state_shows_clear_error(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        identity = _identity()
        pending_store: dict[int, Any] = {
            identity.chat_id: _pending(
                identity,
                expires_at="2026-06-10T08:00:00-05:00",
            )
        }
        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store=pending_store)

        message = _handle_confirm(handlers, identity.chat_id)

        self.assertEqual([], _generation_calls(api_client))
        self.assertNotIn(identity.chat_id, pending_store)
        normalized = _normalized(message)
        self.assertRegex(normalized, r"\b(expir|venc|caduc)\w*\b")
        self.assertIn("ad2", normalized)


class FakeApiClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def preview_code(self, code: str) -> PreviewSummary:
        self.calls.append(("preview_code", {"code": code}))
        return _preview(code=code)

    def create_or_get_telegram_user(self, identity: TelegramUserIdentity) -> dict[str, Any]:
        self.calls.append(("create_or_get_telegram_user", {"identity": identity}))
        return {"id": "api-user-42", "provider": "telegram"}

    def get_credits(self, user_id: int | str) -> CreditSummary:
        self.calls.append(("get_credits", {"user_id": user_id}))
        return CreditSummary(api_user_id=str(user_id), balance=3, generation_cost=1)

    def generate_from_code(
        self,
        user_id: int | str | None = None,
        code: str | None = None,
        *,
        api_user_id: int | str | None = None,
        alias: str | None = None,
    ) -> ApiGenerationResult:
        resolved_user_id = api_user_id if api_user_id is not None else user_id
        self.calls.append(
            (
                "generate_from_code",
                {
                    "user_id": resolved_user_id,
                    "code": code,
                    "alias": alias,
                },
            )
        )
        return ApiGenerationResult(
            status="success",
            generation_id="exam_20260610T153000Z_tg",
            main_pdf_url="/api/generations/exam_20260610T153000Z_tg/files/main",
            answer_key_pdf_url="/api/generations/exam_20260610T153000Z_tg/files/answer-key",
            credits_spent=1,
            remaining_credits=2,
        )


def _handle_confirm(handlers: Any, chat_id: int) -> str:
    if hasattr(handlers, "handle_confirm"):
        return handlers.handle_confirm(chat_id)
    raise AssertionError("TelegramBotHandlers must expose handle_confirm(chat_id).")


def _handle_cancel(handlers: Any, chat_id: int) -> str:
    if hasattr(handlers, "handle_cancel"):
        return handlers.handle_cancel(chat_id)
    if hasattr(handlers, "handle_cancel_callback"):
        return handlers.handle_cancel_callback(chat_id)
    raise AssertionError("TelegramBotHandlers must expose handle_cancel(chat_id).")


def _generation_calls(api_client: FakeApiClient) -> list[dict[str, Any]]:
    return [payload for name, payload in api_client.calls if name == "generate_from_code"]


def _pending(
    identity: TelegramUserIdentity,
    *,
    api_user_id: str = "api-user-42",
    normalized_code: str = NORMALIZED_AD2_CODE,
    preview: PreviewSummary | None = None,
    expires_at: str | None = None,
) -> PendingGeneration:
    return PendingGeneration(
        chat_id=identity.chat_id,
        telegram_user_id=identity.telegram_user_id,
        api_user_id=api_user_id,
        normalized_code=normalized_code,
        preview=preview or _preview(code=normalized_code),
        credits=CreditSummary(api_user_id=api_user_id, balance=3, generation_cost=1),
        created_at="2026-06-10T07:30:00-05:00",
        expires_at=expires_at,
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
