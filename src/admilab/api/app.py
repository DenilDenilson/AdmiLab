from typing import Any

from fastapi import FastAPI, HTTPException

from admilab.public_catalog import build_public_catalog
from admilab.public_codes import PublicCodeError
from admilab.public_codes.preview import (
    build_public_code_preview,
    encode_public_selection_request,
)

from .schemas import HealthResponse
from .settings import load_api_settings


def create_app() -> FastAPI:
    settings = load_api_settings()
    app = FastAPI(title="AdmiLab API")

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

    return app

app = create_app()
