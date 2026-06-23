"""Telegram SDK adapter for the AdmiLab bot."""

from __future__ import annotations

import logging
from collections.abc import Callable, MutableMapping
from io import BytesIO
from typing import Any

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputFile, Update
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackContext,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from admilab.telegram_bot.api_client import AdmiLabApiClient
from admilab.telegram_bot.errors import BotConfigurationError
from admilab.telegram_bot.handlers import (
    CANCEL_CALLBACK_DATA,
    CONFIRM_CALLBACK_DATA,
    TelegramBotHandlers,
)
from admilab.telegram_bot.models import (
    BotDeliveryResult,
    DownloadedPdf,
    TelegramUserIdentity,
)
from admilab.telegram_bot.parser import parse_user_input
from admilab.telegram_bot.settings import (
    TelegramBotSettings,
    load_telegram_bot_settings,
)


LOGGER = logging.getLogger(__name__)
HANDLERS_KEY = "admilab_handlers"


def build_telegram_handlers(
    settings: TelegramBotSettings,
    *,
    api_client: Any | None = None,
    pending_store: MutableMapping[int, object] | None = None,
) -> TelegramBotHandlers:
    """Build the pure bot service used by Telegram callbacks."""

    client = api_client or AdmiLabApiClient(settings)
    return TelegramBotHandlers(client, pending_store=pending_store)


def create_telegram_application(
    settings: TelegramBotSettings,
    *,
    handlers: TelegramBotHandlers | None = None,
    api_client: Any | None = None,
    pending_store: MutableMapping[int, object] | None = None,
    application_builder_factory: Callable[[], Any] = ApplicationBuilder,
) -> Application[Any, Any, Any, Any, Any, Any]:
    """Create the Telegram application without starting polling."""

    validate_runtime_settings(settings)
    bot_handlers = handlers or build_telegram_handlers(
        settings,
        api_client=api_client,
        pending_store=pending_store,
    )
    builder = application_builder_factory()
    builder = builder.token(settings.telegram_bot_token)
    builder = _maybe_configure_timeout(
        builder,
        "connect_timeout",
        settings.request_timeout_seconds,
    )
    builder = _maybe_configure_timeout(
        builder,
        "read_timeout",
        settings.request_timeout_seconds,
    )
    builder = _maybe_configure_timeout(
        builder,
        "write_timeout",
        settings.request_timeout_seconds,
    )
    builder = _maybe_configure_timeout(
        builder,
        "media_write_timeout",
        settings.media_write_timeout_seconds,
    )
    application = builder.build()
    register_telegram_handlers(application, bot_handlers)
    return application


def register_telegram_handlers(
    application: Any,
    handlers: TelegramBotHandlers,
) -> None:
    """Register all Telegram routes on an application-like object."""

    application.bot_data[HANDLERS_KEY] = handlers
    application.add_handler(CommandHandler("start", _start_command))
    application.add_handler(CommandHandler("help", _help_command))
    application.add_handler(CommandHandler("credits", _credits_command))
    application.add_handler(CommandHandler("cancel", _cancel_command))
    application.add_handler(CommandHandler("generate", _generate_command))
    application.add_handler(CallbackQueryHandler(_callback_query))
    application.add_handler(MessageHandler(filters.COMMAND, _text_message))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, _text_message)
    )
    application.add_error_handler(_runtime_error)


def validate_runtime_settings(settings: TelegramBotSettings) -> None:
    """Reject runtime modes outside this local-polling spec."""

    if not settings.telegram_polling:
        raise BotConfigurationError(
            "Telegram webhook mode is not supported in this spec",
            code="unsupported_bot_runtime",
        )


def run_polling(
    settings: TelegramBotSettings | None = None,
    *,
    application: Application[Any, Any, Any, Any, Any, Any] | None = None,
) -> None:
    """Run the bot in local polling mode until interrupted."""

    runtime_settings = settings or load_telegram_bot_settings()
    validate_runtime_settings(runtime_settings)
    telegram_application = application or create_telegram_application(
        runtime_settings
    )
    LOGGER.info("Starting AdmiLab Telegram bot in polling mode")
    telegram_application.run_polling(
        allowed_updates=Update.ALL_TYPES,
        close_loop=True,
        stop_signals=None,
    )


def main() -> int:
    """Console entrypoint for `python -m admilab.telegram_bot.app`."""

    configure_logging()
    try:
        run_polling()
    except BotConfigurationError as exc:
        LOGGER.error("Telegram bot configuration error: %s", exc)
        return 2
    except KeyboardInterrupt:
        LOGGER.info("AdmiLab Telegram bot stopped by user")
        return 0
    return 0


def configure_logging() -> None:
    """Configure local logs without exposing Telegram bot URLs with tokens."""

    logging.basicConfig(level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


async def _start_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    handlers = _handlers_from_context(context)
    await _reply_text(update, handlers.handle_start(_identity_from_update(update)))


async def _help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    handlers = _handlers_from_context(context)
    await _reply_text(update, handlers.handle_help())


async def _credits_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    handlers = _handlers_from_context(context)
    identity = _identity_from_update(update)
    if identity is None:
        await _reply_text(update, "No pude identificar este chat de Telegram.")
        return
    await _reply_text(update, handlers.handle_credits(identity))


async def _cancel_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    handlers = _handlers_from_context(context)
    chat_id = _chat_id_from_update(update)
    if chat_id is None:
        await _reply_text(update, "No pude identificar este chat de Telegram.")
        return
    await _reply_text(update, handlers.handle_cancel(chat_id))


async def _generate_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    await _text_message(update, context)


async def _text_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    handlers = _handlers_from_context(context)
    identity = _identity_from_update(update)
    if identity is None:
        await _reply_text(update, "No pude identificar este chat de Telegram.")
        return

    text = update.effective_message.text if update.effective_message else None
    parsed = parse_user_input(text)
    result = handlers.handle_text(identity, text)
    keyboard = (
        _confirmation_keyboard()
        if parsed.kind == "academic_code" and identity.chat_id in handlers.pending_store
        else None
    )
    await _send_result(update, context, result, reply_markup=keyboard)


async def _callback_query(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    handlers = _handlers_from_context(context)
    query = update.callback_query
    if query is None:
        return

    await query.answer()
    chat_id = _chat_id_from_update(update)
    if chat_id is None:
        if query.message is not None:
            await query.message.reply_text("No pude identificar este chat de Telegram.")
        return

    result = handlers.handle_callback(chat_id, query.data)
    await _send_result(update, context, result)


async def _send_result(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    result: str | BotDeliveryResult,
    *,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> None:
    if isinstance(result, BotDeliveryResult):
        await _reply_text(update, result.in_progress_message)
        try:
            for document in result.documents:
                await _send_document(update, context, document)
        except TelegramError as exc:
            LOGGER.warning(
                "Telegram document delivery failed: %s",
                exc.__class__.__name__,
            )
            await _reply_text(
                update,
                (
                    "El simulacro se genero, pero Telegram no pudo recibir los "
                    "PDFs en este intento. Escribenos para revisar la entrega."
                ),
            )
            return
        await _reply_text(update, result.success_message)
        return

    await _reply_text(update, result, reply_markup=reply_markup)


async def _reply_text(
    update: Update,
    text: str,
    *,
    reply_markup: InlineKeyboardMarkup | None = None,
) -> None:
    if update.effective_message is not None:
        await update.effective_message.reply_text(text, reply_markup=reply_markup)
        return
    if update.effective_chat is not None:
        await update.effective_chat.send_message(text, reply_markup=reply_markup)


async def _send_document(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    document: DownloadedPdf,
) -> None:
    chat_id = _chat_id_from_update(update)
    if chat_id is None:
        return
    payload = InputFile(BytesIO(document.content), filename=document.filename)
    await context.bot.send_document(
        chat_id=chat_id,
        document=payload,
        filename=document.filename,
    )


async def _runtime_error(
    update: object,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    error = getattr(context, "error", None)
    LOGGER.warning(
        "Telegram update failed: %s",
        error.__class__.__name__ if error is not None else "unknown",
    )
    if isinstance(update, Update):
        try:
            await _reply_text(
                update,
                "No pude completar esa accion en Telegram. Intentalo de nuevo en unos momentos.",
            )
        except TelegramError:
            LOGGER.warning("Telegram error notification also failed")


def _confirmation_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "Generar PDFs",
                    callback_data=CONFIRM_CALLBACK_DATA,
                ),
                InlineKeyboardButton(
                    "Cancelar",
                    callback_data=CANCEL_CALLBACK_DATA,
                ),
            ]
        ]
    )


def _maybe_configure_timeout(builder: Any, method_name: str, timeout: float) -> Any:
    configure = getattr(builder, method_name, None)
    if not callable(configure):
        return builder
    return configure(timeout)


def _handlers_from_context(context: CallbackContext[Any, Any, Any, Any]) -> Any:
    handlers = context.application.bot_data.get(HANDLERS_KEY)
    if handlers is None:
        raise RuntimeError("AdmiLab Telegram handlers were not registered")
    return handlers


def _identity_from_update(update: Update) -> TelegramUserIdentity | None:
    user = update.effective_user
    chat = update.effective_chat
    if user is None or chat is None:
        return None
    return TelegramUserIdentity(
        telegram_user_id=user.id,
        chat_id=chat.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        language_code=user.language_code,
    )


def _chat_id_from_update(update: Update) -> int | None:
    if update.effective_chat is None:
        return None
    return update.effective_chat.id


if __name__ == "__main__":
    raise SystemExit(main())


__all__ = [
    "HANDLERS_KEY",
    "build_telegram_handlers",
    "configure_logging",
    "create_telegram_application",
    "main",
    "register_telegram_handlers",
    "run_polling",
    "validate_runtime_settings",
]
