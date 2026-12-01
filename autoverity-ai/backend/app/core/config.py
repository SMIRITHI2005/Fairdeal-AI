"""Core application configuration loaded strictly from environment variables."""

from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = BACKEND_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(dotenv_path=ENV_PATH)


def _resolve_backend_path(raw_path: str) -> Path:
    candidate = Path(raw_path)
    if candidate.is_absolute():
        return candidate.resolve()
    return (BACKEND_DIR / candidate).resolve()


class Settings:
    """Typed configuration container without hardcoded secrets."""

    def __init__(self) -> None:
        self.app_env: str = os.getenv("APP_ENV", "development")
        self.app_name: str = os.getenv(
            "APP_NAME", "AutoVerity AI - Intelligent F&I Compliance & Fairness Auditor"
        )
        self.api_prefix: str = os.getenv("API_PREFIX", "/api/v1")

        raw_db_url = os.getenv("DATABASE_URL", "sqlite:///../database/autoverity.db")
        if raw_db_url.startswith("sqlite:///") and not raw_db_url.startswith("sqlite:////"):
            rel_sqlite = raw_db_url.removeprefix("sqlite:///")
            if rel_sqlite != ":memory:":
                db_path = _resolve_backend_path(rel_sqlite)
                db_path.parent.mkdir(parents=True, exist_ok=True)
                raw_db_url = f"sqlite:///{db_path.as_posix()}"
        self.database_url: str = raw_db_url

        raw_dataset_dir = os.getenv("DATASET_DIR", "../dataset")
        self.dataset_dir: Path = _resolve_backend_path(raw_dataset_dir)

        raw_origins = os.getenv(
            "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        )
        self.cors_origins: list[str] = [
            o.strip() for o in raw_origins.split(",") if o.strip()
        ]

        # Ephemeral secret fallback only when running outside configured .env (e.g., pytest)
        env_secret = os.getenv("JWT_SECRET_KEY", "").strip()
        self.jwt_secret_key: str = env_secret if env_secret else secrets.token_urlsafe(32)
        self.jwt_algorithm: str = os.getenv("JWT_ALGORITHM", "HS256")
        self.access_token_expire_minutes: int = int(
            os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480")
        )

        # Optional initial bootstrap manager credentials from environment
        self.initial_manager_username: str | None = os.getenv("INITIAL_MANAGER_USERNAME")
        self.initial_manager_password: str | None = os.getenv("INITIAL_MANAGER_PASSWORD")
        self.initial_manager_full_name: str = os.getenv(
            "INITIAL_MANAGER_FULL_NAME", "Dealership Compliance Director"
        )

        # Upload & analysis guardrails
        self.max_upload_bytes: int = int(os.getenv("MAX_UPLOAD_BYTES", str(25 * 1024 * 1024)))
        self.min_fairness_sample_size: int = int(os.getenv("MIN_FAIRNESS_SAMPLE_SIZE", "15"))


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
