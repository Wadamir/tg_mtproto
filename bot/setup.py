from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties

from bot.config.settings import settings
from bot.services.proxy import ProxyService
from bot.handlers import proxy_router  # Assuming you registered your router here


def setup_bot() -> tuple[Bot, Dispatcher]:
    """
    Factory method to initialize and wire all layers of the Telegram bot.
    Acts as the Composition Root for Light Clean Architecture.
    """
    # 1. Initialize core layers & configurations
    bot_properties = DefaultBotProperties(parse_mode="HTML")
    bot = Bot(token=settings.bot_token, default=bot_properties)
    dp = Dispatcher()

    # 2. Instantiate Business Logic services
    proxy_service = ProxyService(
        server_ip=settings.server_public_ip,
        port=settings.mtproto_port,
        secret=settings.mtproto_secret,
    )

    # 3. Wire dependencies into the Dispatcher workflow data
    # This makes proxy_service available as an argument in any handler
    dp.workflow_data.update(proxy_service=proxy_service)

    # 4. Include routers
    dp.include_router(proxy_router.router)

    return bot, dp
