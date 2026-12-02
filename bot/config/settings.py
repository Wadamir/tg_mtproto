from pydantic import field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    bot_token: str
    bot_admin_id: int | None = None
    app_env: str = "production"
    app_debug: bool = False
    db_path: str = "storage/db/bot.sqlite3"
    xui_panel_host: str = "127.0.0.1"
    xui_panel_port: int = 8443
    xui_web_base_path: str = ""
    xui_username: str
    xui_pwd: str
    xui_inbound_id: int | None = None
    xui_verify_ssl: bool = False

    @field_validator("bot_admin_id", mode="before")
    @classmethod
    def empty_admin_id(cls, value):
        if value in ("", None):
            return None
        return value

    @property
    def xui_panel_url(self) -> str:
        base_path = self.xui_web_base_path.strip().strip("/")
        path = f"/{base_path}/" if base_path else "/"
        return f"https://{self.xui_panel_host}:{self.xui_panel_port}{path}"

    @field_validator("xui_panel_host")
    @classmethod
    def validate_local_panel_host(cls, value: str) -> str:
        if value not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("XUI_PANEL_HOST must point only to the local server")
        return value

    @field_validator("xui_inbound_id", mode="before")
    @classmethod
    def empty_inbound_id(cls, value):
        if value in ("", None):
            return None
        return value

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

settings = Settings()
