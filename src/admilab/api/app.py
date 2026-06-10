from typing import Any

from fastapi import FastAPI

from admilab.public_catalog import build_public_catalog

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

    return app

app = create_app()
