from aiogram import Router
import logging
from datetime import datetime, timezone
import aiohttp
from aiogram.filters import Command, CommandStart
from aiogram.types import BufferedInputFile, Message
from bot.keyboards.main import language_keyboard
from bot.repositories.user_repository import UserRepository
from bot.services.xui import XUIService, XUIServiceError
from bot.config.settings import settings
from bot.i18n import text


router = Router()
logger = logging.getLogger(__name__)


@router.message(CommandStart())
async def handle_start(message: Message) -> None:
    await message.answer(
        text("en", "language_prompt"),
        reply_markup=language_keyboard(),
    )


@router.message(Command("register"))
async def handle_register(
    message: Message,
    user_repository: UserRepository,
) -> None:
    user = user_repository.get(message.from_user.id)
    if user is None:
        language_code = message.from_user.language_code or ""
        language = "ru" if language_code.startswith("ru") else "en"
        await message.answer(text(language, "choose_language_first"))
        return

    issued_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    xui = XUIService(
        panel_url=settings.xui_panel_url,
        host_header=settings.xui_panel_host_header,
        api_token=settings.xui_api_token,
        username=settings.xui_username,
        password=settings.xui_pwd,
        inbound_id=settings.xui_inbound_id,
        verify_ssl=settings.xui_verify_ssl,
    )

    try:
        registration = await xui.create_registration(
            telegram_id=message.from_user.id,
            first_name=user["first_name"],
            storage_path=settings.db_path,
            issued_at=issued_at,
        )
        saved = user_repository.save_vpn_registration(
            telegram_id=message.from_user.id,
            xui_inbound_id=registration["xui_inbound_id"],
            xui_client_id=registration["xui_client_id"],
            qr_payload=registration["qr_payload"],
            qr_image_path=registration["qr_image_path"],
            issued_at=issued_at,
        )
    except (XUIServiceError, aiohttp.ClientError, TimeoutError):
        logger.exception("Could not register VPN for Telegram user %s", message.from_user.id)
        await message.answer(text(user["language"], "vpn_register_error"))
        return

    with open(saved["qr_image_path"], "rb") as qr_file:
        image = BufferedInputFile(qr_file.read(), filename="vpn-qr.png")

    await message.answer_photo(
        photo=image,
        caption=(
            text(
                user["language"],
                "vpn_issued",
                telegram_id=saved["telegram_id"],
                issued_at=saved["issued_at"],
                inbound_id=saved["xui_inbound_id"],
                client_id=saved["xui_client_id"],
            )
        ),
    )