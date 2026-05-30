from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Repo root .env (make api runs from apps/api)
_ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE) if _ENV_FILE.exists() else ".env",
        extra="ignore",
    )

    database_url: str = "postgresql+asyncpg://portfolio:portfolio@localhost:5432/portfolio_analyzer"
    cors_origins: str = "http://localhost:3000"
    auth_disabled: bool = True
    personal_mode: bool = True
    app_password: str = ""
    clerk_issuer: str = ""
    clerk_jwks_url: str = ""
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    stripe_pro_price_id: str = ""
    free_tier_monthly_runs: int = 5
    redis_url: str = "redis://localhost:6379/0"
    qwen_api_key: str = ""
    qwen_model: str = "qwen3.6-flash"
    qwen_base_url: str = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    benchmark_volatility_pct: float = 16.0
    gmail_address: str = ""
    gmail_app_password: str = ""
    gmail_recipient: str = ""


settings = Settings()
