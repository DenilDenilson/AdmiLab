from __future__ import annotations

import dataclasses
import unittest
from typing import Any
from urllib.parse import unquote, urlparse


SERVICE_TOKEN = "service-token-for-api"
VALID_CODE = "AD2-UM-V01.01-A*-GR02.03-TE04.07-HJKM"
API_BASE_URL = "https://api.admilab.test/"


class AdmiLabApiClientTests(unittest.TestCase):
    def test_preview_code_gets_public_code_preview(self) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient
        from admilab.telegram_bot.models import PreviewSummary

        transport = FakeTransport(
            {
                ("GET", f"/api/codes/{VALID_CODE}/preview"): FakeResponse(
                    200,
                    json_data=_preview_payload(),
                ),
            }
        )
        client = AdmiLabApiClient(_settings(), transport=transport)

        preview = client.preview_code(VALID_CODE)

        self.assertIsInstance(preview, PreviewSummary)
        self.assertEqual(VALID_CODE, preview.code)
        self.assertEqual("UNI", preview.university)
        self.assertEqual("Matematica", preview.profile_name)
        self.assertEqual(40, preview.question_count)
        self.assertEqual(
            ["algebra", "geometria"],
            [c.course.lower() for c in preview.course_selections],
        )
        self.assertEqual(["Ecuaciones"], preview.course_selections[0].topics)
        self.assertEqual(["Revisar taxonomia"], preview.warnings)
        _assert_last_call(
            self,
            transport,
            method="GET",
            path=f"/api/codes/{VALID_CODE}/preview",
            timeout=12.5,
        )

    def test_preview_code_maps_misspelled_ad2_reported_by_api(self) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient
        from admilab.telegram_bot.errors import CodePreviewUnavailableError

        transport = FakeTransport(
            {
                ("GET", "/api/codes/AD2-MAL-ESCRITO/preview"): FakeResponse(
                    400,
                    json_data={
                        "detail": {
                            "code": "invalid_public_code",
                            "message": "codigo AD2 invalido",
                        }
                    },
                ),
            }
        )
        client = AdmiLabApiClient(_settings(), transport=transport)

        with self.assertRaises(CodePreviewUnavailableError) as raised:
            client.preview_code("AD2-MAL-ESCRITO")

        self.assertTrue(raised.exception.code)
        self.assertIn("AD2", raised.exception.public_message)

    def test_create_or_get_telegram_user_posts_provider_telegram(self) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient
        from admilab.telegram_bot.models import TelegramUserIdentity

        transport = FakeTransport(
            {
                ("POST", "/api/users"): FakeResponse(
                    200,
                    json_data={
                        "user": {
                            "id": 42,
                            "provider": "telegram",
                            "provider_user_id": "123456789",
                            "display_name": "Ana",
                            "credits": 7,
                        }
                    },
                ),
            }
        )
        client = AdmiLabApiClient(_settings(), transport=transport)

        user = client.create_or_get_telegram_user(
            TelegramUserIdentity(
                telegram_user_id=123456789,
                chat_id=987654321,
                username="postulante_uni",
                first_name="Ana",
                last_name="Quispe",
            )
        )

        self.assertEqual(42, _as_dict(user)["id"])
        self.assertEqual("telegram", _as_dict(user)["provider"])
        _assert_last_call(
            self,
            transport,
            method="POST",
            path="/api/users",
            token=SERVICE_TOKEN,
            json_payload={
                "provider": "telegram",
                "provider_user_id": "123456789",
                "display_name": "Ana Quispe",
            },
        )

    def test_get_credits_gets_user_balance(self) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient
        from admilab.telegram_bot.models import CreditSummary

        transport = FakeTransport(
            {
                ("GET", "/api/users/42/credits"): FakeResponse(
                    200,
                    json_data={"user_id": 42, "balance": 7},
                ),
            }
        )
        client = AdmiLabApiClient(_settings(), transport=transport)

        credits = client.get_credits(42)

        self.assertIsInstance(credits, CreditSummary)
        self.assertEqual("42", credits.api_user_id)
        self.assertEqual(7, credits.balance)
        self.assertEqual(1, credits.generation_cost)
        self.assertTrue(credits.can_generate)
        _assert_last_call(
            self,
            transport,
            method="GET",
            path="/api/users/42/credits",
            token=SERVICE_TOKEN,
        )

    def test_zero_balance_is_not_generatable_and_insufficient_generation_fails(
        self,
    ) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient
        from admilab.telegram_bot.errors import InsufficientCreditsError

        transport = FakeTransport(
            {
                ("GET", "/api/users/42/credits"): FakeResponse(
                    200,
                    json_data={"user_id": 42, "balance": 0},
                ),
                ("POST", "/api/generations/from-code"): FakeResponse(
                    200,
                    json_data={
                        "status": "failed",
                        "errors": [
                            {
                                "code": "insufficient_credits",
                                "message": "user_id 42 has 0 credits available",
                            }
                        ],
                    },
                ),
            }
        )
        client = AdmiLabApiClient(_settings(), transport=transport)

        credits = client.get_credits(42)

        self.assertEqual(0, credits.balance)
        self.assertFalse(credits.can_generate)
        with self.assertRaises(InsufficientCreditsError) as raised:
            client.generate_from_code(user_id=42, code=VALID_CODE, alias="Ana")
        self.assertEqual("insufficient_credits", raised.exception.code)

    def test_generate_from_code_posts_code_and_api_user(self) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient

        transport = FakeTransport(
            {
                ("POST", "/api/generations/from-code"): FakeResponse(
                    200,
                    json_data=_generation_payload(),
                ),
                (
                    "GET",
                    "/api/generations/exam_20260610T153000Z_tg/files/main",
                ): FakeResponse(
                    200,
                    content=b"%PDF-1.7 main",
                    headers={"content-type": "application/pdf"},
                ),
                (
                    "GET",
                    "/api/generations/exam_20260610T153000Z_tg/files/answer-key",
                ): FakeResponse(
                    200,
                    content=b"%PDF-1.7 key",
                    headers={"content-type": "application/pdf"},
                ),
            }
        )
        client = AdmiLabApiClient(_settings(), transport=transport)

        generation = client.generate_from_code(
            user_id=42,
            code=VALID_CODE,
            alias="Ana",
        )
        data = _as_dict(generation)

        self.assertEqual("exam_20260610T153000Z_tg", data["generation_id"])
        self.assertEqual("/api/generations/exam_20260610T153000Z_tg/files/main", data["main_pdf_url"])
        self.assertEqual(
            "/api/generations/exam_20260610T153000Z_tg/files/answer-key",
            data["answer_key_pdf_url"],
        )
        generation_call = transport.calls[0]
        self.assertEqual("POST", generation_call["method"])
        self.assertEqual("/api/generations/from-code", generation_call["path"])
        self.assertEqual(
            SERVICE_TOKEN,
            generation_call["headers"].get("X-AdmiLab-Service-Token"),
        )
        self.assertEqual(
            {"code": VALID_CODE, "user_id": 42, "alias": "Ana"},
            _json_from_call(generation_call),
        )

    def test_download_main_pdf_gets_generated_main_file(self) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient
        from admilab.telegram_bot.models import DownloadedPdf

        transport = FakeTransport(
            {
                (
                    "GET",
                    "/api/generations/exam_20260610T153000Z_tg/files/main",
                ): FakeResponse(
                    200,
                    content=b"%PDF-1.7 main",
                    headers={"content-type": "application/pdf"},
                ),
            }
        )
        client = AdmiLabApiClient(_settings(), transport=transport)

        pdf = client.download_main_pdf("exam_20260610T153000Z_tg")

        self.assertIsInstance(pdf, DownloadedPdf)
        self.assertEqual("main", pdf.kind)
        self.assertIn("exam_20260610T153000Z_tg", pdf.filename)
        self.assertTrue(pdf.filename.endswith(".pdf"))
        self.assertEqual(b"%PDF-1.7 main", pdf.content)
        self.assertEqual("application/pdf", pdf.content_type)

    def test_download_answer_key_pdf_gets_generated_answer_key_file(self) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient
        from admilab.telegram_bot.models import DownloadedPdf

        transport = FakeTransport(
            {
                (
                    "GET",
                    "/api/generations/exam_20260610T153000Z_tg/files/answer-key",
                ): FakeResponse(
                    200,
                    content=b"%PDF-1.7 key",
                    headers={"content-type": "application/pdf"},
                ),
            }
        )
        client = AdmiLabApiClient(_settings(), transport=transport)

        pdf = client.download_answer_key_pdf("exam_20260610T153000Z_tg")

        self.assertIsInstance(pdf, DownloadedPdf)
        self.assertEqual("answer_key", pdf.kind)
        self.assertIn("exam_20260610T153000Z_tg", pdf.filename)
        self.assertIn("clave", pdf.filename.lower())
        self.assertTrue(pdf.filename.endswith(".pdf"))
        self.assertEqual(b"%PDF-1.7 key", pdf.content)

    def test_timeout_is_mapped_to_safe_api_error(self) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient
        from admilab.telegram_bot.errors import ApiClientError

        transport = FakeTransport(exception=TimeoutError("request timed out"))
        client = AdmiLabApiClient(_settings(), transport=transport)

        with self.assertRaises(ApiClientError) as raised:
            client.get_credits(42)

        self.assertEqual("api_timeout", raised.exception.code)
        _assert_no_private_leaks(self, raised.exception)

    def test_api_unavailable_is_mapped_to_safe_api_error(self) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient
        from admilab.telegram_bot.errors import ApiClientError

        transport = FakeTransport(exception=ConnectionError("connection refused"))
        client = AdmiLabApiClient(_settings(), transport=transport)

        with self.assertRaises(ApiClientError) as raised:
            client.preview_code(VALID_CODE)

        self.assertIn(
            raised.exception.code,
            {"api_unavailable", "api_transport_failed"},
        )
        _assert_no_private_leaks(self, raised.exception)

    def test_errors_do_not_leak_service_token(self) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient
        from admilab.telegram_bot.errors import ApiClientError

        transport = FakeTransport(
            {
                ("GET", "/api/users/42/credits"): FakeResponse(
                    500,
                    json_data={
                        "detail": (
                            f"token={SERVICE_TOKEN} "
                            "/home/dnl/Projects/AdmiLab/data/generated/exam.pdf"
                        )
                    },
                ),
            }
        )
        client = AdmiLabApiClient(_settings(), transport=transport)

        with self.assertRaises(ApiClientError) as raised:
            client.get_credits(42)

        visible_error = f"{raised.exception!r}\n{raised.exception}\n{raised.exception.to_dict()}"
        _assert_no_private_leaks(self, visible_error)

    def test_public_responses_do_not_expose_internal_paths(self) -> None:
        from admilab.telegram_bot.api_client import AdmiLabApiClient

        transport = FakeTransport(
            {
                ("POST", "/api/generations/from-code"): FakeResponse(
                    200,
                    json_data=_unsafe_generation_payload(),
                ),
                (
                    "GET",
                    "/api/generations/exam_20260610T153000Z_tg/files/main",
                ): FakeResponse(
                    200,
                    content=b"%PDF-1.7 main",
                    headers={"content-type": "application/pdf"},
                ),
                (
                    "GET",
                    "/api/generations/exam_20260610T153000Z_tg/files/answer-key",
                ): FakeResponse(
                    200,
                    content=b"%PDF-1.7 key",
                    headers={"content-type": "application/pdf"},
                ),
            }
        )
        client = AdmiLabApiClient(_settings(), transport=transport)

        generation = client.generate_from_code(user_id=42, code=VALID_CODE)

        data = _as_dict(generation)
        self.assertNotIn("main_pdf_path", data)
        self.assertNotIn("answer_key_pdf_path", data)
        self.assertNotIn("manifest_path", data)
        _assert_no_private_leaks(self, data)


class FakeTransport:
    def __init__(
        self,
        responses: dict[tuple[str, str], "FakeResponse"] | None = None,
        *,
        exception: Exception | None = None,
    ) -> None:
        self.responses = responses or {}
        self.exception = exception
        self.calls: list[dict[str, Any]] = []

    def request(self, method: str, url: str, **kwargs: Any) -> "FakeResponse":
        if self.exception is not None:
            raise self.exception
        path = _path_from_url(url)
        call = {"method": method.upper(), "url": url, "path": path, **kwargs}
        self.calls.append(call)
        key = (method.upper(), path)
        if key not in self.responses:
            raise AssertionError(f"Unexpected API call: {key!r}")
        return self.responses[key]


class FakeResponse:
    def __init__(
        self,
        status_code: int,
        *,
        json_data: dict[str, Any] | None = None,
        content: bytes = b"",
        headers: dict[str, str] | None = None,
    ) -> None:
        self.status_code = status_code
        self._json_data = json_data
        self.content = content
        self.headers = headers or {}
        self.text = str(json_data) if json_data is not None else content.decode(
            "utf-8",
            errors="replace",
        )

    def json(self) -> dict[str, Any]:
        if self._json_data is None:
            raise ValueError("response has no JSON body")
        return self._json_data


def _settings() -> Any:
    from admilab.telegram_bot.settings import TelegramBotSettings

    return TelegramBotSettings(
        telegram_bot_token="123456789:telegram-secret-token",
        api_base_url=API_BASE_URL,
        api_service_token=SERVICE_TOKEN,
        request_timeout_seconds=12.5,
    )


def _preview_payload() -> dict[str, Any]:
    return {
        "ok": True,
        "code": VALID_CODE,
        "university": {"id": "uni", "label": "UNI"},
        "exam": {"id": "matematica", "label": "Matematica"},
        "courses": [
            {
                "id": "algebra",
                "label": "Algebra",
                "quota": 20,
                "mode": "all_topics",
                "topics": [{"id": "ecuaciones", "label": "Ecuaciones"}],
            },
            {
                "id": "geometria",
                "label": "Geometria",
                "quota": 20,
                "mode": "topic_range",
                "topics": [{"id": "triangulos", "label": "Triangulos"}],
            },
        ],
        "total_questions": 40,
        "warnings": [{"code": "taxonomy_version_mismatch", "message": "Revisar taxonomia"}],
    }


def _generation_payload() -> dict[str, Any]:
    return {
        "status": "success",
        "generation_id": "exam_20260610T153000Z_tg",
        "question_count_selected": 40,
        "main_pdf_url": "/api/generations/exam_20260610T153000Z_tg/files/main",
        "answer_key_pdf_url": (
            "/api/generations/exam_20260610T153000Z_tg/files/answer-key"
        ),
        "credit": {
            "event_type": "consume",
            "balance_after": 6,
        },
        "errors": [],
        "warnings": [],
    }


def _unsafe_generation_payload() -> dict[str, Any]:
    return {
        **_generation_payload(),
        "main_pdf_path": (
            "/home/dnl/Projects/AdmiLab/data/generated/"
            "exam_20260610T153000Z_tg/main.pdf"
        ),
        "answer_key_pdf_path": (
            "/home/dnl/Projects/AdmiLab/data/generated/"
            "exam_20260610T153000Z_tg/answer_key.pdf"
        ),
        "manifest_path": (
            "/home/dnl/Projects/AdmiLab/data/generated/"
            "exam_20260610T153000Z_tg/manifest.json"
        ),
    }


def _assert_last_call(
    testcase: unittest.TestCase,
    transport: FakeTransport,
    *,
    method: str,
    path: str,
    timeout: float | None = None,
    token: str | None = None,
    json_payload: dict[str, Any] | None = None,
) -> None:
    testcase.assertTrue(transport.calls, "Expected at least one API call")
    call = transport.calls[-1]
    testcase.assertEqual(method, call["method"])
    testcase.assertEqual(path, call["path"])
    if timeout is not None:
        testcase.assertEqual(timeout, call.get("timeout"))
    headers = call.get("headers") or {}
    if token is not None:
        testcase.assertEqual(token, headers.get("X-AdmiLab-Service-Token"))
    if json_payload is not None:
        testcase.assertEqual(json_payload, _json_from_call(call))


def _json_from_call(call: dict[str, Any]) -> Any:
    if "json_payload" in call:
        return call["json_payload"]
    return call.get("json")


def _path_from_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme:
        return unquote(parsed.path)
    return url


def _as_dict(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        return value
    if hasattr(value, "to_dict"):
        data = value.to_dict()
        if not isinstance(data, dict):
            raise AssertionError(f"Expected to_dict() to return dict: {data!r}")
        return data
    if dataclasses.is_dataclass(value):
        return dataclasses.asdict(value)
    raise AssertionError("Expected a dict, dataclass, or object with to_dict().")


def _assert_no_private_leaks(testcase: unittest.TestCase, payload: Any) -> None:
    text = str(payload)
    for private_snippet in [
        SERVICE_TOKEN,
        "telegram-secret-token",
        "/home/dnl/Projects/AdmiLab",
        "data/generated",
        "main_pdf_path",
        "answer_key_pdf_path",
        "manifest_path",
        "Traceback",
    ]:
        testcase.assertNotIn(private_snippet, text)


if __name__ == "__main__":
    unittest.main()
