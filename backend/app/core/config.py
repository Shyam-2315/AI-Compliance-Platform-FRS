from functools import lru_cache
from pathlib import Path

from pydantic import Field, computed_field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Compliance Platform API"
    api_prefix: str = "/api"
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/ai_compliance",
        alias="DATABASE_URL",
    )
    jwt_secret_key: str = Field(default="change-me-in-production", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=60, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    upload_dir_raw: str = Field(default="uploads", alias="UPLOAD_DIR")
    cors_allowed_origins_raw: str = Field(default="", alias="CORS_ALLOWED_ORIGINS")
    auto_create_tables: bool = Field(default=True, alias="AUTO_CREATE_TABLES")
    debug: bool = Field(default=True, alias="DEBUG")
    environment: str = Field(default="local", alias="ENVIRONMENT")
    mfa_enabled: bool = Field(default=False, alias="MFA_ENABLED")
    mfa_code_expire_seconds: int = Field(default=120, alias="MFA_CODE_EXPIRE_SECONDS")
    reset_token_expire_hours: int = Field(default=24, alias="RESET_TOKEN_EXPIRE_HOURS")
    ocr_engine: str = Field(default="local", alias="OCR_ENGINE")
    ocr_enable_tesseract: bool = Field(default=False, alias="OCR_ENABLE_TESSERACT")
    azure_document_intelligence_endpoint: str | None = Field(
        default=None, alias="AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT"
    )
    azure_document_intelligence_key: str | None = Field(
        default=None, alias="AZURE_DOCUMENT_INTELLIGENCE_KEY"
    )
    azure_openai_endpoint: str | None = Field(default=None, alias="AZURE_OPENAI_ENDPOINT")
    azure_openai_key: str | None = Field(default=None, alias="AZURE_OPENAI_KEY")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    smtp_host: str | None = Field(default=None, alias="SMTP_HOST")
    smtp_port: int | None = Field(default=None, alias="SMTP_PORT")
    smtp_username: str | None = Field(default=None, alias="SMTP_USERNAME")
    smtp_password: str | None = Field(default=None, alias="SMTP_PASSWORD")
    seed_admin_email: str = Field(default="admin@example.com", alias="SEED_ADMIN_EMAIL")
    seed_admin_password: str = Field(default="Admin123!", alias="SEED_ADMIN_PASSWORD")
    seed_org_name: str = Field(default="Acme Behavioral Health", alias="SEED_ORG_NAME")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @computed_field
    @property
    def upload_dir(self) -> Path:
        return Path(self.upload_dir_raw)

    @computed_field
    @property
    def cors_allowed_origins(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_allowed_origins_raw.split(",")
            if origin.strip()
        ]

    @field_validator("environment")
    @classmethod
    def normalize_environment(cls, value: str) -> str:
        return value.lower()

    def validate_production_configuration(self) -> None:
        if self.environment != "production":
            return
        if self.jwt_secret_key in {"change-me-in-production", "test-secret", "secret"}:
            raise RuntimeError("Production requires a non-default JWT_SECRET_KEY")
        if not self.cors_allowed_origins:
            raise RuntimeError("Production requires explicit CORS_ALLOWED_ORIGINS")
        if "*" in self.cors_allowed_origins:
            raise RuntimeError("Production CORS_ALLOWED_ORIGINS cannot contain '*'")
        if self.debug:
            raise RuntimeError("Production requires DEBUG=false")
        if not self.mfa_enabled:
            raise RuntimeError("Production requires MFA_ENABLED=true")
        if self.auto_create_tables:
            raise RuntimeError("Production requires AUTO_CREATE_TABLES=false")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
