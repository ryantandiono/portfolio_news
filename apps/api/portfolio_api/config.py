from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from quant_engine.news.qwen_client import resolve_qwen_base_url

# Repo root .env (make api runs from apps/api)
_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE) if _ENV_FILE.exists() else ".env",
        extra="ignore",
    )

    database_url: str = "postgresql+asyncpg://portfolio:portfolio@localhost:5432/portfolio_analyzer"
    qwen_api_key: str = ""
    qwen_model: str = "qwen3.6-flash"
    qwen_base_url: str = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    benchmark_volatility_pct: float = 16.0
    gmail_address: str = ""
    gmail_app_password: str = ""
    gmail_recipient: str = ""
    telegram_bot_token: str = ""
    telegram_allowed_chat_id: int = 0

    @field_validator("qwen_base_url")
    @classmethod
    def normalize_qwen_base_url(cls, value: str) -> str:
        return resolve_qwen_base_url(value)


settings = Settings()
