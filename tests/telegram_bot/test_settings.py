from __future__ import annotations

import unittest


VALID_ENV = {
    "ADMILAB_TELEGRAM_BOT_TOKEN": "123456789:telegram-secret-token",
    "ADMILAB_API_BASE_URL": "http://127.0.0.1:8016/",
    "ADMILAB_API_SERVICE_TOKEN": "service-token-for-api",
}


class TelegramBotSettingsTests(unittest.TestCase):
    def test_settings_read_telegram_bot_token_from_env_mapping(self) -> None:
        from admilab.telegram_bot.settings import load_telegram_bot_settings

        settings = load_telegram_bot_settings(dict(VALID_ENV))

        self.assertEqual(
            "123456789:telegram-secret-token",
            settings.telegram_bot_token,
        )

    def test_settings_read_api_base_url_from_env_mapping(self) -> None:
        from admilab.telegram_bot.settings import load_telegram_bot_settings

        settings = load_telegram_bot_settings(dict(VALID_ENV))

        self.assertEqual("http://127.0.0.1:8016", settings.api_base_url)

    def test_settings_read_api_service_token_from_env_mapping(self) -> None:
        from admilab.telegram_bot.settings import load_telegram_bot_settings

        settings = load_telegram_bot_settings(dict(VALID_ENV))

        self.assertEqual("service-token-for-api", settings.api_service_token)

    def test_missing_telegram_token_fails_runtime_validation(self) -> None:
        from admilab.telegram_bot.errors import BotConfigurationError

        env = dict(VALID_ENV)
        env.pop("ADMILAB_TELEGRAM_BOT_TOKEN")

        _assert_runtime_configuration_fails(self, env, BotConfigurationError)

    def test_missing_api_service_token_fails_client_runtime_validation(self) -> None:
        from admilab.telegram_bot.errors import BotConfigurationError

        env = dict(VALID_ENV)
        env.pop("ADMILAB_API_SERVICE_TOKEN")

        _assert_runtime_configuration_fails(self, env, BotConfigurationError)

    def test_settings_repr_and_str_do_not_print_complete_tokens(self) -> None:
        from admilab.telegram_bot.settings import load_telegram_bot_settings

        settings = load_telegram_bot_settings(dict(VALID_ENV))
        visible_text = f"{settings!r}\n{settings}"

        self.assertNotIn("123456789:telegram-secret-token", visible_text)
        self.assertNotIn("service-token-for-api", visible_text)
        self.assertIn("telegram_bot_token=", visible_text)
        self.assertIn("api_service_token=", visible_text)

    def test_request_timeout_has_reasonable_default(self) -> None:
        from admilab.telegram_bot.settings import load_telegram_bot_settings

        settings = load_telegram_bot_settings(dict(VALID_ENV))

        self.assertGreaterEqual(settings.request_timeout_seconds, 5)
        self.assertLessEqual(settings.request_timeout_seconds, 60)

    def test_media_write_timeout_has_pdf_friendly_default(self) -> None:
        from admilab.telegram_bot.settings import load_telegram_bot_settings

        settings = load_telegram_bot_settings(dict(VALID_ENV))

        self.assertGreaterEqual(settings.media_write_timeout_seconds, 120)

    def test_media_write_timeout_can_be_configured_from_env(self) -> None:
        from admilab.telegram_bot.settings import load_telegram_bot_settings

        env = dict(VALID_ENV)
        env["ADMILAB_TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS"] = "240"

        settings = load_telegram_bot_settings(env)

        self.assertEqual(240.0, settings.media_write_timeout_seconds)

    def test_api_base_url_is_normalized_without_trailing_slash(self) -> None:
        from admilab.telegram_bot.settings import load_telegram_bot_settings

        env = dict(VALID_ENV)
        env["ADMILAB_API_BASE_URL"] = "https://admilab.example/api///"

        settings = load_telegram_bot_settings(env)

        self.assertEqual("https://admilab.example/api", settings.api_base_url)


def _assert_runtime_configuration_fails(
    test_case: unittest.TestCase,
    env: dict[str, str],
    expected_error: type[Exception],
) -> None:
    from admilab.telegram_bot.settings import load_telegram_bot_settings

    try:
        settings = load_telegram_bot_settings(env)
    except expected_error:
        return

    validate_runtime = getattr(settings, "validate_runtime", None)
    test_case.assertIsNotNone(
        validate_runtime,
        "settings without required tokens must fail while loading "
        "or expose validate_runtime() for real runtime startup checks",
    )
    with test_case.assertRaises(expected_error):
        validate_runtime()


if __name__ == "__main__":
    unittest.main()
