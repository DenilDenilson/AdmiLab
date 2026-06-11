from __future__ import annotations

import importlib
import logging
import os
import sys
import unittest
from typing import Any
from unittest import mock

from admilab.telegram_bot.settings import TelegramBotSettings


VALID_ENV = {
    "ADMILAB_TELEGRAM_BOT_TOKEN": "123456789:telegram-secret-token",
    "ADMILAB_API_BASE_URL": "http://127.0.0.1:8016/",
    "ADMILAB_API_SERVICE_TOKEN": "service-token-for-api",
}


class TelegramBotAppWiringTests(unittest.TestCase):
    def test_app_module_exposes_builder_and_runtime_entrypoints(self) -> None:
        app_module = importlib.import_module("admilab.telegram_bot.app")

        self.assertTrue(callable(getattr(app_module, "create_telegram_application", None)))
        self.assertTrue(callable(getattr(app_module, "run_polling", None)))
        self.assertTrue(callable(getattr(app_module, "main", None)))

    def test_create_telegram_application_registers_ptb_handlers_without_network(
        self,
    ) -> None:
        from telegram.ext import CallbackQueryHandler, CommandHandler, MessageHandler

        app_module = importlib.import_module("admilab.telegram_bot.app")
        fake_application = FakeTelegramApplication()
        fake_builder = FakeApplicationBuilder(fake_application)
        settings = _settings()

        application = app_module.create_telegram_application(
            settings,
            api_client=FakeApiClient(),
            application_builder_factory=lambda: fake_builder,
        )

        self.assertIs(fake_application, application)
        self.assertEqual(settings.telegram_bot_token, fake_builder.token_value)
        self.assertEqual(0, fake_application.run_polling_calls)
        self.assertEqual(0, fake_application.run_webhook_calls)
        self.assertIn(
            ("media_write_timeout", (settings.media_write_timeout_seconds,), {}),
            fake_builder.calls,
        )
        self.assertEqual(1, len(fake_application.error_handlers))

        handlers = fake_application.handlers
        command_handlers = [
            handler for handler in handlers if isinstance(handler, CommandHandler)
        ]
        command_names = {
            command
            for handler in command_handlers
            for command in getattr(handler, "commands", frozenset())
        }

        self.assertGreaterEqual(
            command_names,
            {"start", "help", "generate", "credits", "cancel"},
        )
        self.assertTrue(
            any(isinstance(handler, MessageHandler) for handler in handlers),
            "text messages must be wired through python-telegram-bot MessageHandler",
        )
        self.assertTrue(
            any(isinstance(handler, CallbackQueryHandler) for handler in handlers),
            "callbacks must be wired through python-telegram-bot CallbackQueryHandler",
        )

    def test_importing_app_module_does_not_start_polling_or_validate_env(self) -> None:
        sys.modules.pop("admilab.telegram_bot.app", None)

        with mock.patch.dict(os.environ, {}, clear=True):
            app_module = importlib.import_module("admilab.telegram_bot.app")

        self.assertTrue(callable(app_module.create_telegram_application))

    def test_importing_package_root_does_not_import_runtime_app(self) -> None:
        sys.modules.pop("admilab.telegram_bot", None)
        sys.modules.pop("admilab.telegram_bot.app", None)

        importlib.import_module("admilab.telegram_bot")

        self.assertNotIn("admilab.telegram_bot.app", sys.modules)

    def test_run_polling_validates_settings_before_starting_runtime(self) -> None:
        from admilab.telegram_bot.errors import BotConfigurationError

        app_module = importlib.import_module("admilab.telegram_bot.app")
        fake_application = FakeTelegramApplication()
        settings = _settings(telegram_polling=False)

        with self.assertRaises(BotConfigurationError):
            app_module.run_polling(
                settings=settings,
                application=fake_application,
            )

        self.assertEqual(0, fake_application.run_polling_calls)
        self.assertEqual(0, fake_application.run_webhook_calls)

    def test_run_polling_uses_local_polling_and_never_public_webhook(self) -> None:
        app_module = importlib.import_module("admilab.telegram_bot.app")
        fake_application = FakeTelegramApplication()

        app_module.run_polling(
            settings=_settings(),
            application=fake_application,
        )

        self.assertEqual(1, fake_application.run_polling_calls)
        self.assertEqual(0, fake_application.run_webhook_calls)

    def test_configure_logging_keeps_httpx_urls_out_of_info_logs(self) -> None:
        app_module = importlib.import_module("admilab.telegram_bot.app")

        app_module.configure_logging()

        self.assertGreaterEqual(
            logging.getLogger("httpx").getEffectiveLevel(),
            logging.WARNING,
        )


class FakeApplicationBuilder:
    def __init__(self, application: "FakeTelegramApplication") -> None:
        self.application = application
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []
        self.token_value: str | None = None

    @property
    def called_methods(self) -> list[str]:
        return [name for name, _args, _kwargs in self.calls]

    def token(self, value: str) -> "FakeApplicationBuilder":
        self.token_value = value
        self.calls.append(("token", (value,), {}))
        return self

    def build(self) -> "FakeTelegramApplication":
        self.calls.append(("build", (), {}))
        return self.application

    def __getattr__(self, name: str) -> Any:
        def chain_method(*args: Any, **kwargs: Any) -> "FakeApplicationBuilder":
            self.calls.append((name, args, kwargs))
            return self

        return chain_method


class FakeTelegramApplication:
    def __init__(self) -> None:
        self.bot_data: dict[str, Any] = {}
        self.handlers: list[Any] = []
        self.error_handlers: list[Any] = []
        self.run_polling_calls = 0
        self.run_webhook_calls = 0

    def add_handler(self, handler: Any, group: int = 0) -> None:
        self.handlers.append(handler)

    def add_error_handler(self, handler: Any, block: bool = True) -> None:
        self.error_handlers.append(handler)

    def run_polling(self, *args: Any, **kwargs: Any) -> None:
        self.run_polling_calls += 1

    def run_webhook(self, *args: Any, **kwargs: Any) -> None:
        self.run_webhook_calls += 1


class FakeApiClient:
    pass


def _settings(*, telegram_polling: bool = True) -> TelegramBotSettings:
    return TelegramBotSettings(
        telegram_bot_token=VALID_ENV["ADMILAB_TELEGRAM_BOT_TOKEN"],
        api_base_url=VALID_ENV["ADMILAB_API_BASE_URL"],
        api_service_token=VALID_ENV["ADMILAB_API_SERVICE_TOKEN"],
        telegram_polling=telegram_polling,
    )


if __name__ == "__main__":
    unittest.main()
