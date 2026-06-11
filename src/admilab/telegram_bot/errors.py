"""Domain errors for the AdmiLab Telegram bot."""

from __future__ import annotations


class BotDomainError(Exception):
    """Base class for bot errors safe to map into public messages."""

    default_public_message = (
        "No pude completar la accion. Intentalo de nuevo en unos minutos."
    )

    def __init__(
        self,
        message: str | None = None,
        *,
        code: str | None = None,
        public_message: str | None = None,
    ) -> None:
        safe_message = public_message or self.default_public_message
        super().__init__(safe_message)
        self.code = code or self.__class__.__name__
        self.public_message = safe_message
        self._internal_message = message

    def to_dict(self) -> dict[str, str]:
        return {
            "code": self.code,
            "public_message": self.public_message,
        }

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(code={self.code!r})"


class BotConfigurationError(BotDomainError):
    """The bot runtime is missing required local configuration."""

    default_public_message = "El bot no esta configurado para iniciar."


class InvalidUserInputError(BotDomainError):
    """The user sent text that is not a supported command or AD2 code."""

    default_public_message = (
        "No reconozco ese mensaje. Usa /generate <codigo AD2> o /help."
    )


class ApiClientError(BotDomainError):
    """The AdmiLab API could not complete a requested operation."""

    default_public_message = (
        "No pude comunicarme con AdmiLab. Intentalo de nuevo en unos minutos."
    )


class CodePreviewUnavailableError(ApiClientError):
    """The API could not preview the academic AD2 code."""

    default_public_message = (
        "No pude leer ese codigo AD2. Revisa que este completo y vuelve a enviarlo con /generate."
    )


class InsufficientCreditsError(ApiClientError):
    """The user does not have enough credits to generate the exam."""

    default_public_message = (
        "No tienes creditos suficientes para generar este simulacro."
    )


class PendingGenerationError(BotDomainError):
    """The confirmation flow has no usable pending generation state."""

    default_public_message = (
        "No tengo una generacion pendiente. Usa /generate <codigo AD2> otra vez."
    )


class GenerationFailedError(ApiClientError):
    """The API failed while generating the requested PDFs."""

    default_public_message = (
        "No se pudo generar el simulacro. Tu solicitud no se marco como entregada."
    )


class PdfDownloadFailedError(ApiClientError):
    """The generated PDF files could not be downloaded from the API."""

    default_public_message = (
        "El simulacro se genero, pero no pude descargar los PDFs para enviarlos."
    )
