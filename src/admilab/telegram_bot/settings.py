"""Runtime settings for the AdmiLab Telegram bot."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Mapping

from admilab.telegram_bot.errors import BotConfigurationError


TELEGRAM_BOT_TOKEN_ENV = "ADMILAB_TELEGRAM_BOT_TOKEN"
API_BASE_URL_ENV = "ADMILAB_API_BASE_URL"
API_SERVICE_TOKEN_ENV = "ADMILAB_API_SERVICE_TOKEN"
TELEGRAM_POLLING_ENV = "ADMILAB_TELEGRAM_POLLING"
TELEGRAM_REQUEST_TIMEOUT_SECONDS_ENV = (
    "ADMILAB_TELEGRAM_REQUEST_TIMEOUT_SECONDS"
)
TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS_ENV = (
    "ADMILAB_TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS"
)
DEFAULT_REQUEST_TIMEOUT_SECONDS = 30.0
DEFAULT_MEDIA_WRITE_TIMEOUT_SECONDS = 180.0
DEFAULT_TELEGRAM_POLLING = True


@dataclass(frozen=True)
class TelegramBotSettings:
    """Configuration needed to start the Telegram bot runtime."""

    telegram_bot_token: str
    api_base_url: str
    api_service_token: str
    telegram_polling: bool = DEFAULT_TELEGRAM_POLLING
    request_timeout_seconds: float = DEFAULT_REQUEST_TIMEOUT_SECONDS
    media_write_timeout_seconds: float = DEFAULT_MEDIA_WRITE_TIMEOUT_SECONDS

    def __post_init__(self) -> None:
        normalized_bot_token = _required_value(
            TELEGRAM_BOT_TOKEN_ENV,
            self.telegram_bot_token,
        )
        normalized_base_url = _normalize_api_base_url(self.api_base_url)
        normalized_service_token = _required_value(
            API_SERVICE_TOKEN_ENV,
            self.api_service_token,
        )
        normalized_timeout = _validate_timeout(
            self.request_timeout_seconds,
            TELEGRAM_REQUEST_TIMEOUT_SECONDS_ENV,
        )
        normalized_media_timeout = _validate_timeout(
            self.media_write_timeout_seconds,
            TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS_ENV,
        )

        object.__setattr__(self, "telegram_bot_token", normalized_bot_token)
        object.__setattr__(self, "api_base_url", normalized_base_url)
        object.__setattr__(self, "api_service_token", normalized_service_token)
        object.__setattr__(
            self,
            "request_timeout_seconds",
            normalized_timeout,
        )
        object.__setattr__(
            self,
            "media_write_timeout_seconds",
            normalized_media_timeout,
        )

    def __repr__(self) -> str:
        return (
            "TelegramBotSettings("
            f"telegram_bot_token={_secret_repr(self.telegram_bot_token)}, "
            f"api_base_url={self.api_base_url!r}, "
            f"api_service_token={_secret_repr(self.api_service_token)}, "
            f"telegram_polling={self.telegram_polling!r}, "
            f"request_timeout_seconds={self.request_timeout_seconds!r}, "
            f"media_write_timeout_seconds={self.media_write_timeout_seconds!r}"
            ")"
        )


def load_telegram_bot_settings(
    env: Mapping[str, str] | None = None,
) -> TelegramBotSettings:
    """Load bot settings from environment variables or a provided mapping."""

    source = os.environ if env is None else env
    return TelegramBotSettings(
        telegram_bot_token=source.get(TELEGRAM_BOT_TOKEN_ENV, ""),
        api_base_url=source.get(API_BASE_URL_ENV, ""),
        api_service_token=source.get(API_SERVICE_TOKEN_ENV, ""),
        telegram_polling=_parse_bool(
            source.get(TELEGRAM_POLLING_ENV),
            default=DEFAULT_TELEGRAM_POLLING,
        ),
        request_timeout_seconds=_parse_timeout(
            source.get(TELEGRAM_REQUEST_TIMEOUT_SECONDS_ENV),
            env_name=TELEGRAM_REQUEST_TIMEOUT_SECONDS_ENV,
            default=DEFAULT_REQUEST_TIMEOUT_SECONDS,
        ),
        media_write_timeout_seconds=_parse_timeout(
            source.get(TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS_ENV),
            env_name=TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS_ENV,
            default=DEFAULT_MEDIA_WRITE_TIMEOUT_SECONDS,
        ),
    )


def _required_value(env_name: str, value: str) -> str:
    normalized_value = str(value).strip()
    if not normalized_value:
        raise BotConfigurationError(
            f"Missing required setting: {env_name}",
            code="missing_bot_setting",
        )
    return normalized_value


def _normalize_api_base_url(value: str) -> str:
    base_url = _required_value(API_BASE_URL_ENV, value).rstrip("/")
    if not base_url:
        raise BotConfigurationError(
            f"Missing required setting: {API_BASE_URL_ENV}",
            code="missing_bot_setting",
        )
    return base_url


def _parse_bool(value: str | None, *, default: bool) -> bool:
    if value is None or value.strip() == "":
        return default

    normalized_value = value.strip().lower()
    if normalized_value in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized_value in {"0", "false", "no", "n", "off"}:
        return False

    raise BotConfigurationError(
        f"Invalid boolean setting: {TELEGRAM_POLLING_ENV}",
        code="invalid_bot_setting",
    )


def _parse_timeout(
    value: str | None,
    *,
    env_name: str,
    default: float,
) -> float:
    if value is None or value.strip() == "":
        return default

    try:
        return _validate_timeout(float(value), env_name)
    except ValueError as exc:
        raise BotConfigurationError(
            f"Invalid timeout setting: {env_name}",
            code="invalid_bot_setting",
        ) from exc


def _validate_timeout(value: float, env_name: str) -> float:
    if value <= 0:
        raise BotConfigurationError(
            f"Invalid timeout setting: {env_name}",
            code="invalid_bot_setting",
        )
    return float(value)


def _secret_repr(value: str) -> str:
    return "'<set>'" if value else "'<missing>'"


__all__ = [
    "API_BASE_URL_ENV",
    "API_SERVICE_TOKEN_ENV",
    "DEFAULT_MEDIA_WRITE_TIMEOUT_SECONDS",
    "DEFAULT_REQUEST_TIMEOUT_SECONDS",
    "DEFAULT_TELEGRAM_POLLING",
    "TELEGRAM_BOT_TOKEN_ENV",
    "TELEGRAM_MEDIA_WRITE_TIMEOUT_SECONDS_ENV",
    "TELEGRAM_POLLING_ENV",
    "TELEGRAM_REQUEST_TIMEOUT_SECONDS_ENV",
    "TelegramBotSettings",
    "load_telegram_bot_settings",
]
