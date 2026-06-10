"""Internal contracts for the AdmiLab Telegram bot."""

from admilab.telegram_bot.errors import (
    ApiClientError,
    BotConfigurationError,
    BotDomainError,
    CodePreviewUnavailableError,
    GenerationFailedError,
    InsufficientCreditsError,
    InvalidUserInputError,
    PdfDownloadFailedError,
    PendingGenerationError,
)
from admilab.telegram_bot.models import (
    BotCommand,
    CreditSummary,
    DownloadedPdf,
    GenerationResult,
    ParsedInputKind,
    ParsedUserInput,
    PendingGeneration,
    PreviewCourseSelection,
    PreviewSummary,
    TelegramUserIdentity,
)

__all__ = [
    "ApiClientError",
    "BotCommand",
    "BotConfigurationError",
    "BotDomainError",
    "CodePreviewUnavailableError",
    "CreditSummary",
    "DownloadedPdf",
    "GenerationFailedError",
    "GenerationResult",
    "InsufficientCreditsError",
    "InvalidUserInputError",
    "ParsedInputKind",
    "ParsedUserInput",
    "PdfDownloadFailedError",
    "PendingGeneration",
    "PendingGenerationError",
    "PreviewCourseSelection",
    "PreviewSummary",
    "TelegramUserIdentity",
]
