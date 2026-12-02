from datetime import datetime, timezone
from html import escape

from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.repositories.user_repository import UserRepository


router = Router()


@router.callback_query(F.data.in_(("language_ru", "language_en")))
async def handle_language(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None:
        await callback.answer()
        return

    language = "ru" if callback.data == "language_ru" else "en"
    registered_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    user = user_repository.save(
        telegram_id=callback.from_user.id,
        first_name=callback.from_user.first_name,
        last_name=callback.from_user.last_name,
        registered_at=registered_at,
        language=language,
    )

    first_name = escape(user["first_name"]) if user["first_name"] else None
    last_name = escape(user["last_name"]) if user["last_name"] else None

    if language == "ru":
        text = (
            "Данные сохранены:\n\n"
            f"ID: <code>{user['telegram_id']}</code>\n"
            f"Имя: {first_name or 'Не указано'}\n"
            f"Фамилия: {last_name or 'Не указано'}\n"
            f"Дата регистрации: {user['registered_at']}\n"
            "Язык: Русский"
        )
    else:
        text = (
            "Data saved:\n\n"
            f"ID: <code>{user['telegram_id']}</code>\n"
            f"First name: {first_name or 'Not specified'}\n"
            f"Last name: {last_name or 'Not specified'}\n"
            f"Registration date: {user['registered_at']}\n"
            "Language: English"
        )

    await callback.message.edit_text(text)
    await callback.answer()