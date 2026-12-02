from bot.db.db import Database


class UserRepository:
    def __init__(self, database: Database):
        self.database = database

    def save(
        self,
        telegram_id: int,
        first_name: str | None,
        last_name: str | None,
        registered_at: str,
        language: str,
    ) -> dict:
        return self.database.save_user(
            telegram_id=telegram_id,
            first_name=first_name,
            last_name=last_name,
            registered_at=registered_at,
            language=language,
        )