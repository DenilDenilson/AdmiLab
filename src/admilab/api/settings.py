from dataclasses import dataclass
import os
from pathlib import Path


@dataclass(frozen=True)
class ApiSettings:
    service_name: str = "admilab-api"
    version: str = "0.1.0"
    api_service_token: str | None = None
    taxonomy_path: Path = Path("taxonomy/uni.yaml")
    exam_profiles_path: Path = Path("taxonomy/exam_profiles.yaml")
    bank_db_path: Path = Path("data/approved/question_bank.sqlite")
    public_db_path: Path = Path("data/public/admilab_public.sqlite")
    generated_dir: Path = Path("data/generated")


def load_api_settings() -> ApiSettings:
    return ApiSettings(
        api_service_token=os.getenv("ADMILAB_API_SERVICE_TOKEN") or None,
        taxonomy_path=Path(os.getenv("ADMILAB_TAXONOMY_PATH", "taxonomy/uni.yaml")),
        exam_profiles_path=Path(
            os.getenv("ADMILAB_EXAM_PROFILES_PATH", "taxonomy/exam_profiles.yaml")
        ),
        bank_db_path=Path(
            os.getenv("ADMILAB_BANK_DB_PATH", "data/approved/question_bank.sqlite")
        ),
        public_db_path=Path(
            os.getenv("ADMILAB_PUBLIC_DB_PATH", "data/public/admilab_public.sqlite")
        ),
        generated_dir=Path(os.getenv("ADMILAB_GENERATED_DIR", "data/generated")),
    )
