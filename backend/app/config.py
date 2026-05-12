from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = f"sqlite:///{Path(__file__).resolve().parent.parent / 'quant_platform.db'}"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    default_starting_cash: float = 100_000.0

    # dev | paper | prod — 用于日志与后续实盘隔离
    app_environment: Literal["dev", "paper", "prod"] = "dev"

    # 若设置非空，则受保护路由需携带请求头 X-API-Key
    api_key: str = ""

    # 浏览器登录（与 API Key 二选一即可通过写操作鉴权，见 deps.write_auth）
    app_login_user: str = ""
    app_login_password: str = ""
    jwt_secret: str = ""
    jwt_expire_minutes: int = 60 * 24

    # ai-hedge-fund 侧车根地址，如 http://127.0.0.1:8000（该服务需提供 POST /hedge-fund/run）
    ai_hedge_fund_base_url: str = ""

    # bars 表：按行 created_at（首次插入时间）删除早于保留期的记录；0 表示不清理、不注册定时任务
    bar_db_retention_days: int = 0
    # 每日执行 bar 清理的 UTC 小时（0–23）；单机可用本地时区理解，此处与 cron 一致按服务器时间
    bar_prune_cron_hour: int = 3
    bar_prune_cron_minute: int = 0
    # AKShare 连续请求间隔（秒），降低被封风险
    akshare_request_delay_seconds: float = 0.25

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def api_key_required(self) -> bool:
        return bool(self.api_key.strip())

    @property
    def login_enabled(self) -> bool:
        return bool(self.app_login_user.strip() and self.app_login_password.strip())

    @property
    def effective_jwt_secret(self) -> str:
        s = (self.jwt_secret or "").strip()
        if s:
            return s
        if self.login_enabled:
            return "dev-only-change-JWT_SECRET-in-production"
        return "unused"


settings = Settings()
