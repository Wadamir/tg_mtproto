from aiogram import F, Router
import logging
from datetime import datetime, timedelta, timezone
import aiohttp
from aiogram.filters import Command, CommandStart
from aiogram.types import BufferedInputFile, Message

from bot.keyboards.main import (
    command_keyboard,
    language_keyboard,
    privileged_command_keyboard,
    role_keyboard,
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


def _registered_language(
    user_repository: UserRepository,
    telegram_id: int,
) -> str:
    user = user_repository.get(telegram_id)
    return user["language"] if user and user["language"] else "en"


@router.message(CommandStart())
async def handle_start(
    message: Message,
    user_repository: UserRepository,
) -> None:
    visited_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    user_repository.record_visit(
        telegram_id=message.from_user.id,
        first_name=message.from_user.first_name,
        last_name=message.from_user.last_name,
        username=message.from_user.username,
        visited_at=visited_at,
    )

    user = user_repository.get(message.from_user.id)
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
        if (
            settings.bot_admin_id == message.from_user.id
            or message.from_user.id in settings.bot_moderator_ids
        ):
            welcome_text += "\n\n" + text(language, "admin_available_commands")

        await retry_telegram_call(
            lambda: message.answer(
                welcome_text,
                reply_markup=(
                    privileged_command_keyboard(language)
                    if (
                        user.get("active_role") in ("admin", "moderator")
                        and (
                            settings.bot_admin_id == message.from_user.id
                            or message.from_user.id in settings.bot_moderator_ids
                        )
                    )
                    else command_keyboard(language)
                ),
            ),
        )
        if (
            settings.bot_admin_id == message.from_user.id
            or message.from_user.id in settings.bot_moderator_ids
        ):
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
            registered_at=user["registered_at"],
            storage_path=settings.db_path,
            issued_at=issued_at,
            duration_days=settings.vpn_duration_days,
        )
        saved = user_repository.save_vpn_registration(
            telegram_id=message.from_user.id,
            xui_inbound_id=registration["xui_inbound_id"],
            xui_client_id=registration["xui_client_id"],
            qr_payload=registration["qr_payload"],
            qr_image_path=registration["qr_image_path"],
            issued_at=issued_at,
            expires_at=registration["expires_at"],
        )
    except (XUIServiceError, aiohttp.ClientError, TimeoutError):
        logger.exception("Could not register VPN for Telegram user %s", message.from_user.id)
        await message.answer(text(user["language"], "vpn_register_error"))
        return

    with open(saved["qr_image_path"], "rb") as qr_file:
        image = BufferedInputFile(qr_file.read(), filename="vpn-qr.png")

    await message.answer_photo(
        photo=image,
        caption=text(
            user["language"],
            "vpn_issued",
            telegram_id=saved["telegram_id"],
            issued_at=saved["issued_at"],
            inbound_id=saved["xui_inbound_id"],
            client_id=saved["xui_client_id"],
        ),
    )


@router.message(Command("status"))
async def handle_status(
    message: Message,
    user_repository: UserRepository,
) -> None:
    user = user_repository.get(message.from_user.id)
    if user is None:
        language_code = message.from_user.language_code or ""
        language = "ru" if language_code.startswith("ru") else "en"
        await message.answer(text(language, "choose_language_first"))
        return

    registration = user_repository.latest_vpn_registration(message.from_user.id)
    if registration is None:
        await message.answer(text(user["language"], "vpn_status_none"))
        return

    try:
        if registration["expires_at"]:
            expires_at = datetime.strptime(
                registration["expires_at"],
                "%Y-%m-%d %H:%M:%S UTC",
            ).replace(tzinfo=timezone.utc)
        else:
            issued_at = datetime.strptime(
                registration["issued_at"],
                "%Y-%m-%d %H:%M:%S UTC",
            ).replace(tzinfo=timezone.utc)
            expires_at = issued_at + timedelta(days=settings.vpn_duration_days)
        remaining = expires_at - datetime.now(timezone.utc)
    except (KeyError, TypeError, ValueError):
        remaining = timedelta(0)

    if remaining.total_seconds() <= 0:
        await message.answer(
            text(
                user["language"],
                "vpn_status_expired",
                issued_at=registration["issued_at"],
            )
        )
        return

    total_hours = int(remaining.total_seconds() // 3600)
    await message.answer(
        text(
            user["language"],
            "vpn_status",
            expires_at=expires_at.strftime("%Y-%m-%d %H:%M:%S UTC"),
            days=total_hours // 24,
            hours=total_hours % 24,
        )
    )


@router.message(F.text)
async def handle_text_menu(
    message: Message,
    user_repository: UserRepository,
) -> None:
    user = user_repository.get(message.from_user.id)
    language = user["language"] if user else "en"

    if message.text == text(language, "command_help"):
        await message.answer(text(language, "vpn_help"))
        return

    if message.text == text(language, "command_qr"):
        if user is None:
            await message.answer(text(language, "choose_language_first"))
            return
        registration = user_repository.latest_vpn_registration(message.from_user.id)
        if registration and registration["qr_image_path"]:
            try:
                with open(registration["qr_image_path"], "rb") as qr_file:
                    image = BufferedInputFile(qr_file.read(), filename="vpn-qr.png")
                await message.answer_photo(photo=image)
                return
            except FileNotFoundError:
                pass
        await handle_register(message, user_repository)
        return

    active_role = user.get("active_role", "user") if user else "user"
    if is_privileged(message) and active_role in ("admin", "moderator"):
        if message.text == text(language, "command_system"):
            if active_role == "admin":
                await handle_admin_system(message, user_repository, "admin")
            else:
                await handle_moderator_system(message, user_repository)
            return
        if message.text == text(language, "command_users"):
            if active_role == "admin":
                await handle_admin_users(message, user_repository, "admin")
            else:
                await handle_moderator_users(message, user_repository)
            return
        if message.text == text(language, "command_stats"):
            if active_role == "admin":
                await handle_admin_stats(message, user_repository, "admin")
            else:
                await handle_moderator_stats(message, user_repository)
            return

    role_labels = {
        text(language, "role_user"): "user",
        text(language, "role_moderator"): "moderator",
        text(language, "role_admin"): "admin",
    }
    role = role_labels.get(message.text)
    if role:
        available = ["user"]
        if message.from_user.id in settings.bot_moderator_ids:
            available.append("moderator")
        if settings.bot_admin_id == message.from_user.id:
            available.append("admin")
        if role not in available:
            await message.answer(text(language, "admin_access_denied"))
            return
        user_repository.set_active_role(message.from_user.id, role)
        await message.answer(
            text(
                language,
                "role_changed",
                role=text(language, f"role_{role}"),
            ),
            reply_markup=(
                privileged_command_keyboard(language)
                if role in ("admin", "moderator")
                else command_keyboard(language)
            ),
        )


@router.message(F.text.startswith("/"))
async def handle_unknown_command(
    message: Message,
    user_repository: UserRepository,
) -> None:
    language = _registered_language(
        user_repository,
        message.from_user.id,
    )
    await message.answer(text(language, "invalid_command"))
