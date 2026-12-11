"""
Runtime settings read with pydantic-settings.

Values come from, in this order:
  1. real environment variables
  2. the project's .env file            (local runs)
  3. Streamlit Cloud secrets            (copied into the environment by app.py)

.env is git-ignored; see .env.example.
"""

from typing import Optional

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

from src.config import BASE_DIR


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Key that protects OUR FastAPI service. The server checks it, and the pipeline sends it.
    pump_api_key: Optional[SecretStr] = None

    # Where the pipeline finds the FastAPI service.
    pump_api_base_url: str = "http://127.0.0.1:8000"

    # Requests per minute allowed per API key before the server answers 429.
    api_rate_limit_per_minute: int = 300


def get_settings() -> Settings:
    """Read settings fresh on each call, so an edited .env or secret is picked up."""
    return Settings()
