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

    def get(self, telegram_id: int) -> dict | None:
        with self.database._connect() as connection:
            row = connection.execute(
                "SELECT * FROM users WHERE telegram_id = ?",
                (telegram_id,),
            ).fetchone()
        return dict(row) if row else None

    def save_vpn_registration(
        self,
        telegram_id: int,
        xui_inbound_id: int,
        xui_client_id: str,
        qr_payload: str,
        qr_image_path: str,
        issued_at: str,
    ) -> dict:
        return self.database.save_vpn_registration(
            telegram_id=telegram_id,
            xui_inbound_id=xui_inbound_id,
            xui_client_id=xui_client_id,
            qr_payload=qr_payload,
            qr_image_path=qr_image_path,
            issued_at=issued_at,
        )