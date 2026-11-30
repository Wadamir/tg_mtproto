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
        Validates that the MTProto secret is a correct Fake TLS hex string.
        It must start with 'ee' and contain only valid hexadecimal characters.
        The minimum length for 'ee' + 32 hex chars + encoded domain is 36+ chars.
        """
        # Clean the input from any accidental whitespaces
        secret = value.strip()

        # Check if the secret starts with 'ee'
        if not secret.startswith("ee"):
            raise ValueError(
                "MTProto Fake TLS secret must start with 'ee' prefix "
                "for proper traffic emulation."
            )

        # Validate that the entire string consists of lowercase hexadecimal characters
        if not re.match(r"^[0-9a-fA-F]+$", secret):
            raise ValueError(
                "MTProto secret must contain only valid hexadecimal characters (0-9, a-f)."
            )

        # A valid Fake TLS secret consists of 'ee' (2 chars) + 32 hex digits (16 bytes)
        # plus the hex-encoded domain name at the end. Minimum length is usually 36+ chars.
        if len(secret) < 36:
            raise ValueError(
                f"MTProto secret is too short ({len(secret)} chars). "
                "It must contain 'ee' prefix, 32 hex digits, and hex-encoded domain."
            )

        return secret

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
