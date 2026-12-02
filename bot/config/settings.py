from pydantic import ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    bot_token: str
    bot_admin_id: int | None = None
    app_env: str = "production"
    app_debug: bool = False
    db_path: str = "storage/db/bot.sqlite3"
    xui_panel_host: str
    xui_panel_port: int
    xui_web_base_path: str
    xui_username: str
    xui_pwd: str
    xui_inbound_id: int | None = None
    xui_verify_ssl: bool = False

    @model_validator(mode="before")
    @classmethod
    def validate_startup_environment(cls, values):
        env_names = {
            "bot_token": "BOT_TOKEN",
            "xui_panel_host": "XUI_PANEL_HOST",
            "xui_panel_port": "XUI_PANEL_PORT",
            "xui_web_base_path": "XUI_WEB_BASE_PATH",
            "xui_username": "XUI_USERNAME",
            "xui_pwd": "XUI_PWD",
        }
        invalid = []
        for field_name, env_name in env_names.items():
            value = values.get(field_name)
            normalized = "" if value is None else str(value).strip().lower()
            if (
                normalized == ""
                or normalized.startswith("replace_with")
                or normalized.startswith("your_")
                or normalized.startswith("change_me")
            ):
                invalid.append(env_name)
        if invalid:
            raise ValueError(
                "Missing or unconfigured required environment variables: "
                + ", ".join(invalid)
            )
        return values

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

    @field_validator("xui_panel_port", mode="before")
    @classmethod
    def validate_panel_port(cls, value):
        try:
            port = int(value)
        except (TypeError, ValueError) as exc:
            raise ValueError("XUI_PANEL_PORT must be an integer") from exc
        if not 1 <= port <= 65535:
            raise ValueError("XUI_PANEL_PORT must be between 1 and 65535")
        return port

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

try:
    settings = Settings()
except ValidationError as exc:
    details = []
    for error in exc.errors(include_url=False):
        field = ".".join(str(part) for part in error["loc"])
        details.append(f"{field}: {error['msg']}")
    raise SystemExit(
        "Configuration error:\n- " + "\n- ".join(details)
    ) from exc
