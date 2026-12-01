from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parents[3]
BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    APP_NAME: str = "AI Career Copilot"
    APP_ENV: str = "development"
    DEBUG: bool = True
    TESTING: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Database: PostgreSQL in prod, SQLite fallback locally
    DATABASE_URL: str = f"sqlite:///{(BACKEND_DIR / 'career_copilot.db').as_posix()}"

    # Security & JWT
    JWT_SECRET_KEY: str = "dev-super-secret-career-copilot-key-change-in-production-2026"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440

    # CORS
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Uploads & Rate Limits
    MAX_UPLOAD_SIZE_MB: int = 5
    RATE_LIMIT_REQUESTS_PER_MINUTE: int = 120
    AI_RATE_LIMIT_PER_MINUTE: int = 30

    # AI / LLM Configuration
    LLM_PROVIDER: str = "auto"  # auto | gemini | openai | demo
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"
    LLM_TIMEOUT_SECONDS: float = 45.0

    # Embeddings & ML
    ENABLE_LOCAL_EMBEDDINGS: bool = True
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # Optional Live Job Feed
    ENABLE_EXTERNAL_JOB_FEED: bool = False

    # Seed Demo Data
    SEED_DEMO_DATA: bool = True

    model_config = SettingsConfigDict(
        env_file=[str(ROOT_DIR / ".env"), str(BACKEND_DIR / ".env")],
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
