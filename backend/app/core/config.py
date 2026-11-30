from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Banklytics API"
    app_env: str = "development"
    app_secret: SecretStr = SecretStr("development-only-secret-change-before-deployment-000000")
    api_v1_prefix: str = "/api/v1"

    database_url: str = "postgresql+psycopg://banklytics:banklytics@localhost:5432/banklytics"
    sqlalchemy_echo: bool = False

    redis_url: str = "redis://localhost:6379/0"
    redis_enabled: bool = True

    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 7
    jwt_algorithm: str = "HS256"
    max_failed_login_attempts: int = 5
    account_lockout_minutes: int = 15

    media_root: Path = Path("media")
    bank_logo_max_upload_bytes: int = 5 * 1024 * 1024
    bank_logo_max_dimension: int = 512
    bank_logo_webp_quality: int = 82
    document_max_upload_bytes: int = 20 * 1024 * 1024

    cors_origins: list[str] = ["http://localhost:5173"]
    log_level: str = "INFO"

    initial_admin_email: str = "admin@banklytics.et"
    initial_admin_password: SecretStr = SecretStr("change-this-password")
    initial_admin_name: str = "System Administrator"

    @field_validator("app_env")
    @classmethod
    def normalize_environment(cls, value: str) -> str:
        normalized = value.strip().lower()
        allowed = {"development", "test", "production"}
        if normalized not in allowed:
            raise ValueError(f"APP_ENV must be one of: {', '.join(sorted(allowed))}")
        return normalized

    @field_validator("api_v1_prefix")
    @classmethod
    def normalize_api_prefix(cls, value: str) -> str:
        normalized = value.strip().rstrip("/")
        if not normalized.startswith("/") or normalized == "":
            raise ValueError("API_V1_PREFIX must be an absolute URL path")
        return normalized

    @field_validator("access_token_ttl_minutes", "refresh_token_ttl_days")
    @classmethod
    def require_positive_ttl(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Token lifetimes must be positive")
        return value

    @field_validator(
        "bank_logo_max_upload_bytes", "bank_logo_max_dimension", "document_max_upload_bytes"
    )
    @classmethod
    def require_positive_image_limit(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Image limits must be positive")
        return value

    @field_validator("bank_logo_webp_quality")
    @classmethod
    def validate_webp_quality(cls, value: int) -> int:
        if not 1 <= value <= 100:
            raise ValueError("BANK_LOGO_WEBP_QUALITY must be between 1 and 100")
        return value

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        if self.app_env == "production":
            secret = self.app_secret.get_secret_value()
            if secret.startswith("development-only") or len(secret) < 32:
                raise ValueError("APP_SECRET must be a unique value of at least 32 characters")
            if self.initial_admin_password.get_secret_value() == "change-this-password":
                raise ValueError("INITIAL_ADMIN_PASSWORD must be changed in production")
        return self

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def sync_database_url(self) -> str:
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
