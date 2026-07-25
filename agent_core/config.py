from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Personal Agent Core"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    log_level: str = "INFO"

    database_url: str = "sqlite+aiosqlite:///./data/agent.db"
    sql_echo: bool = False
    default_workspace_id: str = "default"
    default_workspace_name: str = "Personal Agent Vault"
    default_timezone: str = "Asia/Shanghai"

    llm_api_key: str | None = None
    llm_base_url: str | None = "https://api.minimaxi.com/v1"
    llm_model: str = "MiniMax-M3"
    llm_thinking_type: str = "disabled"
    llm_temperature: float = 0.2
    llm_timeout_seconds: float = 90
    agent_max_steps: int = Field(default=6, ge=1, le=20)
    agent_recent_messages: int = Field(default=20, ge=1, le=100)

    scheduler_enabled: bool = True
    scheduler_poll_seconds: float = Field(default=5, ge=1)
    daily_overview_time: str = "08:00"
    midday_check_time: str = "12:00"
    evening_check_time: str = "18:00"
    daily_review_time: str = "23:00"
    max_attachment_bytes: int = 20 * 1024 * 1024

    @property
    def resolved_database_url(self) -> str:
        prefix = "sqlite+aiosqlite:///./"
        if self.database_url.startswith(prefix):
            relative = self.database_url.removeprefix(prefix)
            return f"sqlite+aiosqlite:///{(PROJECT_ROOT / relative).as_posix()}"
        return self.database_url

    @property
    def data_dir(self) -> Path:
        return PROJECT_ROOT / "data"


@lru_cache
def get_settings() -> Settings:
    return Settings()
