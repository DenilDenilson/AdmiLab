from dataclasses import dataclass
import os


@dataclass(frozen=True)
class ApiSettings:
    service_name: str = "admilab-api"
    version: str = "0.1.0"
    api_service_token: str | None = None


def load_api_settings() -> ApiSettings:
    return ApiSettings(
        api_service_token=os.getenv("ADMILAB_API_SERVICE_TOKEN") or None,
    )