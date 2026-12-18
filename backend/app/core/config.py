"""
Application configuration management using Pydantic Settings.
Loads and validates settings from environment variables and .env files.
"""

from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Core application settings with strict validation."""

    # Application Information
    APP_NAME: str = "Web and Mobile Application Development Intelligent Tutoring System"
    APP_ENV: str = "development"
    DEBUG: bool = True
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database Configuration (Supports SQLite and PostgreSQL)
    DATABASE_URL: str = "sqlite:///./web_mobile_tutor.db"

    # CORS Security Configuration
    CORS_ORIGINS: Union[str, List[str]] = "http://localhost:5173,http://127.0.0.1:5173"

    # Logging
    LOG_LEVEL: str = "INFO"

    # Local Integration: Ollama (ML Tutor Companion)
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"

    # External Integration: Optional Isolated Web/JS Runner
    WEB_RUNNER_URL: str = ""
    WEB_RUNNER_API_KEY: str = ""
    WEB_RUNNER_TIMEOUT_SECONDS: float = 10.0

    # Student authentication. When AUTH_REQUIRED is true, every learner endpoint needs a bearer token and
    # a learner can only access their own data. Set AUTH_SECRET in production.
    AUTH_REQUIRED: bool = True
    AUTH_SECRET: str = ""
    AUTH_TOKEN_MINUTES: int = 480

    # Faculty endpoints: header X-Faculty-Key must match when set. When unset, access is allowed
    # only in APP_ENV=development.
    FACULTY_API_KEY: str = ""

    # Server-enforced time limit for the Quick Check quiz
    QUIZ_TIME_LIMIT_MINUTES: int = 20

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("CORS_ORIGINS", mode="after")
    @classmethod
    def parse_cors_origins(cls, value: Union[str, List[str]]) -> List[str]:
        """Ensures CORS_ORIGINS is always a list of clean URL strings."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def is_sqlite(self) -> bool:
        """Returns True if database engine is SQLite."""
        return self.DATABASE_URL.startswith("sqlite")


# Global application settings instance
settings = Settings()
