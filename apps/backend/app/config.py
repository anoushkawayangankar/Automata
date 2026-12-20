from functools import lru_cache

from pydantic import PostgresDsn, RedisDsn, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: PostgresDsn = (
        "postgresql+psycopg://automata:local-development-only@localhost:5432/automata"  # type: ignore[assignment]
    )
    redis_url: RedisDsn = "redis://localhost:6379/0"  # type: ignore[assignment]
    simulation_enabled: bool = False
    simulation_api_key: SecretStr = SecretStr("")
    simulation_organization_id: str = "00000000-0000-0000-0000-000000000001"
    cors_origins: list[str] = ["http://localhost:3000"]

    @field_validator("cors_origins")
    @classmethod
    def validate_origins(cls, values: list[str]) -> list[str]:
        if any(v == "*" or not v.startswith(("http://", "https://")) for v in values):
            raise ValueError("Use explicit HTTP(S) CORS origins")
        return values


@lru_cache
def get_settings() -> Settings:
    return Settings()
