from typing import Any

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from admilab.credits import create_or_get_user, get_credit_balance
from admilab.public_catalog import build_public_catalog
from admilab.public_codes import PublicCodeError
from admilab.public_codes.preview import (
    build_public_code_preview,
    encode_public_selection_request,
)
from admilab.public_feedback import record_public_feedback
from admilab.public_generations import (
    generate_public_exam_from_code,
    resolve_generated_file,
)
from admilab.public_site import render_landing_form_html

from .schemas import HealthResponse
from .settings import load_api_settings


def create_app() -> FastAPI:
    settings = load_api_settings()
    app = FastAPI(title="AdmiLab API")

    @app.get("/", response_class=HTMLResponse)
    def landing_form() -> str:
        return render_landing_form_html()

    @app.get("/api/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            service=settings.service_name,
            version=settings.version,
        )

    @app.get("/api/catalog")
    def catalog() -> dict[str, Any]:
        return build_public_catalog(
            taxonomy_path=settings.taxonomy_path,
            profiles_path=settings.exam_profiles_path,
        )

    @app.post("/api/codes/encode")
    def encode_code(payload: dict[str, Any]) -> dict[str, Any]:
        try:
            return encode_public_selection_request(
                payload,
                taxonomy_path=settings.taxonomy_path,
                profiles_path=settings.exam_profiles_path,
            )
        except PublicCodeError as exc:
            raise HTTPException(status_code=400, detail=exc.to_dict()) from exc

    @app.get("/api/codes/{code}/preview")
    def preview_code(code: str) -> dict[str, Any]:
        try:
            return build_public_code_preview(
                code,
                taxonomy_path=settings.taxonomy_path,
                profiles_path=settings.exam_profiles_path,
                bank_db_path=settings.bank_db_path,
            )
        except PublicCodeError as exc:
            raise HTTPException(status_code=400, detail=exc.to_dict()) from exc

    @app.post("/api/users")
    def create_user(
        payload: dict[str, Any],
        x_admilab_service_token: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _require_service_token(settings.api_service_token, x_admilab_service_token)
        try:
            user = create_or_get_user(
                provider=str(payload.get("provider") or ""),
                provider_user_id=str(payload.get("provider_user_id") or ""),
                display_name=_optional_text(payload.get("display_name")),
                db_path=settings.public_db_path,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"user": user}

    @app.get("/api/users/{user_id}/credits")
    def user_credits(
        user_id: int,
        x_admilab_service_token: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _require_service_token(settings.api_service_token, x_admilab_service_token)
        try:
            return get_credit_balance(user_id, db_path=settings.public_db_path)
        except ValueError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/generations/from-code")
    def generation_from_code(
        payload: dict[str, Any],
        x_admilab_service_token: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _require_service_token(settings.api_service_token, x_admilab_service_token)
        try:
            return generate_public_exam_from_code(
                code=str(payload.get("code") or ""),
                user_id=int(payload.get("user_id") or 0),
                alias=_optional_text(payload.get("alias")),
                random_seed=payload.get("random_seed"),
                taxonomy_path=settings.taxonomy_path,
                profiles_path=settings.exam_profiles_path,
                bank_db_path=settings.bank_db_path,
                public_db_path=settings.public_db_path,
                output_dir=settings.generated_dir,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/generations/{generation_id}/files/main")
    def generation_main_file(generation_id: str) -> FileResponse:
        return _generated_file_response(
            generation_id,
            file_kind="main",
            generated_dir=settings.generated_dir,
        )

    @app.get("/api/generations/{generation_id}/files/answer-key")
    def generation_answer_key_file(generation_id: str) -> FileResponse:
        return _generated_file_response(
            generation_id,
            file_kind="answer-key",
            generated_dir=settings.generated_dir,
        )

    @app.post("/api/feedback")
    def feedback(
        payload: dict[str, Any],
        x_admilab_service_token: str | None = Header(default=None),
    ) -> dict[str, Any]:
        _require_service_token(settings.api_service_token, x_admilab_service_token)
        try:
            item = record_public_feedback(
                db_path=settings.public_db_path,
                user_id=_optional_int(payload.get("user_id")),
                generation_id=_optional_text(payload.get("generation_id")),
                public_code=_optional_text(payload.get("public_code")),
                category=_optional_text(payload.get("category")),
                message=str(payload.get("message") or ""),
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"feedback": item}

    return app


def _require_service_token(
    expected_token: str | None,
    provided_token: Any,
) -> None:
    if not expected_token:
        return
    token = provided_token if isinstance(provided_token, str) else None
    if token != expected_token:
        raise HTTPException(status_code=401, detail="invalid service token")


def _optional_text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    return text or None


def _optional_int(value: Any) -> int | None:
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return None


def _generated_file_response(
    generation_id: str,
    *,
    file_kind: str,
    generated_dir: Any,
) -> FileResponse:
    try:
        path = resolve_generated_file(
            generation_id,
            file_kind=file_kind,
            generated_dir=generated_dir,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(path)

app = create_app()
