"""Small AdmiLab API client used by the Telegram bot."""

from __future__ import annotations

import json as json_module
import socket
from dataclasses import dataclass
from typing import Any, Mapping, Protocol
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from admilab.telegram_bot.errors import (
    ApiClientError,
    CodePreviewUnavailableError,
    GenerationFailedError,
    InsufficientCreditsError,
    PdfDownloadFailedError,
)
from admilab.telegram_bot.models import (
    CreditSummary,
    DownloadedPdf,
    PreviewCourseSelection,
    PreviewSummary,
    TelegramUserIdentity,
)
from admilab.telegram_bot.settings import TelegramBotSettings


SERVICE_TOKEN_HEADER = "X-AdmiLab-Service-Token"
JSON_CONTENT_TYPE = "application/json"
PDF_CONTENT_TYPE = "application/pdf"


class ApiTransport(Protocol):
    """Minimal transport protocol so tests can inject a fake."""

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        json_payload: Mapping[str, Any] | None = None,
        timeout: float,
    ) -> "ApiResponse":
        ...


@dataclass(frozen=True)
class ApiResponse:
    """Transport response independent from any HTTP library."""

    status_code: int
    content: bytes
    headers: Mapping[str, str]

    def json(self) -> Any:
        if not self.content:
            return None
        return json_module.loads(self.content.decode("utf-8"))


@dataclass(frozen=True)
class ApiGenerationResult:
    """Generation metadata returned before downloading the PDF files."""

    status: str
    generation_id: str
    main_pdf_url: str
    answer_key_pdf_url: str
    credits_spent: int = 1
    remaining_credits: int | None = None


class UrllibApiTransport:
    """Default stdlib transport, intentionally tiny and dependency-free."""

    def request(
        self,
        method: str,
        url: str,
        *,
        headers: Mapping[str, str] | None = None,
        json_payload: Mapping[str, Any] | None = None,
        timeout: float,
    ) -> ApiResponse:
        body = None
        request_headers = dict(headers or {})
        if json_payload is not None:
            body = json_module.dumps(json_payload).encode("utf-8")
            request_headers.setdefault("Content-Type", JSON_CONTENT_TYPE)

        request = Request(
            url,
            data=body,
            headers=request_headers,
            method=method.upper(),
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                return ApiResponse(
                    status_code=response.status,
                    content=response.read(),
                    headers=dict(response.headers.items()),
                )
        except HTTPError as exc:
            return ApiResponse(
                status_code=exc.code,
                content=exc.read(),
                headers=dict(exc.headers.items()) if exc.headers else {},
            )
        except (TimeoutError, socket.timeout) as exc:
            raise ApiClientError(
                _safe_internal_error("request timed out"),
                code="api_timeout",
            ) from exc
        except URLError as exc:
            if isinstance(exc.reason, socket.timeout):
                raise ApiClientError(
                    _safe_internal_error("request timed out"),
                    code="api_timeout",
                ) from exc
            raise ApiClientError(
                _safe_internal_error("api unavailable"),
                code="api_unavailable",
            ) from exc


class AdmiLabApiClient:
    """Client for the small API surface needed by the Telegram bot."""

    def __init__(
        self,
        settings: TelegramBotSettings,
        *,
        transport: ApiTransport | None = None,
    ) -> None:
        self.settings = settings
        self.transport = transport or UrllibApiTransport()

    def preview_code(self, code: str) -> PreviewSummary:
        response = self._request(
            "GET",
            f"/api/codes/{_path_part(code, safe='*')}/preview",
            protected=False,
        )
        payload = self._json_response(
            response,
            error_cls=CodePreviewUnavailableError,
        )
        if not isinstance(payload, dict) or payload.get("ok") is False:
            raise CodePreviewUnavailableError(
                _safe_internal_error("code preview unavailable"),
                code="code_preview_unavailable",
            )
        return _preview_from_payload(payload)

    def create_or_get_telegram_user(
        self,
        identity: TelegramUserIdentity | None = None,
        *,
        provider_user_id: int | str | None = None,
        display_name: str | None = None,
    ) -> dict[str, Any]:
        if identity is not None:
            provider_user_id = identity.telegram_user_id
            display_name = _display_name(identity)
        payload = {
            "provider": "telegram",
            "provider_user_id": str(provider_user_id or "").strip(),
            "display_name": display_name,
        }
        response = self._request(
            "POST",
            "/api/users",
            protected=True,
            json_payload=payload,
        )
        try:
            data = self._json_response(response, error_cls=ApiClientError)
        except ApiClientError as exc:
            if exc.code == "api_timeout":
                raise
            raise ApiClientError(
                _safe_internal_error("telegram user unavailable"),
                code="telegram_user_unavailable",
            ) from exc
        if not isinstance(data, dict) or not isinstance(data.get("user"), dict):
            raise ApiClientError(
                _safe_internal_error("invalid user response"),
                code="telegram_user_unavailable",
            )
        return data["user"]

    def get_credits(self, user_id: int | str) -> CreditSummary:
        response = self._request(
            "GET",
            f"/api/users/{_path_part(user_id)}/credits",
            protected=True,
        )
        try:
            payload = self._json_response(response, error_cls=ApiClientError)
        except ApiClientError as exc:
            if exc.code == "api_timeout":
                raise
            raise ApiClientError(
                _safe_internal_error("credits unavailable"),
                code="credits_unavailable",
            ) from exc
        if not isinstance(payload, dict):
            raise ApiClientError(
                _safe_internal_error("invalid credits response"),
                code="credits_unavailable",
            )
        return CreditSummary(
            api_user_id=str(payload.get("user_id") or user_id),
            balance=_int_value(payload.get("balance")),
        )

    def generate_from_code(
        self,
        user_id: int | str | None = None,
        code: str | None = None,
        *,
        api_user_id: int | str | None = None,
        alias: str | None = None,
    ) -> ApiGenerationResult:
        if api_user_id is not None:
            user_id = api_user_id
        payload: dict[str, Any] = {
            "user_id": user_id,
            "code": code or "",
        }
        if alias is not None:
            payload["alias"] = alias

        response = self._request(
            "POST",
            "/api/generations/from-code",
            protected=True,
            json_payload=payload,
        )
        try:
            data = self._json_response(response, error_cls=GenerationFailedError)
        except GenerationFailedError as exc:
            if exc.code in {"insufficient_credits", "api_payment_required"}:
                raise InsufficientCreditsError(
                    _safe_internal_error("insufficient credits"),
                    code="insufficient_credits",
                ) from exc
            raise
        if not isinstance(data, dict):
            raise GenerationFailedError(
                _safe_internal_error("invalid generation response"),
                code="invalid_api_response",
            )
        if data.get("status") != "success":
            if _contains_error_code(data, "insufficient_credits"):
                raise InsufficientCreditsError(
                    _safe_internal_error("insufficient credits"),
                    code="insufficient_credits",
                )
            raise GenerationFailedError(
                _safe_internal_error("generation failed"),
                code="generation_failed",
            )

        generation_id = str(data.get("generation_id") or "").strip()
        if not generation_id:
            raise GenerationFailedError(
                _safe_internal_error("missing generation id"),
                code="invalid_api_response",
            )
        credit = data.get("credit") if isinstance(data.get("credit"), dict) else {}
        return ApiGenerationResult(
            status="success",
            generation_id=generation_id,
            main_pdf_url=(
                _optional_text(data.get("main_pdf_url"))
                or f"/api/generations/{generation_id}/files/main"
            ),
            answer_key_pdf_url=(
                _optional_text(data.get("answer_key_pdf_url"))
                or f"/api/generations/{generation_id}/files/answer-key"
            ),
            credits_spent=1,
            remaining_credits=_optional_int(credit.get("balance_after")),
        )

    def download_main_pdf(self, generation_id: str) -> DownloadedPdf:
        return self._download_pdf(
            generation_id,
            kind="main",
            path=f"/api/generations/{_path_part(generation_id)}/files/main",
            filename=f"AdmiLab_{generation_id}.pdf",
        )

    def download_answer_key_pdf(self, generation_id: str) -> DownloadedPdf:
        return self._download_pdf(
            generation_id,
            kind="answer_key",
            path=f"/api/generations/{_path_part(generation_id)}/files/answer-key",
            filename=f"AdmiLab_{generation_id}_clave.pdf",
        )

    def _download_pdf(
        self,
        generation_id: str,
        *,
        kind: str,
        path: str,
        filename: str,
    ) -> DownloadedPdf:
        try:
            response = self._request("GET", path, protected=False)
        except ApiClientError as exc:
            raise PdfDownloadFailedError(
                _safe_internal_error("pdf download request failed"),
                code=exc.code if exc.code == "api_timeout" else "pdf_download_failed",
            ) from exc
        if response.status_code >= 400:
            raise PdfDownloadFailedError(
                _safe_internal_error("pdf download failed"),
                code=_api_error_code(response) or "pdf_download_failed",
            )
        content_type = _header_value(response.headers, "content-type") or PDF_CONTENT_TYPE
        if not response.content:
            raise PdfDownloadFailedError(
                _safe_internal_error("empty pdf response"),
                code="pdf_download_failed",
            )
        return DownloadedPdf(
            kind=kind,  # type: ignore[arg-type]
            filename=filename,
            content=response.content,
            content_type=content_type.split(";", 1)[0].strip() or PDF_CONTENT_TYPE,
        )

    def _request(
        self,
        method: str,
        path: str,
        *,
        protected: bool,
        json_payload: Mapping[str, Any] | None = None,
    ) -> ApiResponse:
        headers = {"Accept": JSON_CONTENT_TYPE}
        if protected:
            headers[SERVICE_TOKEN_HEADER] = self.settings.api_service_token
        try:
            return self.transport.request(
                method,
                self._url(path),
                headers=headers,
                json_payload=json_payload,
                timeout=self.settings.request_timeout_seconds,
            )
        except ApiClientError:
            raise
        except (TimeoutError, socket.timeout) as exc:
            raise ApiClientError(
                _safe_internal_error("request timed out"),
                code="api_timeout",
            ) from exc
        except ConnectionError as exc:
            raise ApiClientError(
                _safe_internal_error("api unavailable"),
                code="api_unavailable",
            ) from exc
        except Exception as exc:
            raise ApiClientError(
                _safe_internal_error("api transport failed"),
                code="api_transport_failed",
            ) from exc

    def _json_response(
        self,
        response: ApiResponse,
        *,
        error_cls: type[ApiClientError],
    ) -> Any:
        if response.status_code >= 400:
            raise error_cls(
                _safe_internal_error("api returned an error"),
                code=_api_error_code(response) or _http_error_code(response.status_code),
            )
        try:
            return response.json()
        except (UnicodeDecodeError, json_module.JSONDecodeError, ValueError) as exc:
            raise error_cls(
                _safe_internal_error("api returned invalid json"),
                code="invalid_api_response",
            ) from exc

    def _url(self, path: str) -> str:
        if not path.startswith("/"):
            path = f"/{path}"
        return f"{self.settings.api_base_url}{path}"


def _preview_from_payload(payload: Mapping[str, Any]) -> PreviewSummary:
    university = payload.get("university")
    exam = payload.get("exam")
    return PreviewSummary(
        code=str(payload.get("code") or "").strip(),
        university=_label_or_id(university),
        exam_type=_label_or_id(exam),
        profile_name=_label_or_id(exam),
        question_count=_optional_int(payload.get("total_questions")),
        course_selections=[
            _course_from_payload(course)
            for course in _list(payload.get("courses"))
            if isinstance(course, Mapping)
        ],
        warnings=_message_strings(payload.get("warnings")),
    )


def _course_from_payload(payload: Mapping[str, Any]) -> PreviewCourseSelection:
    topics = [
        _label_or_id(topic)
        for topic in _list(payload.get("topics"))
        if isinstance(topic, Mapping)
    ]
    return PreviewCourseSelection(
        course=_label_or_id(payload),
        topics=topics,
        subtopics=[],
        question_count=_optional_int(payload.get("quota")),
        selection_mode=_optional_text(payload.get("mode")),
    )


def _display_name(identity: TelegramUserIdentity) -> str | None:
    parts = [identity.first_name, identity.last_name]
    name = " ".join(part.strip() for part in parts if part and part.strip())
    if name:
        return name
    return identity.username


def _path_part(value: object, *, safe: str = "") -> str:
    return quote(str(value).strip(), safe=safe)


def _header_value(headers: Mapping[str, str], name: str) -> str | None:
    normalized = name.lower()
    for key, value in headers.items():
        if key.lower() == normalized:
            return value
    return None


def _http_error_code(status_code: int) -> str:
    if status_code == 401:
        return "api_unauthorized"
    if status_code == 404:
        return "api_not_found"
    if status_code == 402:
        return "api_payment_required"
    if status_code == 408:
        return "api_timeout"
    return "api_http_error"


def _api_error_code(response: ApiResponse) -> str | None:
    try:
        payload = response.json()
    except (UnicodeDecodeError, json_module.JSONDecodeError, ValueError):
        return None
    return _payload_error_code(payload)


def _payload_error_code(payload: Any) -> str | None:
    if not isinstance(payload, Mapping):
        return None
    detail = payload.get("detail")
    if isinstance(detail, Mapping):
        detail_code = _optional_text(detail.get("code"))
        if detail_code:
            return detail_code
    direct_code = _optional_text(payload.get("code"))
    if direct_code:
        return direct_code
    for item in _list(payload.get("errors")):
        if isinstance(item, Mapping):
            item_code = _optional_text(item.get("code"))
            if item_code:
                return item_code
    return None


def _contains_error_code(payload: Mapping[str, Any], code: str) -> bool:
    for item in _list(payload.get("errors")):
        if isinstance(item, Mapping) and item.get("code") == code:
            return True
    return False


def _message_strings(value: Any) -> list[str]:
    messages: list[str] = []
    for item in _list(value):
        if isinstance(item, Mapping):
            text = _optional_text(item.get("message"))
            if text:
                messages.append(text)
        elif isinstance(item, str) and item.strip():
            messages.append(item.strip())
    return messages


def _label_or_id(value: Any) -> str:
    if isinstance(value, Mapping):
        return str(value.get("label") or value.get("id") or "").strip()
    return str(value or "").strip()


def _list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _int_value(value: Any) -> int:
    if isinstance(value, bool):
        return 0
    if isinstance(value, int):
        return value
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return 0


def _optional_int(value: Any) -> int | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return None


def _optional_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text or None


def _safe_internal_error(message: str) -> str:
    return message


__all__ = [
    "AdmiLabApiClient",
    "ApiGenerationResult",
    "ApiResponse",
    "ApiTransport",
    "SERVICE_TOKEN_HEADER",
    "UrllibApiTransport",
]
