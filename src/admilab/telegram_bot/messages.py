"""Pure public message builders for the AdmiLab Telegram bot."""

from __future__ import annotations

import re
from collections.abc import Iterable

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
    CreditSummary,
    GenerationResult,
    PendingGeneration,
    PreviewCourseSelection,
    PreviewSummary,
)


_UNSAFE_PUBLIC_TEXT_PATTERN = re.compile(
    r"("
    r"traceback|exception|stack trace|"
    r"raw response|"
    r"token|authorization|bearer|secret|password|"
    r"/home/|/tmp/|\\|"
    r"https?://|127\.0\.0\.1|localhost|"
    r"\.py\b|\.db\b|\.sqlite\b|"
    r"headers?|raw response"
    r")",
    re.IGNORECASE,
)
_QUESTION_DETAIL_PATTERN = re.compile(
    r"("
    r"\bpregunta\s+\d+\b|"
    r"\bquestion[_ -]?id\b|"
    r"\bquestions?\b|"
    r"\banswer\b|"
    r"\bresolver\b|"
    r"\benunciado\b|"
    r"\bstatement\b|"
    r"\bsolution\b|"
    r"\buni-\d{4}-[a-z]-\d+\b"
    r")",
    re.IGNORECASE,
)


def build_start_message() -> str:
    """Build the public `/start` response."""

    return "\n".join(
        [
            "Hola, soy AdmiLab.",
            "",
            "Aqui puedes pedir un simulacro PDF personalizado por temas para tu preparacion.",
            "Usa /generate seguido de tu codigo academico AD2 y te mostrare un resumen antes de generar.",
            "Ejemplo: /generate AD2-UC-V01.01-F*-Q*-E3BQ",
            "",
            "Importante: el codigo AD2 no es cupon ni pago. Solo guarda tu seleccion academica.",
            "La generacion confirmada usa creditos.",
        ]
    )


def build_help_message() -> str:
    """Build the public `/help` response."""

    return "\n".join(
        [
            "Como usar AdmiLab:",
            "Pensado para apoyar tu preparacion de admision con practica en PDF.",
            "1. Genera tu codigo AD2 en la landing.",
            "2. Envia /generate seguido del codigo AD2.",
            "3. Revisa el resumen del simulacro PDF.",
            "4. Confirma solo si quieres generarlo.",
            "5. Recibe el PDF principal y el PDF de claves.",
            "",
            "Comandos:",
            "/start - empezar de nuevo",
            "/generate <codigo AD2> - revisar y generar un simulacro",
            "/credits - ver tus creditos",
            "/cancel - cancelar una confirmacion pendiente",
            "/help - ver esta ayuda",
            "",
            "El codigo AD2 no es cupon. Telegram solo se usa para pedir y recibir PDFs, no para resolver un quiz en linea.",
        ]
    )


def build_credits_message(credits: CreditSummary) -> str:
    """Build the public credit balance response."""

    lines = [
        f"Tienes {_format_credit_amount(credits.balance, credits.currency_label)} disponibles.",
        f"Una generacion exitosa usa {_format_credit_amount(credits.generation_cost, credits.currency_label)}.",
    ]
    if credits.welcome_credits_applied:
        lines.append("Ya se aplicaron los creditos de bienvenida disponibles para este usuario.")
    lines.append("Usa /generate <codigo AD2> cuando quieras preparar tu simulacro PDF.")
    return "\n".join(lines)


def build_invalid_code_message() -> str:
    """Build the response for text that is not a usable AD2 code."""

    return (
        "No pude reconocer ese codigo AD2. Revisalo y envialo como /generate <codigo AD2>. "
        "Recuerda que el codigo no es cupon ni pago."
    )


def build_commands_only_message() -> str:
    """Build the response for ordinary chat text outside bot commands."""

    return (
        "Por ahora solo puedo responder a comandos. "
        "Usa /generate <codigo AD2> para preparar un simulacro, /credits para ver "
        "tu saldo o /help para ver la guia."
    )


def build_generate_usage_message() -> str:
    """Build the response for `/generate` without a valid AD2 code."""

    return (
        "Para generar un simulacro, envia /generate seguido de tu codigo AD2. "
        "Ejemplo: /generate AD2-UC-V01.01-F*-Q*-E3BQ"
    )


def build_preview_summary_message(
    preview: PreviewSummary,
    credits: CreditSummary | None = None,
) -> str:
    """Build the academic preview plus credit decision summary."""

    lines = [
        "Resumen del simulacro PDF:",
        f"Codigo: {_safe_public_text(preview.code)}",
        f"Universidad: {_safe_public_text(preview.university)}",
    ]
    if preview.exam_type:
        lines.append(f"Examen: {_safe_public_text(preview.exam_type)}")
    if preview.profile_name:
        lines.append(f"Perfil: {_safe_public_text(preview.profile_name)}")
    if preview.question_count is not None:
        lines.append(f"Preguntas: {preview.question_count}")

    course_lines = _format_course_selections(preview.course_selections)
    if course_lines:
        lines.extend(["", "Seleccion academica:", *course_lines])

    warning_lines = _format_warnings(preview.warnings)
    if warning_lines:
        lines.extend(["", "Avisos:", *warning_lines])

    if credits is not None:
        lines.extend(
            [
                "",
                f"Saldo: {_format_credit_amount(credits.balance, credits.currency_label)}.",
                "Generar este simulacro usa "
                f"{_format_credit_amount(credits.generation_cost, credits.currency_label)}.",
            ]
        )
        if credits.can_generate:
            lines.append("Si todo esta correcto, confirma para generar tus PDFs.")
        else:
            lines.append("No tienes creditos suficientes para generar este simulacro.")
    return "\n".join(lines)


def build_insufficient_credits_message(credits: CreditSummary) -> str:
    """Build the insufficient-credit decision message."""

    return "\n".join(
        [
            "No tienes creditos suficientes para generar este simulacro.",
            f"Saldo actual: {_format_credit_amount(credits.balance, credits.currency_label)}.",
            f"Costo de generacion: {_format_credit_amount(credits.generation_cost, credits.currency_label)}.",
            "No se genero ningun PDF ni se consumo credito.",
        ]
    )


def build_confirmation_message(
    preview: PreviewSummary,
    credits: CreditSummary,
) -> str:
    """Build the final confirmation prompt before generation."""

    lines = [
        "Listo para generar tu simulacro PDF para tu practica de admision.",
        f"Codigo: {_safe_public_text(preview.code)}",
    ]
    if preview.university:
        lines.append(f"Universidad: {_safe_public_text(preview.university)}")
    if preview.question_count is not None:
        lines.append(f"Preguntas: {preview.question_count}")
    lines.extend(
        [
            f"Al confirmar se usa {_format_credit_amount(credits.generation_cost, credits.currency_label)}.",
            "Confirma solo si quieres generar el PDF principal y el PDF de claves.",
        ]
    )
    return "\n".join(lines)


def build_generation_in_progress_message() -> str:
    """Build the message shown after explicit confirmation."""

    return (
        "Estoy generando tu simulacro PDF y la clave de respuestas. "
        "Esto puede tomar unos momentos."
    )


def build_delivery_success_message(result: GenerationResult) -> str:
    """Build the success message after both PDFs were delivered."""

    lines = [
        "Listo, ya envie tu simulacro PDF y el PDF de claves.",
        f"Generacion: {_safe_public_text(result.generation_id)}",
    ]
    if result.remaining_credits is not None:
        lines.append(f"Creditos restantes: {result.remaining_credits}.")
    lines.append("Buen estudio: revisa primero el simulacro y usa la clave al final.")
    return "\n".join(lines)


def build_api_error_message(
    error: BotDomainError | str,
    credits: CreditSummary | None = None,
) -> str:
    """Map a domain/API error into a safe public message."""

    if isinstance(error, str):
        return "No pude comunicarme con AdmiLab. Intenta de nuevo en unos minutos."

    error_code = _error_code(error)
    if error_code == "api_timeout":
        return (
            "No pude comunicarme con AdmiLab porque esta demorando mas de lo esperado. "
            "Intentalo de nuevo en unos minutos."
        )

    if isinstance(error, InsufficientCreditsError):
        if credits is not None:
            return build_insufficient_credits_message(credits)
        return (
            "No tienes creditos suficientes para generar este simulacro. "
            "No se genero ningun PDF ni se consumo credito."
        )

    if isinstance(error, CodePreviewUnavailableError):
        if error_code in {"invalid_public_code", "api_not_found"}:
            return build_invalid_code_message()
        return (
            "No pude obtener el resumen de ese codigo AD2. Revisa que este completo y vuelve a enviarlo con /generate. "
            "No se genero ningun PDF ni se consumo credito."
        )

    if isinstance(error, GenerationFailedError):
        return (
            "No se pudo generar el simulacro en este momento. "
            "Intentalo de nuevo mas tarde. No se envio ningun PDF ni lo marco como entregado."
        )

    if isinstance(error, PdfDownloadFailedError):
        return (
            "El simulacro se genero, pero tuve un problema al preparar los PDFs para enviarlos. "
            "Intentalo de nuevo mas tarde; no muestro detalles internos del error."
        )

    if isinstance(error, PendingGenerationError):
        return "No tengo una generacion pendiente. Usa /generate <codigo AD2> otra vez para ver el resumen."

    if isinstance(error, InvalidUserInputError):
        return build_invalid_code_message()

    if isinstance(error, BotConfigurationError):
        return "AdmiLab no esta listo para atender esta solicitud. Intentalo mas tarde."

    if isinstance(error, ApiClientError):
        if error_code == "telegram_user_unavailable":
            return (
                "No pude validar tu usuario de Telegram en AdmiLab. "
                "Intentalo de nuevo en unos minutos."
            )
        if error_code == "credits_unavailable":
            return (
                "No pude revisar tus creditos en este momento. "
                "No se genero ningun PDF ni se consumo credito."
            )
        return "No pude comunicarme con AdmiLab. Intentalo de nuevo en unos minutos."

    return _safe_public_text(error.public_message)


def start_message() -> str:
    """Compatibility wrapper for the public start message."""

    return build_start_message()


def help_message() -> str:
    """Compatibility wrapper for the public help message."""

    return build_help_message()


def credits_message(credits: CreditSummary) -> str:
    """Compatibility wrapper for the public credit balance message."""

    return build_credits_message(credits)


def invalid_code_message() -> str:
    """Compatibility wrapper for invalid AD2-code text."""

    return build_invalid_code_message()


def commands_only_message() -> str:
    """Compatibility wrapper for ordinary chat text."""

    return build_commands_only_message()


def generate_usage_message() -> str:
    """Compatibility wrapper for `/generate` usage text."""

    return build_generate_usage_message()


def preview_summary_message(
    preview: PreviewSummary,
    credits: CreditSummary | None = None,
) -> str:
    """Compatibility wrapper for the public preview summary."""

    return build_preview_summary_message(preview, credits)


def insufficient_credits_message(credits: CreditSummary) -> str:
    """Compatibility wrapper for insufficient-credit text."""

    return build_insufficient_credits_message(credits)


def confirmation_message(pending: PendingGeneration) -> str:
    """Build the public confirmation prompt from pending state."""

    return build_confirmation_message(pending.preview, pending.credits)


def generation_in_progress_message() -> str:
    """Compatibility wrapper for the in-progress message."""

    return build_generation_in_progress_message()


def delivery_success_message(result: GenerationResult) -> str:
    """Compatibility wrapper for the successful-delivery message."""

    return build_delivery_success_message(result)


def api_error_message(
    error: BotDomainError | str,
    credits: CreditSummary | None = None,
) -> str:
    """Compatibility wrapper for public domain/API error text."""

    return build_api_error_message(error, credits)


def _format_course_selections(
    course_selections: Iterable[PreviewCourseSelection],
) -> list[str]:
    lines: list[str] = []
    for selection in course_selections:
        parts = [_safe_public_text(selection.course)]
        details: list[str] = []
        if selection.question_count is not None:
            details.append(f"{selection.question_count} preguntas")
        if selection.selection_mode:
            details.append(_safe_public_text(selection.selection_mode))
        if selection.topics:
            details.append("temas: " + ", ".join(_safe_public_text(item) for item in selection.topics))
        if selection.subtopics:
            details.append(
                "subtemas: " + ", ".join(_safe_public_text(item) for item in selection.subtopics)
            )
        if details:
            parts.append(" - " + "; ".join(details))
        lines.append("- " + "".join(parts))
    return lines


def _format_warnings(warnings: Iterable[str]) -> list[str]:
    safe_warnings: list[str] = []
    for warning in warnings:
        safe_warning = _safe_public_text(warning)
        if safe_warning and safe_warning not in safe_warnings:
            safe_warnings.append(safe_warning)
        if len(safe_warnings) >= 4:
            break
    return [f"- {warning}" for warning in safe_warnings]


def _format_credit_amount(amount: int, currency_label: str) -> str:
    label = _safe_public_text(currency_label) or "AdmiCredito"
    if amount == 1:
        return f"1 {label}"
    return f"{amount} {label}s"


def _safe_public_text(value: object) -> str:
    text = str(value).strip()
    text = re.sub(r"\s+", " ", text)
    if not text:
        return ""
    if _UNSAFE_PUBLIC_TEXT_PATTERN.search(text) or _QUESTION_DETAIL_PATTERN.search(text):
        return "detalle no disponible"
    return text[:240]


def _error_code(error: BotDomainError) -> str:
    return str(getattr(error, "code", "") or "").strip()


__all__ = [
    "build_api_error_message",
    "build_confirmation_message",
    "build_commands_only_message",
    "build_credits_message",
    "build_delivery_success_message",
    "build_generate_usage_message",
    "build_generation_in_progress_message",
    "build_help_message",
    "build_insufficient_credits_message",
    "build_invalid_code_message",
    "build_preview_summary_message",
    "build_start_message",
    "api_error_message",
    "confirmation_message",
    "commands_only_message",
    "credits_message",
    "delivery_success_message",
    "generate_usage_message",
    "generation_in_progress_message",
    "help_message",
    "insufficient_credits_message",
    "invalid_code_message",
    "preview_summary_message",
    "start_message",
]
