from __future__ import annotations

import unittest
from typing import Any

from admilab.telegram_bot.messages import (
    credits_message,
    help_message,
    start_message,
)
from admilab.telegram_bot.models import CreditSummary, TelegramUserIdentity


class TelegramBotBasicHandlersTests(unittest.TestCase):
    def test_start_returns_start_message_without_api_calls(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client)

        message = handlers.handle_start(_identity())

        self.assertEqual(start_message(), message)
        self.assertEqual([], api_client.calls)

    def test_help_returns_help_message_without_api_calls(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client)

        message = handlers.handle_help()

        self.assertEqual(help_message(), message)
        self.assertEqual([], api_client.calls)

    def test_credits_for_new_user_creates_user_gets_balance_and_shows_balance(
        self,
    ) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        identity = _identity()
        api_client = FakeApiClient(
            user={"id": 42, "provider": "telegram", "created": True},
            credits=CreditSummary(api_user_id="42", balance=7),
        )
        handlers = TelegramBotHandlers(api_client)

        message = handlers.handle_credits(identity)

        self.assertEqual(credits_message(CreditSummary(api_user_id="42", balance=7)), message)
        self.assertEqual(
            [
                ("create_or_get_telegram_user", identity),
                ("get_credits", 42),
            ],
            api_client.calls,
        )

    def test_credits_for_existing_user_gets_balance_without_created_assumption(
        self,
    ) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        identity = _identity(telegram_user_id=777, chat_id=888)
        api_client = FakeApiClient(
            user={"id": "existing-77", "provider": "telegram"},
            credits=CreditSummary(api_user_id="existing-77", balance=3),
        )
        handlers = TelegramBotHandlers(api_client)

        message = handlers.handle_credits(identity)

        self.assertIn("3", message)
        self.assertIn("AdmiCredito", message)
        self.assertEqual(
            [
                ("create_or_get_telegram_user", identity),
                ("get_credits", "existing-77"),
            ],
            api_client.calls,
        )

    def test_cancel_without_pending_state_stays_idle_without_api_calls(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        pending_store: dict[int, Any] = {}
        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store=pending_store)

        message = handlers.handle_cancel(987654321)

        self.assertEqual({}, pending_store)
        self.assertEqual([], api_client.calls)
        self.assertIn("no", _normalized(message))
        self.assertRegex(_normalized(message), r"\b(pendiente|confirmacion|codigo)\b")

    def test_cancel_with_pending_state_clears_state_without_api_calls(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        identity = _identity(chat_id=987654321)
        pending_store: dict[int, Any] = {
            identity.chat_id: {"normalized_code": "AD2-UM-V01.01-A*-GR02.03"}
        }
        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store=pending_store)

        message = handlers.handle_cancel(identity.chat_id)

        self.assertEqual({}, pending_store)
        self.assertEqual([], api_client.calls)
        self.assertRegex(_normalized(message), r"\b(cancel|limpi|anulad)\w*\b")
        self.assertRegex(_normalized(message), r"\b(codigo|confirmacion|pendiente)\b")

    def test_unknown_command_returns_short_helpful_message_without_api_calls(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client)

        message = handlers.handle_unknown_command("/ranking")

        normalized = _normalized(message)
        self.assertEqual([], api_client.calls)
        self.assertIn("comando", normalized)
        self.assertRegex(normalized, r"\b(no|desconoc|reconoc)\w*\b")
        self.assertIn("/help", message)

    def test_credits_does_not_show_full_ledger(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient(
            user={"id": 42, "provider": "telegram", "created": False},
            credits=CreditSummary(api_user_id="42", balance=5),
        )
        handlers = TelegramBotHandlers(api_client)

        message = handlers.handle_credits(_identity())

        normalized = _normalized(message)
        self.assertIn("5", message)
        for forbidden in [
            "ledger",
            "historial completo",
            "transacciones",
            "credit_events",
            "reservation_id",
            "balance_before",
            "balance_after",
        ]:
            self.assertNotIn(forbidden, normalized)


class FakeApiClient:
    def __init__(
        self,
        *,
        user: dict[str, Any] | None = None,
        credits: CreditSummary | None = None,
    ) -> None:
        self.user = user or {"id": 42, "provider": "telegram"}
        self.credits = credits or CreditSummary(api_user_id=str(self.user["id"]), balance=7)
        self.calls: list[tuple[str, Any]] = []

    def create_or_get_telegram_user(self, identity: TelegramUserIdentity) -> dict[str, Any]:
        self.calls.append(("create_or_get_telegram_user", identity))
        return self.user

    def get_credits(self, user_id: int | str) -> CreditSummary:
        self.calls.append(("get_credits", user_id))
        return self.credits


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
