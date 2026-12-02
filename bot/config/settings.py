from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    bot_token: str
    bot_admin_id: int | None = None
    app_env: str = "production"
    app_debug: bool = False
    db_path: str = "storage/db/bot.sqlite3"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

settings = Settings()
