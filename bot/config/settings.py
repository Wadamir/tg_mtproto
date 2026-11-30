import re
from pydantic import field_validator
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    bot_token: str
    bot_admin_id: int | None = None
    app_env: str = "production"
    app_debug: bool = False
    db_path: str = "storage/db/bot.sqlite3"
    
    # MTProto configuration fields
    mtproto_port: int = 443
    mtproto_secret: str
    server_public_ip: str
    tls_domain: str | None = None

    @field_validator("mtproto_secret")
    @classmethod
    def validate_mtproto_secret(cls, value: str) -> str:
        """Validates that the MTProto secret string is stripped."""
        return value.strip()

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"  # .env is shared with the proxy container

settings = Settings()
