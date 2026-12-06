from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "SoroushTechCraft Guardian"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    network_timeout_seconds: float = Field(default=4.0, gt=0, le=10)
    max_dns_records: int = Field(default=20, ge=1, le=100)
    telegram_bot_token: SecretStr | None = None
    telegram_allowed_user_ids: str = ""
    database_path: str = "data/guardian.sqlite3"
    api_key: SecretStr | None = None
    rate_limit_per_minute: int = Field(default=60, ge=1, le=600)


@lru_cache
def get_settings() -> Settings:
    return Settings()
