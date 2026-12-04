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
    return is_moderator_id(message.from_user.id)


def is_privileged(message: Message) -> bool:
    if message.from_user is None:
        return False
    return is_privileged_id(message.from_user.id)
