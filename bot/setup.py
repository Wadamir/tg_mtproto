import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties

from bot.config.settings import settings
from bot.db.db import Database
from bot.handlers.callbacks import router as callbacks_router
from bot.handlers.commands import router as commands_router
from bot.repositories.user_repository import UserRepository


logger = logging.getLogger(__name__)


def setup_bot() -> tuple[Bot, Dispatcher]:
    bot_properties = DefaultBotProperties(parse_mode="HTML")
    bot = Bot(token=settings.bot_token, default=bot_properties)
    dp = Dispatcher()

    database = Database(settings.db_path)
    database.initialize()
    logger.info("Database initialized at %s [success]", settings.db_path)
    user_repository = UserRepository(database)

    dp.workflow_data.update(user_repository=user_repository)

    dp.include_router(commands_router)
    dp.include_router(callbacks_router)
    logger.info("Telegram handlers registered [success]")

    return bot, dp
