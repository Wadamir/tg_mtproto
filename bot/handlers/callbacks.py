from datetime import datetime, timezone
from html import escape

from aiogram import F, Router
from aiogram.types import CallbackQuery

from bot.repositories.user_repository import UserRepository
from bot.i18n import language_codes, text
from bot.config.settings import settings


router = Router()


@router.callback_query(F.data.startswith("language_"))
async def handle_language(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None:
        await callback.answer()
        return

    language = callback.data.removeprefix("language_")
    if language not in language_codes():
        await callback.answer(text("en", "invalid_language"))
        return
    registered_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    user = user_repository.save(
        telegram_id=callback.from_user.id,
        first_name=callback.from_user.first_name,
        last_name=callback.from_user.last_name,
        username=callback.from_user.username,
        registered_at=registered_at,
        language=language,
    )

    first_name = escape(user["first_name"]) if user["first_name"] else None
    last_name = escape(user["last_name"]) if user["last_name"] else None

    confirmation = text(
        language,
        "language_saved",
        telegram_id=user["telegram_id"],
        first_name=first_name or text(language, "not_specified"),
        last_name=last_name or text(language, "not_specified"),
        registered_at=user["registered_at"],
        selected_language=text(language, "language_name"),
    )
    confirmation += "\n\n" + text(language, "available_commands")
    if (
        settings.bot_admin_id == callback.from_user.id
        or callback.from_user.id in settings.bot_moderator_ids
    ):
        confirmation += "\n\n" + text(language, "admin_available_commands")

    await callback.message.edit_text(confirmation)
    await callback.answer()