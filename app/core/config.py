"""Application settings, loaded from the environment / .env."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://blueknight:blueknight@localhost:5432/blueknight"
    test_database_url: str = (
        "postgresql+asyncpg://blueknight:blueknight@localhost:5432/blueknight_test"
    )
    jwt_secret: str = "dev-secret-change-me"
    jwt_algorithm: str = "HS256"
    chat_page_size: int = 50
    # LLM client used by the running app: "scripted" (default, returns no patch) or
    # "dev" (turns a JSON chat message into a criteria patch — handy for the UI demo).
    llm_mode: str = "scripted"
    # Browser origins allowed to call the API directly (the Next.js dev server).
    # Comma-separated in the environment.
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
