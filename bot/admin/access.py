from aiogram.types import Message

from bot.config.settings import settings


def is_admin_id(telegram_id: int) -> bool:
    return (
        settings.bot_admin_id is not None
        and telegram_id == settings.bot_admin_id
    )


def is_moderator_id(telegram_id: int) -> bool:
    return telegram_id in settings.bot_moderator_ids


def is_privileged_id(telegram_id: int) -> bool:
    return is_admin_id(telegram_id) or is_moderator_id(telegram_id)


def is_admin_message(message: Message) -> bool:
    if message.from_user is None:
        return False
    return is_admin_id(message.from_user.id)


def is_moderator_message(message: Message) -> bool:
    if message.from_user is None:
        return False
    telegram_id = message.from_user.id
    return (
        is_moderator_id(telegram_id)
        and not is_admin_id(telegram_id)
    )


def is_privileged(message: Message) -> bool:
    if message.from_user is None:
        return False
    return is_privileged_id(message.from_user.id)


def effective_role(user: dict | None, telegram_id: int) -> str:
    if user is None:
        return "user"
    stored_role = user.get("active_role", "user")
    if stored_role == "admin" and is_admin_id(telegram_id):
        return "admin"
    if stored_role == "moderator" and is_moderator_id(telegram_id):
        return "moderator"
    return "user"
