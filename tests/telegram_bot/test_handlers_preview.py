from __future__ import annotations

import unittest
from typing import Any

from admilab.telegram_bot.models import (
    CreditSummary,
    PreviewCourseSelection,
    PreviewSummary,
    TelegramUserIdentity,
)


VALID_AD2_CODE = "AD2-UM-V01.01-A*-GR02.03-TE04.07-HJKM"


class TelegramBotPreviewHandlersTests(unittest.TestCase):
    def test_valid_ad2_code_calls_preview(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store={})

        _handle_preview(handlers, _identity(), VALID_AD2_CODE)

        self.assertIn(("preview_code", VALID_AD2_CODE), api_client.calls)

    def test_plain_text_and_bare_ad2_do_not_call_preview(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        for text in ["hola", "ok", VALID_AD2_CODE]:
            with self.subTest(text=text):
                api_client = FakeApiClient()
                handlers = TelegramBotHandlers(api_client, pending_store={})

                message = handlers.handle_text(_identity(), text)

                self.assertEqual([], api_client.calls)
                self.assertIn("comandos", _normalized(message))
                self.assertIn("/generate", message)

    def test_preview_shows_university(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient(preview=_preview(university="UNI"))
        handlers = TelegramBotHandlers(api_client, pending_store={})

        message = _handle_preview(handlers, _identity(), VALID_AD2_CODE)

        self.assertIn("Universidad", message)
        self.assertIn("UNI", message)

    def test_preview_shows_exam_or_profile(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient(
            preview=_preview(exam_type="admision", profile_name="Matematica UNI"),
        )
        handlers = TelegramBotHandlers(api_client, pending_store={})

        message = _handle_preview(handlers, _identity(), VALID_AD2_CODE)

        self.assertRegex(message, r"(Examen|Perfil)")
        self.assertIn("Matematica UNI", message)

    def test_preview_shows_courses_and_academic_selection(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient(
            preview=_preview(
                course_selections=[
                    PreviewCourseSelection(
                        course="algebra",
                        selection_mode="topic_range",
                        question_count=12,
                        topics=["Ecuaciones", "Funciones"],
                        subtopics=["Lineales"],
                    ),
                    PreviewCourseSelection(
                        course="geometria",
                        selection_mode="all_topics",
                        question_count=8,
                        topics=["Triangulos"],
                    ),
                ]
            )
        )
        handlers = TelegramBotHandlers(api_client, pending_store={})

        message = _handle_preview(handlers, _identity(), VALID_AD2_CODE)
        normalized = _normalized(message)

        self.assertIn("seleccion academica", normalized)
        self.assertIn("algebra", normalized)
        self.assertIn("geometria", normalized)
        self.assertIn("ecuaciones", normalized)
        self.assertIn("lineales", normalized)

    def test_preview_shows_warnings_returned_by_api(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient(
            preview=_preview(
                warnings=[
                    "La taxonomia cambio desde que se creo el codigo.",
                    "Algunos temas requieren revision.",
                ]
            )
        )
        handlers = TelegramBotHandlers(api_client, pending_store={})

        message = _handle_preview(handlers, _identity(), VALID_AD2_CODE)
        normalized = _normalized(message)

        self.assertRegex(normalized, r"\b(aviso|warning|advertencia)")
        self.assertIn("taxonomia cambio", normalized)
        self.assertIn("requieren revision", normalized)

    def test_after_preview_creates_or_recovers_telegram_user(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        identity = _identity()
        api_client = FakeApiClient(user={"id": 42, "provider": "telegram"})
        handlers = TelegramBotHandlers(api_client, pending_store={})

        _handle_preview(handlers, identity, VALID_AD2_CODE)

        self.assertEqual(
            [
                ("preview_code", VALID_AD2_CODE),
                ("create_or_get_telegram_user", identity),
                ("get_credits", 42),
            ],
            api_client.calls,
        )

    def test_after_preview_gets_credits(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient(
            user={"id": "tg-123", "provider": "telegram"},
            credits=CreditSummary(api_user_id="tg-123", balance=7),
        )
        handlers = TelegramBotHandlers(api_client, pending_store={})

        _handle_preview(handlers, _identity(), VALID_AD2_CODE)

        self.assertIn(("get_credits", "tg-123"), api_client.calls)

    def test_sufficient_credits_shows_confirmation_and_keeps_pending_state(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        identity = _identity()
        pending_store: dict[int, Any] = {}
        api_client = FakeApiClient(
            credits=CreditSummary(api_user_id="42", balance=2, generation_cost=1),
        )
        handlers = TelegramBotHandlers(api_client, pending_store=pending_store)

        message = _handle_preview(handlers, identity, VALID_AD2_CODE)
        normalized = _normalized(message)

        self.assertRegex(normalized, r"\b(confirm|generar)\w*")
        self.assertIn(identity.chat_id, pending_store)

    def test_insufficient_credits_does_not_show_generation_available(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        identity = _identity()
        pending_store: dict[int, Any] = {}
        api_client = FakeApiClient(
            credits=CreditSummary(api_user_id="42", balance=0, generation_cost=1),
        )
        handlers = TelegramBotHandlers(api_client, pending_store=pending_store)

        message = _handle_preview(handlers, identity, VALID_AD2_CODE)
        normalized = _normalized(message)

        self.assertIn("no tienes creditos suficientes", normalized)
        self.assertNotRegex(normalized, r"\bconfirma\b")
        self.assertNotIn("listo para generar", normalized)
        self.assertNotIn(identity.chat_id, pending_store)

    def test_preview_does_not_call_generation(self) -> None:
        from admilab.telegram_bot.handlers import TelegramBotHandlers

        api_client = FakeApiClient()
        handlers = TelegramBotHandlers(api_client, pending_store={})

        _handle_preview(handlers, _identity(), VALID_AD2_CODE)

        self.assertNotIn("generate_from_code", [call[0] for call in api_client.calls])


class FakeApiClient:
    def __init__(
        self,
        *,
        preview: PreviewSummary | None = None,
        user: dict[str, Any] | None = None,
        credits: CreditSummary | None = None,
    ) -> None:
        self.preview = preview or _preview()
        self.user = user or {"id": 42, "provider": "telegram"}
        self.credits = credits or CreditSummary(api_user_id=str(self.user["id"]), balance=7)
        self.calls: list[tuple[str, Any]] = []

    def preview_code(self, code: str) -> PreviewSummary:
        self.calls.append(("preview_code", code))
        return self.preview

    def create_or_get_telegram_user(self, identity: TelegramUserIdentity) -> dict[str, Any]:
        self.calls.append(("create_or_get_telegram_user", identity))
        return self.user

    def get_credits(self, user_id: int | str) -> CreditSummary:
        self.calls.append(("get_credits", user_id))
        return self.credits

    def generate_from_code(self, *_args: Any, **_kwargs: Any) -> None:
        self.calls.append(("generate_from_code", None))
        raise AssertionError("preview handlers must not generate PDFs")


def _handle_preview(
    handlers: Any,
    identity: TelegramUserIdentity,
    code: str,
) -> str:
    if hasattr(handlers, "handle_text"):
        return handlers.handle_text(identity, f"/generate {code}")
    if hasattr(handlers, "handle_academic_code"):
        return handlers.handle_academic_code(identity, code)
    raise AssertionError(
        "TelegramBotHandlers must expose handle_text(identity, text) "
        "or handle_academic_code(identity, code) for preview."
    )


def _preview(
    *,
    university: str = "UNI",
    exam_type: str = "admision",
    profile_name: str = "Matematica",
    question_count: int = 40,
    course_selections: list[PreviewCourseSelection] | None = None,
    warnings: list[str] | None = None,
) -> PreviewSummary:
    return PreviewSummary(
        code=VALID_AD2_CODE,
        university=university,
        exam_type=exam_type,
        profile_name=profile_name,
        question_count=question_count,
        course_selections=course_selections
        if course_selections is not None
        else [
            PreviewCourseSelection(
                course="algebra",
                selection_mode="topic_range",
                question_count=10,
                topics=["Ecuaciones"],
            )
        ],
        warnings=warnings or [],
    )


def _identity(
    *,
    telegram_user_id: int = 123456789,
    chat_id: int = 987654321,
) -> TelegramUserIdentity:
    return TelegramUserIdentity(
        telegram_user_id=telegram_user_id,
        chat_id=chat_id,
        username="postulante_uni",
        first_name="Ana",
        last_name="Quispe",
        language_code="es",
    )


def _normalized(message: str) -> str:
    replacements = str.maketrans({"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u"})
    return message.lower().translate(replacements)


if __name__ == "__main__":
    unittest.main()
