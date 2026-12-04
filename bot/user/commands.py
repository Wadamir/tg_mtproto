from aiogram import F, Router
import logging
import io
from html import escape
from datetime import datetime, timedelta, timezone
import aiohttp
import qrcode
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.filters import StateFilter
from aiogram.filters import Command, CommandStart
from aiogram.types import BufferedInputFile, FSInputFile, Message

from bot.keyboards.main import (
    admin_command_keyboard,
    admin_user_keyboard,
    command_keyboard,
    language_keyboard,
    moderator_command_keyboard,
    moderator_user_keyboard,
    privileged_command_keyboard,
    role_keyboard,
    vpn_extension_keyboard,
    vpn_reissue_keyboard,
    vpn_recreate_keyboard,
    vpn_extension_requests_keyboard,
)
from bot.repositories.user_repository import UserRepository
from bot.services.xui import XUIService, XUIServiceError
from bot.config.settings import settings
from bot.i18n import text
from bot.utils.telegram_retry import retry_telegram_call
from bot.admin.access import is_privileged
from bot.admin.commands import (
    handle_admin_stats,
    handle_admin_system,
    handle_admin_users,
)
from bot.moderator.commands import (
    handle_moderator_stats,
    handle_moderator_system,
    handle_moderator_users,
)


router = Router()
logger = logging.getLogger(__name__)


class AdminMessageStates(StatesGroup):
    waiting = State()


def _registered_language(
    user_repository: UserRepository,
    telegram_id: int,
) -> str:
    user = user_repository.get(telegram_id)
    return user["language"] if user and user["language"] else "en"


def _report_name(row: dict) -> str:
    name = " ".join(
        part
        for part in (row.get("first_name"), row.get("last_name"))
        if part
    )
    if name:
        return escape(name)
    if row.get("username"):
        return "@" + escape(row["username"])
    return escape(str(row.get("telegram_id", "")))


def _ensure_registered(
    message: Message,
    user_repository: UserRepository,
) -> dict:
    user = user_repository.get(message.from_user.id)
    if user:
        return user

    language_code = (message.from_user.language_code or "").lower()
    if language_code.startswith("ru"):
        language = "ru"
    elif language_code.startswith("ba"):
        language = "ba"
    else:
        language = "en"
    registered_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    return user_repository.save(
        telegram_id=message.from_user.id,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        username=message.from_user.username,
        registered_at=registered_at,
        language=language,
    )


def _vpn_registration_expiry(registration: dict) -> datetime | None:
    try:
        if registration.get("expires_at"):
            return datetime.strptime(
                registration["expires_at"],
                "%Y-%m-%d %H:%M:%S UTC",
            ).replace(tzinfo=timezone.utc)
        issued_at = datetime.strptime(
            registration["issued_at"],
            "%Y-%m-%d %H:%M:%S UTC",
        ).replace(tzinfo=timezone.utc)
        return issued_at + timedelta(days=settings.vpn_duration_days)
    except (KeyError, TypeError, ValueError):
        return None


def _vpn_qr_image(
    registration: dict,
    payload_override: str | None = None,
) -> BufferedInputFile | FSInputFile | None:
    payload = payload_override or registration.get("qr_payload")
    if isinstance(payload, str) and payload:
        try:
            buffer = io.BytesIO()
            qr = qrcode.QRCode(
                version=None,
                error_correction=qrcode.constants.ERROR_CORRECT_L,
                box_size=10,
                border=4,
            )
            qr.add_data(payload)
            qr.make(fit=True)
            qr.make_image().save(buffer, format="PNG")
            return BufferedInputFile(
                buffer.getvalue(),
                filename="vpn-qr.png",
            )
        except (ValueError, TypeError, OverflowError) as exc:
            logger.exception(
                "Could not generate VPN QR payload_length=%s",
                len(payload),
            )
            fallback_payload = registration.get("qr_payload")
            if (
                isinstance(fallback_payload, str)
                and fallback_payload
                and fallback_payload != payload
                and len(fallback_payload) <= 2953
            ):
                try:
                    buffer = io.BytesIO()
                    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M)
                    qr.add_data(fallback_payload)
                    qr.make(fit=True)
                    qr.make_image().save(buffer, format="PNG")
                    return BufferedInputFile(
                        buffer.getvalue(),
                        filename="vpn-qr.png",
                    )
                except (ValueError, TypeError, OverflowError):
                    pass

    qr_image_path = registration.get("qr_image_path")
    if not isinstance(qr_image_path, str) or not qr_image_path:
        return None
    return FSInputFile(qr_image_path, filename="vpn-qr.png")


def _vpn_xui_service() -> XUIService:
    return XUIService(
        panel_url=settings.xui_panel_url,
        host_header=settings.xui_panel_host_header,
        api_token=settings.xui_api_token,
        username=settings.xui_username,
        password=settings.xui_pwd,
        inbound_id=settings.xui_inbound_id,
        free_group=settings.xui_free_group,
        paid_group=settings.xui_paid_group,
        vip_group=settings.xui_vip_group,
        verify_ssl=settings.xui_verify_ssl,
        limit_hwid=settings.xui_limit_hwid,
    )


@router.message(CommandStart())
async def handle_start(
    message: Message,
    user_repository: UserRepository,
    state: FSMContext,
) -> None:
    await state.clear()
    visited_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    user_repository.record_visit(
        telegram_id=message.from_user.id,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        username=message.from_user.username,
        visited_at=visited_at,
    )

    existing_user = user_repository.get(message.from_user.id)
    user = existing_user
    if user:
        language = user["language"]
        if user["first_name"] and user["last_name"]:
            name = f"{user['first_name']} {user['last_name']}"
        elif user["first_name"]:
            name = user["first_name"]
        elif message.from_user.username:
            name = f"@{message.from_user.username}"
        else:
            name = str(message.from_user.id)

        welcome_text = text(language, "welcome_back", name=name)
        if settings.bot_admin_id == message.from_user.id:
            welcome_text += "\n\n" + text(language, "admin_available_commands")

        await retry_telegram_call(
            lambda: message.answer(
                welcome_text,
                reply_markup=(
                    admin_command_keyboard(language)
                    if user.get("active_role") == "admin"
                    and settings.bot_admin_id == message.from_user.id
                    else moderator_command_keyboard(language)
                    if user.get("active_role") == "moderator"
                    and message.from_user.id in settings.bot_moderator_ids
                    else admin_user_keyboard(language)
                    if settings.bot_admin_id == message.from_user.id
                    else moderator_user_keyboard(language)
                    if message.from_user.id in settings.bot_moderator_ids
                    else command_keyboard(language)
                ),
            ),
        )
        if settings.bot_admin_id == message.from_user.id:
            active_role = user.get("active_role", "user")
            roles = ["user"]
            if message.from_user.id in settings.bot_moderator_ids:
                roles.append("moderator")
            if settings.bot_admin_id == message.from_user.id:
                roles.append("admin")
            await message.answer(
                text(language, "role_switch_title"),
                reply_markup=role_keyboard(language, active_role, roles),
            )
        return

    _ensure_registered(message, user_repository)
    await message.answer(
        text("en", "language_prompt"),
        reply_markup=language_keyboard(),
    )


async def handle_register(
    message: Message,
    user_repository: UserRepository,
    telegram_id: int | None = None,
) -> None:
    owner_id = telegram_id if telegram_id is not None else message.from_user.id
    user = user_repository.get(owner_id)
    if user is None:
        user = _ensure_registered(message, user_repository)
        owner_id = user["telegram_id"]

    issued_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    xui = XUIService(
        panel_url=settings.xui_panel_url,
        host_header=settings.xui_panel_host_header,
        api_token=settings.xui_api_token,
        username=settings.xui_username,
        password=settings.xui_pwd,
        inbound_id=settings.xui_inbound_id,
        free_group=settings.xui_free_group,
        paid_group=settings.xui_paid_group,
        vip_group=settings.xui_vip_group,
        verify_ssl=settings.xui_verify_ssl,
        limit_hwid=settings.xui_limit_hwid,
    )

    try:
        registration = await xui.create_registration(
            telegram_id=owner_id,
            first_name=user["first_name"],
            last_name=user["last_name"],
            username=user["username"],
            registered_at=user["registered_at"],
            storage_path=settings.db_path,
            issued_at=issued_at,
            duration_days=settings.vpn_duration_days,
        )
        saved = user_repository.save_vpn_registration(
            telegram_id=owner_id,
            xui_inbound_id=registration["xui_inbound_id"],
            xui_client_id=registration["xui_client_id"],
            qr_payload=registration["qr_payload"],
            qr_image_path=registration["qr_image_path"],
            issued_at=issued_at,
            expires_at=registration["expires_at"],
        )
    except (XUIServiceError, aiohttp.ClientError, TimeoutError):
        logger.exception("Could not register VPN for Telegram user %s", owner_id)
        await message.answer(text(user["language"], "vpn_register_error"))
        return

    image = _vpn_qr_image(saved)
    if image is None:
        logger.error("QR image could not be generated for Telegram user %s", owner_id)
        await message.answer(text(user["language"], "vpn_register_error"))
        return

    await message.answer_photo(
        photo=image,
        caption=text(
            user["language"],
            "vpn_issued",
            issued_at=saved["issued_at"],
            duration_days=settings.vpn_duration_days,
            expires_at=saved["expires_at"],
        )
        + "\n\n"
        + text(user["language"], "vpn_usage_short"),
    )


@router.message(Command("help"))
async def handle_help(
    message: Message,
    user_repository: UserRepository,
) -> None:
    user = _ensure_registered(message, user_repository)
    await message.answer(text(user["language"], "vpn_help"))
