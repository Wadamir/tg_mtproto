from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.admin.commands import (
    handle_admin_system,
    handle_admin_stats,
    handle_admin_users,
)
from bot.repositories.user_repository import UserRepository
from bot.i18n import text


router = Router()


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
    await handle_admin_stats(
        message,
        user_repository,
        required_role="moderator",
    )


@router.message(F.text)
async def handle_moderator_text_menu(
    message: Message,
    user_repository: UserRepository,
) -> None:
    user = user_repository.get(message.from_user.id)
    language = user["language"] if user else "ru"
    if message.text == text(language, "command_system"):
        await handle_moderator_system(message, user_repository)
    elif message.text == text(language, "command_users"):
        await handle_moderator_users(message, user_repository)
    elif message.text == text(language, "command_stats"):
        await handle_moderator_stats(message, user_repository)
