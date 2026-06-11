"""Serializable internal models for the AdmiLab Telegram bot."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal


BotCommand = Literal["start", "help", "credits", "cancel", "generate"]
ParsedInputKind = Literal[
    "known_command",
    "unknown_command",
    "academic_code",
    "unrecognized_text",
]
PdfKind = Literal["main", "answer_key"]

SUPPORTED_BOT_COMMANDS: tuple[BotCommand, ...] = (
    "start",
    "help",
    "credits",
    "cancel",
    "generate",
)


@dataclass(frozen=True)
class TelegramUserIdentity:
    """Telegram identity observed by the bot without Telegram SDK coupling."""

    telegram_user_id: int
    chat_id: int
    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None
    language_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "telegram_user_id": self.telegram_user_id,
            "chat_id": self.chat_id,
            "username": self.username,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "language_code": self.language_code,
        }


@dataclass(frozen=True)
class ParsedUserInput:
    """Result of parsing one Telegram message into a bot-level intent."""

    kind: ParsedInputKind
    raw_text: str
    command: BotCommand | str | None = None
    normalized_code: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "raw_text": self.raw_text,
            "command": self.command,
            "normalized_code": self.normalized_code,
        }


@dataclass(frozen=True)
class PreviewCourseSelection:
    """One course block shown in a public code preview."""

    course: str
    topics: list[str] = field(default_factory=list)
    subtopics: list[str] = field(default_factory=list)
    question_count: int | None = None
    selection_mode: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "course": self.course,
            "topics": list(self.topics),
            "subtopics": list(self.subtopics),
            "question_count": self.question_count,
            "selection_mode": self.selection_mode,
        }


@dataclass(frozen=True)
class PreviewSummary:
    """Academic summary returned by the API before spending credits."""

    code: str
    university: str
    exam_type: str | None = None
    profile_name: str | None = None
    question_count: int | None = None
    course_selections: list[PreviewCourseSelection] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "university": self.university,
            "exam_type": self.exam_type,
            "profile_name": self.profile_name,
            "question_count": self.question_count,
            "course_selections": [
                selection.to_dict() for selection in self.course_selections
            ],
            "warnings": list(self.warnings),
        }


@dataclass(frozen=True)
class CreditSummary:
    """Credit balance for an AdmiLab API user."""

    api_user_id: str
    balance: int
    generation_cost: int = 1
    currency_label: str = "AdmiCredito"
    welcome_credits_applied: bool = False

    @property
    def can_generate(self) -> bool:
        return self.balance >= self.generation_cost

    def to_dict(self) -> dict[str, Any]:
        return {
            "api_user_id": self.api_user_id,
            "balance": self.balance,
            "generation_cost": self.generation_cost,
            "currency_label": self.currency_label,
            "welcome_credits_applied": self.welcome_credits_applied,
            "can_generate": self.can_generate,
        }


@dataclass(frozen=True)
class PendingGeneration:
    """State kept after preview and before explicit user confirmation."""

    chat_id: int
    telegram_user_id: int
    api_user_id: str
    normalized_code: str
    preview: PreviewSummary
    credits: CreditSummary
    created_at: str | None = None
    expires_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "chat_id": self.chat_id,
            "telegram_user_id": self.telegram_user_id,
            "api_user_id": self.api_user_id,
            "normalized_code": self.normalized_code,
            "preview": self.preview.to_dict(),
            "credits": self.credits.to_dict(),
            "created_at": self.created_at,
            "expires_at": self.expires_at,
        }


@dataclass(frozen=True)
class DownloadedPdf:
    """PDF file downloaded from the API and ready for Telegram delivery."""

    kind: PdfKind
    filename: str
    content: bytes
    content_type: str = "application/pdf"

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "filename": self.filename,
            "content_size": len(self.content),
            "content_type": self.content_type,
        }


@dataclass(frozen=True)
class GenerationResult:
    """Completed generation plus both PDFs expected by the Telegram flow."""

    generation_id: str
    main_pdf: DownloadedPdf
    answer_key_pdf: DownloadedPdf
    main_pdf_url: str | None = None
    answer_key_pdf_url: str | None = None
    credits_spent: int = 1
    remaining_credits: int | None = None
    generated_at: str | None = None

    @property
    def resolved_main_pdf_url(self) -> str:
        return (
            self.main_pdf_url
            or f"/api/generations/{self.generation_id}/files/main"
        )

    @property
    def resolved_answer_key_pdf_url(self) -> str:
        return (
            self.answer_key_pdf_url
            or f"/api/generations/{self.generation_id}/files/answer-key"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "generation_id": self.generation_id,
            "main_pdf_url": self.resolved_main_pdf_url,
            "answer_key_pdf_url": self.resolved_answer_key_pdf_url,
            "main_pdf": self.main_pdf.to_dict(),
            "answer_key_pdf": self.answer_key_pdf.to_dict(),
            "credits_spent": self.credits_spent,
            "remaining_credits": self.remaining_credits,
            "generated_at": self.generated_at,
        }


@dataclass(frozen=True)
class BotDeliveryResult:
    """Pure delivery payload that an app adapter can send through Telegram."""

    generation: GenerationResult
    in_progress_message: str
    success_message: str

    @property
    def message(self) -> str:
        return self.success_message

    @property
    def documents(self) -> list[DownloadedPdf]:
        return [self.generation.main_pdf, self.generation.answer_key_pdf]

    def to_dict(self) -> dict[str, Any]:
        return {
            "generation": self.generation.to_dict(),
            "documents": [document.to_dict() for document in self.documents],
            "in_progress_message": self.in_progress_message,
            "success_message": self.success_message,
        }
