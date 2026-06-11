"""Pure handlers for the basic AdmiLab Telegram bot commands."""

from __future__ import annotations

import re
from collections.abc import MutableMapping
from datetime import UTC, datetime
from typing import Any, Protocol

from admilab.telegram_bot.errors import (
    ApiClientError,
    BotDomainError,
    GenerationFailedError,
    InsufficientCreditsError,
    PendingGenerationError,
)
from admilab.telegram_bot.messages import (
    build_api_error_message,
    build_confirmation_message,
    build_commands_only_message,
    build_credits_message,
    build_delivery_success_message,
    build_generate_usage_message,
    build_generation_in_progress_message,
    build_help_message,
    build_insufficient_credits_message,
    build_invalid_code_message,
    build_preview_summary_message,
    build_start_message,
)
from admilab.telegram_bot.models import (
    BotDeliveryResult,
    CreditSummary,
    DownloadedPdf,
    GenerationResult,
    PendingGeneration,
    PreviewSummary,
    TelegramUserIdentity,
)
from admilab.telegram_bot.parser import normalize_academic_code, parse_user_input
from admilab.telegram_bot.state import PendingGenerationStore


_SAFE_COMMAND_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]{0,31}$")
CONFIRM_CALLBACK_DATA = "confirm_generation"
CANCEL_CALLBACK_DATA = "cancel_generation"
_CONFIRM_CALLBACK_ALIASES = frozenset(
    {
        CONFIRM_CALLBACK_DATA,
        "confirm",
        "confirmar",
        "admilab:confirm",
        "admilab:confirm_generation",
    }
)
_CANCEL_CALLBACK_ALIASES = frozenset(
    {
        CANCEL_CALLBACK_DATA,
        "cancel",
        "cancelar",
        "admilab:cancel",
        "admilab:cancel_generation",
    }
)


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

    def preview_code(self, code: str) -> PreviewSummary:
        """Return the academic preview for a normalized AD2 code."""

    def generate_from_code(
        self,
        user_id: int | str | None = None,
        code: str | None = None,
        *,
        api_user_id: int | str | None = None,
        alias: str | None = None,
    ) -> object:
        """Generate a PDF exam from a public AD2 code."""

    def download_main_pdf(self, generation_id: str) -> DownloadedPdf:
        """Download the main generated PDF through the public API endpoint."""

    def download_answer_key_pdf(self, generation_id: str) -> DownloadedPdf:
        """Download the answer-key PDF through the public API endpoint."""


class TelegramBotHandlers:
    """Small service layer for Telegram commands without Telegram SDK coupling."""

    def __init__(
        self,
        api_client: _BasicApiClient,
        pending_store: MutableMapping[int, object] | None = None,
    ) -> None:
        self.api_client = api_client
        self.pending_store = (
            pending_store if pending_store is not None else PendingGenerationStore()
        )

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

    def handle_text(self, identity: TelegramUserIdentity, text: str | None) -> str:
        """Handle a raw Telegram text message without Telegram SDK coupling."""

        parsed = parse_user_input(text)
        if parsed.kind == "academic_code" and parsed.normalized_code is not None:
            return self.handle_academic_code(identity, parsed.normalized_code)
        if parsed.kind == "known_command":
            if parsed.command == "start":
                return self.handle_start(identity)
            if parsed.command == "help":
                return self.handle_help()
            if parsed.command == "credits":
                return self.handle_credits(identity)
            if parsed.command == "cancel":
                return self.handle_cancel(identity.chat_id)
            if parsed.command == "generate":
                return build_generate_usage_message()
        if parsed.kind == "unknown_command":
            return self.handle_unknown_command(parsed.command)
        return build_commands_only_message()

    def handle_academic_code(
        self,
        identity: TelegramUserIdentity,
        code: str,
    ) -> str:
        """Preview a normalized AD2 code and prepare an explicit confirmation."""

        normalized_code = normalize_academic_code(code)
        if normalized_code is None:
            return build_invalid_code_message()

        try:
            preview = self.api_client.preview_code(normalized_code)
            user = self.api_client.create_or_get_telegram_user(identity)
            api_user_id = _api_user_id(user)
            credits = self.api_client.get_credits(api_user_id)
        except BotDomainError as error:
            return build_api_error_message(error)

        pending = PendingGeneration(
            chat_id=identity.chat_id,
            telegram_user_id=identity.telegram_user_id,
            api_user_id=str(api_user_id),
            normalized_code=normalized_code,
            preview=preview,
            credits=credits,
        )
        preview_message = build_preview_summary_message(preview, credits)
        if not credits.can_generate:
            self.pending_store.pop(identity.chat_id, None)
            return "\n\n".join(
                [
                    preview_message,
                    build_insufficient_credits_message(credits),
                ]
            )

        self._put_pending(pending)
        return "\n\n".join(
            [
                preview_message,
                build_confirmation_message(preview, credits),
            ]
        )

    def handle_callback(
        self,
        chat_id: int,
        callback_data: str | None,
    ) -> str | BotDeliveryResult:
        """Handle a Telegram callback payload without Telegram SDK coupling."""

        normalized_callback = (callback_data or "").strip().lower()
        if normalized_callback in _CONFIRM_CALLBACK_ALIASES:
            return self.handle_confirm(chat_id)
        if normalized_callback in _CANCEL_CALLBACK_ALIASES:
            return self.handle_cancel(chat_id)
        return "No reconozco esa accion. Usa /help para ver los comandos disponibles."

    def handle_confirm_callback(self, chat_id: int) -> str | BotDeliveryResult:
        """Compatibility wrapper for explicit confirmation callbacks."""

        return self.handle_confirm(chat_id)

    def handle_confirm_delivery(self, chat_id: int) -> BotDeliveryResult:
        """Confirm once, generate both PDFs, and return a pure delivery payload."""

        return self.confirm_generation(chat_id)

    def confirm_generation(self, chat_id: int) -> BotDeliveryResult:
        """Generate and download both PDFs after claiming pending state once."""

        pending = self._claim_pending_or_raise(chat_id)
        if not pending.credits.can_generate:
            raise InsufficientCreditsError(
                "insufficient credits",
                code="insufficient_credits",
            )

        generation_metadata = self.api_client.generate_from_code(
            api_user_id=pending.api_user_id,
            code=pending.normalized_code,
        )
        generation_id = _generation_id(generation_metadata)
        main_pdf = _with_public_filename(
            self.api_client.download_main_pdf(generation_id),
            _public_pdf_filename(generation_id, suffix=None),
        )
        answer_key_pdf = _with_public_filename(
            self.api_client.download_answer_key_pdf(generation_id),
            _public_pdf_filename(generation_id, suffix="clave"),
        )

        remaining_credits = _remaining_credits(generation_metadata)
        if remaining_credits is None:
            remaining_credits = self._latest_credit_balance(pending.api_user_id)

        result = GenerationResult(
            generation_id=generation_id,
            main_pdf=main_pdf,
            answer_key_pdf=answer_key_pdf,
            main_pdf_url=_optional_attr(generation_metadata, "main_pdf_url"),
            answer_key_pdf_url=_optional_attr(generation_metadata, "answer_key_pdf_url"),
            credits_spent=_credits_spent(generation_metadata),
            remaining_credits=remaining_credits,
            generated_at=datetime.now(UTC).isoformat(),
        )
        return BotDeliveryResult(
            generation=result,
            in_progress_message=build_generation_in_progress_message(),
            success_message=build_delivery_success_message(result),
        )

    def handle_cancel_callback(self, chat_id: int) -> str:
        """Compatibility wrapper for explicit cancellation callbacks."""

        return self.handle_cancel(chat_id)

    def handle_confirm(self, chat_id: int) -> str | BotDeliveryResult:
        """Consume pending confirmation and prepare generation once."""

        if _supports_pdf_delivery(self.api_client):
            try:
                return self.confirm_generation(chat_id)
            except PendingGenerationError as error:
                if error.code == "pending_generation_expired":
                    return (
                        "La confirmacion pendiente expiro. "
                        "Usa /generate <codigo AD2> otra vez para ver un resumen actualizado."
                    )
                return build_api_error_message(error)
            except BotDomainError as error:
                return build_api_error_message(error)

        pending_status, pending = self._claim_pending_status(chat_id)
        if pending_status == "expired":
            return (
                "La confirmacion pendiente expiro. "
                "Usa /generate <codigo AD2> otra vez para ver un resumen actualizado."
            )
        if pending is None:
            return build_api_error_message(
                PendingGenerationError(
                    "missing or expired pending generation",
                    code="pending_generation_missing",
                )
            )
        if not pending.credits.can_generate:
            return build_insufficient_credits_message(pending.credits)

        generate_from_code = getattr(self.api_client, "generate_from_code", None)
        if callable(generate_from_code):
            try:
                generate_from_code(
                    api_user_id=pending.api_user_id,
                    code=pending.normalized_code,
                )
            except BotDomainError as error:
                return build_api_error_message(error, pending.credits)

        return build_generation_in_progress_message()

    def _claim_pending_or_raise(self, chat_id: int) -> PendingGeneration:
        pending_status, pending = self._claim_pending_status(chat_id)
        if pending_status == "expired":
            raise PendingGenerationError(
                "expired pending generation",
                code="pending_generation_expired",
            )
        if pending is None:
            raise PendingGenerationError(
                "missing or expired pending generation",
                code="pending_generation_missing",
            )
        return pending

    def _latest_credit_balance(self, api_user_id: str) -> int | None:
        try:
            return self.api_client.get_credits(api_user_id).balance
        except BotDomainError:
            return None

    def handle_cancel(self, chat_id: int) -> str:
        """Clear a pending confirmation for the chat when one exists."""

        if self._discard_pending(chat_id):
            return (
                "Listo, cancele la confirmacion pendiente. "
                "No se genero ningun PDF ni se consumio credito."
            )
        return "No tengo una confirmacion pendiente para cancelar."

    def _put_pending(self, pending: PendingGeneration) -> None:
        put = getattr(self.pending_store, "put", None)
        if callable(put):
            put(pending)
            return
        self.pending_store[pending.chat_id] = pending

    def _claim_pending_status(self, chat_id: int) -> tuple[str, PendingGeneration | None]:
        claim_status = getattr(self.pending_store, "claim_status", None)
        if callable(claim_status):
            status, pending = claim_status(chat_id)
            if status == "expired":
                return "expired", None
            if isinstance(pending, PendingGeneration):
                return "claimed", pending
            return "missing", None

        claim = getattr(self.pending_store, "claim", None)
        if callable(claim):
            pending = claim(chat_id)
            if isinstance(pending, PendingGeneration):
                return "claimed", pending
            return "missing", None

        pending = self.pending_store.pop(chat_id, None)
        if not isinstance(pending, PendingGeneration):
            return "missing", None
        if _pending_has_expired(pending):
            return "expired", None
        return "claimed", pending

    def _discard_pending(self, chat_id: int) -> bool:
        discard = getattr(self.pending_store, "discard", None)
        if callable(discard):
            return bool(discard(chat_id))
        return self.pending_store.pop(chat_id, None) is not None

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


def _pending_has_expired(pending: PendingGeneration) -> bool:
    expires_at = _parse_datetime(pending.expires_at)
    return expires_at is not None and datetime.now(UTC) >= expires_at


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def _generation_id(generation_metadata: object) -> str:
    generation_id = _optional_attr(generation_metadata, "generation_id")
    if generation_id:
        return generation_id
    raise GenerationFailedError(
        "missing generation id",
        code="invalid_api_response",
    )


def _remaining_credits(generation_metadata: object) -> int | None:
    value = getattr(generation_metadata, "remaining_credits", None)
    if isinstance(value, bool) or value is None:
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def _credits_spent(generation_metadata: object) -> int:
    value = getattr(generation_metadata, "credits_spent", 1)
    if isinstance(value, bool):
        return 1
    try:
        credits_spent = int(value)
    except (TypeError, ValueError):
        return 1
    return credits_spent if credits_spent > 0 else 1


def _optional_attr(source: object, name: str) -> str | None:
    value = getattr(source, name, None)
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text or None


def _with_public_filename(pdf: DownloadedPdf, filename: str) -> DownloadedPdf:
    return DownloadedPdf(
        kind=pdf.kind,
        filename=filename,
        content=pdf.content,
        content_type=pdf.content_type,
    )


def _supports_pdf_delivery(api_client: object) -> bool:
    return callable(getattr(api_client, "download_main_pdf", None)) and callable(
        getattr(api_client, "download_answer_key_pdf", None)
    )


def _public_pdf_filename(generation_id: str, *, suffix: str | None) -> str:
    parts = ["AdmiLab", _public_generation_token(generation_id)]
    if suffix:
        parts.append(suffix)
    stem = "_".join(_filename_token(part) for part in parts if _filename_token(part))
    return f"{stem or 'AdmiLab_simulacro'}.pdf"


def _public_generation_token(generation_id: str) -> str:
    token = _filename_token(generation_id)
    if not token:
        return "simulacro"
    if re.search(
        r"(?:home|tmp|var|etc|data|generated|internal|token|secret|bearer|localhost|127)",
        token,
        re.IGNORECASE,
    ):
        return "simulacro"
    return token


def _filename_token(value: object) -> str:
    text = str(value or "").strip()
    text = re.sub(r"[^A-Za-z0-9]+", "_", text)
    text = re.sub(r"_+", "_", text).strip("_")
    return text[:48]


__all__ = [
    "CANCEL_CALLBACK_DATA",
    "CONFIRM_CALLBACK_DATA",
    "TelegramBotHandlers",
]
