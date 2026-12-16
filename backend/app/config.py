"""Application configuration loaded from environment variables and .env."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

_REPO_ROOT = Path(__file__).resolve().parents[2]
_ENV_FILE = _REPO_ROOT / ".env"
_ENV_EXAMPLE_FILE = _REPO_ROOT / ".env.example"
_ACTIVE_ENV_FILE = _ENV_FILE if _ENV_FILE.exists() else _ENV_EXAMPLE_FILE


class Settings(BaseSettings):
    """Typed settings for the DéjàDeploy backend."""

    model_config = SettingsConfigDict(
        env_file=str(_ACTIVE_ENV_FILE) if _ACTIVE_ENV_FILE.exists() else ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Hindsight Cloud
    hindsight_api_url: str = "https://api.hindsight.ai"
    hindsight_api_key: str = ""

    # Groq (primary per AGENTS.md)
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    groq_fallback_model: str = "qwen/qwen3-32b"

    # OpenRouter (supported per .env.example)
    openrouter_api_key: str = ""
    openrouter_api_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "openrouter/free"
    openrouter_fallback_model: str = "google/gemma-4-26b-a4b-it:free"

    # App
    dejadeploy_org: str = "paykaro"
    database_url: str = "sqlite:///./dejadeploy.db"
    backend_url: str = "http://localhost:8000"
    frontend_url: str = "http://localhost:3000"
    next_public_api_url: str = "http://localhost:8000"

    # GitHub Action
    dejadeploy_webhook_token: str = "replace_me"
    dejadeploy_public_url: str = "https://example.ngrok-free.app"

    # Band AI
    band_human_handle: str = ""
    band_intake_room_id: str = ""
    band_api_url: str = "https://api.band.ai/api/v1"
    band_enabled: bool = False

    @property
    def repo_root(self) -> Path:
        return _REPO_ROOT

    @property
    def data_dir(self) -> Path:
        return _REPO_ROOT / "data" / self.dejadeploy_org

    @property
    def has_hindsight_key(self) -> bool:
        key = self.hindsight_api_key.strip()
        return bool(key) and key != "your-hindsight-api-key"

    @property
    def has_groq_key(self) -> bool:
        key = self.groq_api_key.strip()
        return bool(key) and not key.startswith("gsk_xxx")

    @property
    def has_openrouter_key(self) -> bool:
        key = self.openrouter_api_key.strip()
        return bool(key) and key != "your-openrouter-api-key"


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()


settings = get_settings()
