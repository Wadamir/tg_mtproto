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

    @field_validator("mtproto_secret")
    @classmethod
    def validate_mtproto_secret(cls, value: str) -> str:
        """
        Validates that the MTProto secret is a valid 32-character hexadecimal string.
        Used for the official Telegram C++ proxy engine.
        """
        secret = value.strip()

        # Check if the string consists of exactly 32 hexadecimal characters
        if not re.match(r"^[0-9a-fA-F]{32}$", secret):
            raise ValueError(
                "MTProto secret must be exactly a 32-character hexadecimal string."
            )

        return secret

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
