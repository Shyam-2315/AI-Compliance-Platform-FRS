from functools import lru_cache
from pathlib import Path

from pydantic import Field, computed_field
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
    auto_create_tables: bool = Field(default=True, alias="AUTO_CREATE_TABLES")
    seed_admin_email: str = Field(default="admin@example.com", alias="SEED_ADMIN_EMAIL")
    seed_admin_password: str = Field(default="Admin123!", alias="SEED_ADMIN_PASSWORD")
    seed_org_name: str = Field(default="Acme Behavioral Health", alias="SEED_ORG_NAME")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @computed_field
    @property
    def upload_dir(self) -> Path:
        return Path(self.upload_dir_raw)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
