"""Pure handlers for the basic AdmiLab Telegram bot commands."""

from __future__ import annotations

import re
from collections.abc import MutableMapping
from typing import Any, Protocol

from admilab.telegram_bot.errors import ApiClientError, BotDomainError
from admilab.telegram_bot.messages import (
    build_api_error_message,
    build_credits_message,
    build_help_message,
    build_start_message,
)
from admilab.telegram_bot.models import CreditSummary, TelegramUserIdentity


_SAFE_COMMAND_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,31}$")


class _BasicApiClient(Protocol):
    def create_or_get_telegram_user(
        self,
        identity: TelegramUserIdentity | None = None,
        *,
        provider_user_id: int | str | None = None,
        display_name: str | None = None,
    ) -> dict[str, Any]:
        """Create or fetch the API user associated with a Telegram identity."""

    def get_credits(self, user_id: int | str) -> CreditSummary:
        """Return the public credit summary for an API user."""


class TelegramBotHandlers:
    """Small service layer for Telegram commands without Telegram SDK coupling."""

    def __init__(
        self,
        api_client: _BasicApiClient,
        pending_store: MutableMapping[int, object] | None = None,
    ) -> None:
        self.api_client = api_client
        self.pending_store = pending_store if pending_store is not None else {}

    def handle_start(self, identity: TelegramUserIdentity | None = None) -> str:
        """Return the welcome text without spending or checking credits."""

        return build_start_message()

    def handle_help(self) -> str:
        """Return supported-command guidance."""

        return build_help_message()

    def handle_credits(self, identity: TelegramUserIdentity) -> str:
        """Create or recover the Telegram user and show only the credit summary."""

        try:
            user = self.api_client.create_or_get_telegram_user(identity)
            api_user_id = _api_user_id(user)
            credits = self.api_client.get_credits(api_user_id)
        except BotDomainError as error:
            return build_api_error_message(error)
        return build_credits_message(credits)

    def handle_cancel(self, chat_id: int) -> str:
        """Clear a pending confirmation for the chat when one exists."""

        if chat_id in self.pending_store:
            del self.pending_store[chat_id]
            return (
                "Listo, cancele la confirmacion pendiente. "
                "No se genero ningun PDF ni se consumio credito."
            )
        return "No tengo una confirmacion pendiente para cancelar."

    def handle_unknown_command(self, command: str | None) -> str:
        """Return a safe response for unsupported slash commands."""

        if command:
            clean_command = command.strip().split(maxsplit=1)[0].removeprefix("/")
            if _SAFE_COMMAND_PATTERN.fullmatch(clean_command):
                return f"No reconozco /{clean_command}. Usa /help para ver los comandos disponibles."
        return "No reconozco ese comando. Usa /help para ver los comandos disponibles."


def _api_user_id(user: dict[str, Any]) -> int | str:
    user_id = user.get("id", user.get("user_id"))
    if user_id is None or str(user_id).strip() == "":
        raise ApiClientError("missing API user id", code="invalid_api_response")
    return user_id


__all__ = [
    "TelegramBotHandlers",
]
