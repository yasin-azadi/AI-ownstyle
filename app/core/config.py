"""Application settings, loaded from environment variables and an optional .env file."""
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

APP_NAME = "OWNSTYLE"
APP_VERSION = "1.0.0"

# Project root (the folder that contains `app/`, `models/`, `data/`).
BASE_DIR = Path(__file__).resolve().parent.parent.parent


def resolve_path(value: str) -> Path:
    """Resolve a possibly-relative path against the project root."""
    path = Path(value)
    return path if path.is_absolute() else BASE_DIR / path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # --- LLM selection & generation ---
    llm_provider: Literal["mock", "api", "local"] = "mock"
    llm_temperature: float = Field(0.7, ge=0, le=2)
    llm_timeout: float = Field(60.0, gt=0)
    outfit_count: int = Field(3, ge=1, le=5)

    # --- provider: api (OpenAI-compatible) ---
    llm_api_base_url: str = "https://api.openai.com/v1"
    llm_api_key: str = ""
    llm_api_model: str = "gpt-4o-mini"
    llm_api_json_mode: bool = True

    # --- provider: local (GGUF via llama-cpp-python) ---
    llm_local_model_path: str = "models/model.gguf"
    llm_local_n_ctx: int = 4096
    llm_local_n_threads: int | None = None

    # --- storage ---
    database_path: str = "data/ownstyle.db"

    @property
    def database_file(self) -> Path:
        return resolve_path(self.database_path)

    @property
    def local_model_file(self) -> Path:
        return resolve_path(self.llm_local_model_path)


@lru_cache
def get_settings() -> Settings:
    return Settings()
