from fastapi import FastAPI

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

    return app

app = create_app()