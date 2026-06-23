"""Editable content loaders for public exam PDFs."""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from .models import ExamMessage


PDF_COVER_MESSAGE_FILENAME = "pdf_cover_message.md"
PDF_MOTIVATIONAL_PHRASES_FILENAME = "pdf_motivational_phrases.yaml"
DEFAULT_PDF_CONTENT_DIR = Path("content")
FALLBACK_COVER_MESSAGE = (
    "AdmiLab genera simulacros imprimibles para practicar por temas con un "
    "banco revisado de preguntas."
)


@dataclass(frozen=True)
class PdfCoverMessageContent:
    """Cover message content ready for the public PDF cover."""

    message: str
    warnings: list[ExamMessage] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "message": self.message,
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


@dataclass(frozen=True)
class PdfMotivationalPhrasesContent:
    """Motivational phrases loaded from editable content."""

    phrases: list[str]
    warnings: list[ExamMessage] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "phrases": self.phrases,
            "warnings": [warning.to_dict() for warning in self.warnings],
        }


@dataclass(frozen=True)
class PdfSelectedMotivationalPhrase:
    """One reproducibly selected motivational phrase."""

    phrase: str | None

    def to_dict(self) -> dict[str, Any]:
        return {"phrase": self.phrase}


def load_pdf_cover_message(
    *,
    content_dir: str | Path = DEFAULT_PDF_CONTENT_DIR,
) -> PdfCoverMessageContent:
    """Load the editable cover message, falling back to a sober default."""

    path = Path(content_dir) / PDF_COVER_MESSAGE_FILENAME
    if not path.exists():
        return PdfCoverMessageContent(
            message=FALLBACK_COVER_MESSAGE,
            warnings=[
                _warning(
                    "pdf_cover_message_missing",
                    "No se encontro el mensaje editable de portada del PDF.",
                    field=str(path),
                )
            ],
        )

    message = path.read_text(encoding="utf-8").strip()
    if not message:
        return PdfCoverMessageContent(
            message=FALLBACK_COVER_MESSAGE,
            warnings=[
                _warning(
                    "pdf_cover_message_empty",
                    "El mensaje editable de portada del PDF esta vacio.",
                    field=str(path),
                )
            ],
        )

    return PdfCoverMessageContent(message=message)


def load_pdf_motivational_phrases(
    *,
    content_dir: str | Path = DEFAULT_PDF_CONTENT_DIR,
) -> PdfMotivationalPhrasesContent:
    """Load valid motivational phrases from the editable YAML file."""

    path = Path(content_dir) / PDF_MOTIVATIONAL_PHRASES_FILENAME
    warnings: list[ExamMessage] = []
    if not path.exists():
        return PdfMotivationalPhrasesContent(
            phrases=[],
            warnings=[
                _warning(
                    "pdf_motivational_phrases_missing",
                    "No se encontro el archivo de frases motivacionales del PDF.",
                    field=str(path),
                )
            ],
        )

    try:
        payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError:
        payload = {}
        warnings.append(
            _warning(
                "pdf_motivational_phrase_invalid",
                "El archivo de frases motivacionales no tiene YAML valido.",
                field=str(path),
            )
        )

    raw_phrases = payload.get("phrases") if isinstance(payload, dict) else None
    if raw_phrases is None:
        raw_phrases = []

    phrases: list[str] = []
    invalid_count = 0
    if isinstance(raw_phrases, list):
        for item in raw_phrases:
            if isinstance(item, str) and item.strip():
                phrases.append(item.strip())
            else:
                invalid_count += 1
    else:
        invalid_count += 1

    if invalid_count:
        warnings.append(
            _warning(
                "pdf_motivational_phrase_invalid",
                "Se ignoraron frases motivacionales vacias o invalidas.",
                field=str(path),
            )
        )

    return PdfMotivationalPhrasesContent(phrases=phrases, warnings=warnings)


def select_motivational_phrase(
    phrases: list[str],
    *,
    generation_id: str,
    random_seed: int | None = None,
) -> PdfSelectedMotivationalPhrase:
    """Select one phrase reproducibly from a generation id or explicit seed."""

    valid_phrases = [
        phrase.strip()
        for phrase in phrases
        if isinstance(phrase, str) and phrase.strip()
    ]
    if not valid_phrases:
        return PdfSelectedMotivationalPhrase(phrase=None)

    seed = random_seed if random_seed is not None else _stable_seed(generation_id)
    selected = random.Random(seed).choice(valid_phrases)
    return PdfSelectedMotivationalPhrase(phrase=selected)


def _stable_seed(value: str) -> int:
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()
    return int(digest[:16], 16)


def _warning(code: str, message: str, *, field: str | None = None) -> ExamMessage:
    return ExamMessage(
        severity="warning",
        code=code,
        message=message,
        field=field,
    )
