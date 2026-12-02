from aiogram.types import Message

from bot.config.settings import settings


def is_privileged(message: Message) -> bool:
    telegram_id = message.from_user.id
    return (
        settings.bot_admin_id is not None
        and telegram_id == settings.bot_admin_id
    ) or telegram_id in settings.bot_moderator_ids
