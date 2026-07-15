from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "cross-border-litigation-radar"
    app_env: str = "dev"
    database_url: str = "sqlite:///./data/dev.sqlite3"

    jwt_secret: str = "change-me-in-prod"
    jwt_expires_hours: int = 24

    courtlistener_token: str = ""
    anthropic_api_key: str = ""
    tianyancha_token: str = ""

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "noreply@radar.local"
    feishu_webhook_url: str = ""
    wecom_webhook_url: str = ""

    frontend_origin: str = "http://localhost:5173"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
