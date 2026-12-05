from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message
from datetime import datetime, timezone

from bot.admin.access import is_moderator_message
from bot.admin.commands import (
    handle_admin_system,
    handle_admin_users,
)
from bot.config.settings import settings
from bot.repositories.user_repository import UserRepository
from bot.i18n import text


router = Router()
router.message.filter(is_moderator_message)


@router.message(Command("system"))
async def handle_moderator_system(
    message: Message,
    user_repository: UserRepository,
) -> None:
    await handle_admin_system(message, user_repository, "moderator")


@router.message(Command("users"))
async def handle_moderator_users(
    message: Message,
    user_repository: UserRepository,
) -> None:
    await handle_admin_users(
        message,
        user_repository,
        required_role="moderator",
    )


@router.message(Command("stats"))
async def handle_moderator_stats(
    message: Message,
    user_repository: UserRepository,
) -> None:
    if (
        message.from_user.id not in settings.bot_moderator_ids
        and message.from_user.id != settings.bot_admin_id
    ):
        await message.answer(text("en", "admin_access_denied"))
        return

    user = user_repository.get(message.from_user.id)
    language = user["language"] if user else "en"
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    stats = user_repository.moderator_stats(now)
    await message.answer(
        text(
            language,
            "moderator_stats",
            registered_today=stats["registered_today"],
            total_users=stats["total_users"],
            qr_today=stats["qr_today"],
            total_qr=stats["total_qr"],
            active_qr=stats["active_qr"],
            expired_qr=stats["expired_qr"],
        )
    )
