"""Small parser for Telegram commands and public AD2 academic codes."""

from __future__ import annotations

import re

from admilab.telegram_bot.models import (
    ParsedUserInput,
    SUPPORTED_BOT_COMMANDS,
)


_AD2_CODE_PATTERN = re.compile(r"^AD2-[A-Z0-9.*]+(?:-[A-Z0-9.*]+)*-[A-Z0-9]{4}$")
_COMMAND_PATTERN = re.compile(
    r"^/([A-Za-z][A-Za-z0-9_]*)(?:@[A-Za-z][A-Za-z0-9_]*)?(?:\s+(.+))?$",
    re.DOTALL,
)
_WHITESPACE_PATTERN = re.compile(r"\s+")
_UNSAFE_INPUT_PATTERN = re.compile(
    r"("
    r"https?://|localhost|127\.0\.0\.1|"
    r"(?:^|[\s=])/(?:api|home|tmp|var|etc|data)(?:/|\b)|"
    r"\\|"
    r"\b(?:bank_)?question_ids?\s*=|"
    r"\bq\d{3,}\b"
    r")",
    re.IGNORECASE,
)


def normalize_academic_code(text: str | None) -> str | None:
    """Normalize a full-message AD2 academic code without validating checksum."""

    if text is None:
        return None

    stripped = text.strip()
    if not stripped:
        return None
    if _UNSAFE_INPUT_PATTERN.search(stripped):
        return None

    normalized = stripped.upper()
    if _AD2_CODE_PATTERN.fullmatch(normalized):
        return normalized

    without_spaces = _WHITESPACE_PATTERN.sub("", normalized)
    if without_spaces != normalized and _AD2_CODE_PATTERN.fullmatch(without_spaces):
        return without_spaces

    return None


def parse_user_input(text: str | None) -> ParsedUserInput:
    """Parse one Telegram text message into the bot's small intent model."""

    raw_text = "" if text is None else text
    stripped = raw_text.strip()
    if not stripped:
        return ParsedUserInput(kind="unrecognized_text", raw_text=raw_text)

    if stripped.startswith("/"):
        command_match = _COMMAND_PATTERN.fullmatch(stripped)
        if not command_match:
            command = stripped.split(maxsplit=1)[0].removeprefix("/")
            return ParsedUserInput(
                kind="unknown_command",
                raw_text=raw_text,
                command=command or None,
            )

        command = command_match.group(1).lower()
        argument = command_match.group(2) or ""
        if command in SUPPORTED_BOT_COMMANDS:
            if command == "generate":
                normalized_code = normalize_academic_code(argument)
                if normalized_code is not None:
                    return ParsedUserInput(
                        kind="academic_code",
                        raw_text=raw_text,
                        command=command,
                        normalized_code=normalized_code,
                    )
            return ParsedUserInput(
                kind="known_command",
                raw_text=raw_text,
                command=command,
            )
        return ParsedUserInput(
            kind="unknown_command",
            raw_text=raw_text,
            command=command,
        )

    return ParsedUserInput(kind="unrecognized_text", raw_text=raw_text)
