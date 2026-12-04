import logging
from datetime import datetime, timedelta, timezone
from html import escape

import aiohttp
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.filters import StateFilter
from aiogram.types import Message

from bot.admin.access import is_privileged
from bot.admin.commands import (
    handle_admin_stats,
    handle_admin_system,
    handle_admin_users,
)
from bot.config.settings import settings
from bot.i18n import text
from bot.keyboards.main import (
    admin_command_keyboard,
    admin_user_keyboard,
    command_keyboard,
    language_keyboard,
    moderator_command_keyboard,
    moderator_user_keyboard,
    vpn_extension_keyboard,
    vpn_recreate_keyboard,
    vpn_reissue_keyboard,
    vpn_extension_requests_keyboard,
)
from bot.moderator.commands import (
    handle_moderator_stats,
    handle_moderator_system,
    handle_moderator_users,
)
from bot.repositories.user_repository import UserRepository
from bot.services.report_service import ReportService
from bot.services.xui import XUIService, XUIServiceError
from bot.utils.telegram_retry import retry_telegram_call
from bot.user.commands import (
    AdminMessageStates,
    _ensure_registered,
    _vpn_qr_image,
    _vpn_registration_expiry,
    handle_register,
    handle_start,
)


router = Router()
logger = logging.getLogger(__name__)


@router.message(StateFilter(AdminMessageStates.waiting), F.text)
async def handle_admin_message(
    message: Message,
    user_repository: UserRepository,
    state: FSMContext,
) -> None:
    user = user_repository.get(message.from_user.id)
    language = user["language"] if user else "en"

    if message.text and message.text.strip() == "/start":
        await state.clear()
        await handle_start(message, user_repository, state)
        return

    text_value = (message.text or "").strip()
    if not text_value or len(text_value) > 4000:
        await message.answer(text(language, "admin_message_invalid"))
        return

    if user is None:
        await state.clear()
        await message.answer(text(language, "choose_language_first"))
        return

    latest_support = user_repository.latest_support_message(message.from_user.id)
    if latest_support:
        try:
            last_sent = datetime.strptime(
                latest_support["created_at"],
                "%Y-%m-%d %H:%M:%S UTC",
            ).replace(tzinfo=timezone.utc)
            now = datetime.now(timezone.utc)
            available_at = last_sent + timedelta(hours=1)
            if available_at > now:
                remaining = available_at - now
                hours, remainder = divmod(int(remaining.total_seconds()), 3600)
                minutes = remainder // 60
                wait_text = f"{hours} ч {minutes} мин" if hours else f"{minutes} мин"
                await message.answer(
                    text(language, "support_rate_limited", remaining=wait_text)
                )
                return
        except (KeyError, TypeError, ValueError):
            pass

    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    try:
        saved = user_repository.save_support_message(
            telegram_id=message.from_user.id,
            first_name=message.from_user.first_name,
            last_name=message.from_user.last_name,
            username=message.from_user.username,
            message=text_value,
            created_at=created_at,
        )
    except ValueError:
        await message.answer(text(language, "admin_message_invalid"))
        return

    await state.clear()
    await message.answer(text(language, "admin_message_saved"))

    if settings.bot_admin_id is not None:
        name_parts = [
            escape(part)
            for part in (saved["first_name"], saved["last_name"])
            if part
        ]
        name = " ".join(name_parts)
        if not name:
            name = f"@{escape(saved['username'])}" if saved["username"] else str(saved["telegram_id"])
        username = f"@{escape(saved['username'])}" if saved["username"] else text(language, "not_specified")
        await retry_telegram_call(
            lambda: message.bot.send_message(
                chat_id=settings.bot_admin_id,
                text=text(
                    language,
                    "admin_message_notification",
                    name=name,
                    telegram_id=saved["telegram_id"],
                    username=username,
                    created_at=saved["created_at"],
                    message=escape(saved["message"]),
                ),
            )
        )


@router.message(F.text)
async def handle_text_menu(
    message: Message,
    user_repository: UserRepository,
    xui_service: XUIService,
    state: FSMContext,
) -> None:
    if message.successful_payment is not None:
        return
    user = _ensure_registered(message, user_repository)
    language = user["language"] if user else "en"

    if message.text == text(language, "command_language"):
        await message.answer(
            text(language, "language_prompt"),
            reply_markup=language_keyboard(),
        )
        return

    if message.text == text(language, "command_help"):
        await message.answer(text(language, "vpn_help"))
        return

    if message.text == text(language, "command_donate"):
        if user is None:
            await message.answer(text(language, "choose_language_first"))
            return
        from bot.keyboards.main import donate_keyboard
        await message.answer(
            text(language, "donate_description"),
            reply_markup=donate_keyboard(language),
        )
        return

    if message.text == text(language, "command_admin_message"):
        if user is None:
            await message.answer(text(language, "choose_language_first"))
            return
        latest_support = user_repository.latest_support_message(message.from_user.id)
        if latest_support:
            try:
                last_sent = datetime.strptime(
                    latest_support["created_at"],
                    "%Y-%m-%d %H:%M:%S UTC",
                ).replace(tzinfo=timezone.utc)
                now = datetime.now(timezone.utc)
                available_at = last_sent + timedelta(hours=1)
                if available_at > now:
                    remaining = available_at - now
                    hours, remainder = divmod(int(remaining.total_seconds()), 3600)
                    minutes = remainder // 60
                    wait_text = f"{hours} ч {minutes} мин" if hours else f"{minutes} мин"
                    await message.answer(
                        text(
                            language,
                            "support_rate_limited",
                            remaining=wait_text,
                        )
                    )
                    return
            except (KeyError, TypeError, ValueError):
                pass
        await state.set_state(AdminMessageStates.waiting)
        await message.answer(
            text(language, "admin_message_prompt")
            + "\n"
            + text(language, "admin_message_cancel_hint")
        )
        return

    if message.text == text(language, "command_vpn"):
        if user is None:
            user = _ensure_registered(message, user_repository)
            language = user["language"]
        registration = user_repository.latest_vpn_registration(message.from_user.id)
        if registration and registration["qr_image_path"]:
            expires_at = None
            xui_state_loaded = False
            client_found = False
            xui_lookup_failed = False
            live_payload = None
            try:
                client = await xui_service.get_client_state(
                    registration["xui_client_id"],
                    message.from_user.id,
                )
                xui_state_loaded = True
                if client is not None:
                    client_found = True
                    email = str(
                        client.get("email")
                        or client.get("subId")
                        or client.get("sub_id")
                        or ""
                    ).strip()
                    if email:
                        try:
                            links = await xui_service.get_client_links(email)
                            if links:
                                live_payload = links[0]
                                user_repository.update_vpn_qr_payload(
                                    registration["id"],
                                    live_payload,
                                )
                        except (XUIServiceError, aiohttp.ClientError, TimeoutError):
                            logger.exception(
                                "Could not refresh QR payload for Telegram user %s",
                                message.from_user.id,
                            )
                    if not bool(client.get("enable", True)):
                        expires_at = datetime.now(timezone.utc)
                        expires_at = expires_at - timedelta(seconds=1)
                    else:
                        expiry_time = int(client.get("expiryTime", 0) or 0)
                        if expiry_time > 0:
                            expires_at = datetime.fromtimestamp(
                                expiry_time / 1000,
                                timezone.utc,
                            )
                            expires_at_text = expires_at.strftime(
                                "%Y-%m-%d %H:%M:%S UTC"
                            )
                            user_repository.sync_vpn_registration_expiry(
                                registration["id"],
                                expires_at_text,
                            )
                        else:
                            expires_at = datetime.max.replace(tzinfo=timezone.utc)
                else:
                    expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            except (XUIServiceError, aiohttp.ClientError, TimeoutError):
                xui_lookup_failed = True
                logger.exception(
                    "Could not refresh VPN expiry for Telegram user %s",
                    message.from_user.id,
                )

            if not xui_state_loaded and expires_at is None:
                expires_at = _vpn_registration_expiry(registration)
            if expires_at is not None and expires_at > datetime.now(timezone.utc):
                image = _vpn_qr_image(registration, live_payload)
                if image is not None:
                    now = datetime.now(timezone.utc)
                    remaining_seconds = (expires_at - now).total_seconds()
                    reply_markup = None
                    latest_extension = user_repository.latest_extension_request(
                        message.from_user.id
                    )
                    latest_extension_at = None
                    decline_available_at = None
                    if latest_extension:
                        try:
                            latest_extension_at = datetime.strptime(
                                latest_extension["requested_at"],
                                "%Y-%m-%d %H:%M:%S UTC",
                            ).replace(tzinfo=timezone.utc)
                        except (KeyError, TypeError, ValueError):
                            pass
                        if latest_extension["status"] == "declined":
                            try:
                                declined_at = datetime.strptime(
                                    latest_extension["handled_at"],
                                    "%Y-%m-%d %H:%M:%S UTC",
                                ).replace(tzinfo=timezone.utc)
                                decline_available_at = declined_at + timedelta(hours=24)
                            except (KeyError, TypeError, ValueError):
                                pass
                    if remaining_seconds < 86400:
                        if (
                            decline_available_at is not None
                            and decline_available_at > now
                        ):
                            reply_markup = None
                        elif (
                            latest_extension is None
                            or latest_extension["status"] == "approved"
                            or latest_extension_at is None
                            or latest_extension_at + timedelta(hours=1) <= now
                        ):
                            reply_markup = vpn_extension_keyboard(language)
                        else:
                            reply_markup = None
                    elif remaining_seconds >= 86400:
                        latest_reissue = user_repository.latest_reissue_request(
                            message.from_user.id
                        )
                        if latest_reissue is None or latest_reissue["status"] != "pending":
                            reply_markup = vpn_reissue_keyboard(language)
                        else:
                            reply_markup = None
                    if remaining_seconds >= 365 * 86400:
                        caption = text(language, "vpn_status_long")
                    else:
                        caption = text(
                            language,
                            "vpn_status",
                            expires_at=expires_at.strftime("%Y-%m-%d %H:%M:%S UTC"),
                            days=int(remaining_seconds // 86400),
                            hours=int((remaining_seconds % 86400) // 3600),
                            minutes=int((remaining_seconds % 3600) // 60),
                        )
                    caption += "\n\n" + text(language, "vpn_help_link")
                    if (
                        decline_available_at is not None
                        and decline_available_at > now
                    ):
                        remaining = decline_available_at - now
                        hours, remainder = divmod(int(remaining.total_seconds()), 3600)
                        minutes = remainder // 60
                        caption += "\n\n" + text(
                            language,
                            "vpn_extension_declined_wait",
                            remaining=f"{hours} ч {minutes} мин",
                        )
                    if (
                        remaining_seconds < 86400
                        and latest_extension is not None
                        and latest_extension["status"] != "approved"
                        and latest_extension_at is not None
                    ):
                        if latest_extension_at + timedelta(hours=1) > now:
                            caption += "\n\n" + text(
                                language,
                                "vpn_extension_sent",
                                requested_at=latest_extension["requested_at"],
                            )
                    await message.answer_photo(
                        photo=image,
                        caption=caption,
                        reply_markup=reply_markup,
                    )
                    return
            else:
                if xui_lookup_failed:
                    await message.answer(text(language, "vpn_register_error"))
                    return
                if registration and not client_found:
                    user_repository.clear_vpn_registration(registration["id"])
                    await message.answer(
                        text(language, "vpn_recreate_prompt"),
                        reply_markup=vpn_recreate_keyboard(language),
                    )
                    return
                latest_extension = (
                    user_repository.latest_extension_request(message.from_user.id)
                    if client_found
                    else None
                )
                latest_extension_at = None
                decline_available_at = None
                if latest_extension:
                    try:
                        latest_extension_at = datetime.strptime(
                            latest_extension["requested_at"],
                            "%Y-%m-%d %H:%M:%S UTC",
                        ).replace(tzinfo=timezone.utc)
                    except (KeyError, TypeError, ValueError):
                        pass
                    if latest_extension["status"] == "declined":
                        try:
                            declined_at = datetime.strptime(
                                latest_extension["handled_at"],
                                "%Y-%m-%d %H:%M:%S UTC",
                            ).replace(tzinfo=timezone.utc)
                            decline_available_at = declined_at + timedelta(hours=24)
                        except (KeyError, TypeError, ValueError):
                            pass
                now = datetime.now(timezone.utc)
                reply_markup = None
                caption = text(language, "vpn_qr_expired")
                if (
                    decline_available_at is not None
                    and decline_available_at > now
                ):
                    reply_markup = None
                    caption += "\n\n" + text(
                        language,
                        "vpn_extension_declined_wait",
                        remaining=f"{int((decline_available_at - now).total_seconds() // 3600)} ч "
                        f"{int(((decline_available_at - now).total_seconds() % 3600) // 60)} мин",
                    )
                elif (
                    client_found
                    and (
                        latest_extension is None
                        or latest_extension["status"] == "approved"
                        or latest_extension_at is None
                        or latest_extension_at + timedelta(hours=1) <= now
                    )
                ):
                    reply_markup = vpn_extension_keyboard(language)
                elif (
                    client_found
                    and latest_extension is not None
                    and latest_extension["status"] != "approved"
                    and latest_extension_at is not None
                    and latest_extension_at + timedelta(hours=1) > now
                ):
                    caption += "\n\n" + text(
                        language,
                        "vpn_extension_sent",
                        requested_at=latest_extension["requested_at"],
                    )
                caption += "\n\n" + text(language, "vpn_help_link")
                await message.answer(caption, reply_markup=reply_markup)
                return
        await handle_register(message, user_repository)
        return

    active_role = user.get("active_role", "user") if user else "user"

    if (
        message.text == text(language, "admin_extension_requests")
        and active_role == "admin"
    ):
        report_service = ReportService(user_repository, xui_service)
        report, request_buttons = await report_service.get_pending_requests_report(
            language,
        )
        await message.answer(
            report,
            reply_markup=vpn_extension_requests_keyboard(request_buttons),
        )
        return

    if (
        message.text == text(language, "stats_users_button")
        and active_role in ("moderator", "admin")
    ):
        report_service = ReportService(user_repository, xui_service)
        await message.answer(
            report_service.get_user_report(language, active_role)
        )
        return

    if (
        message.text == text(language, "stats_donations_button")
        and active_role in ("moderator", "admin")
    ):
        report_service = ReportService(user_repository, xui_service)
        await message.answer(report_service.get_donation_report(language))
        return

    if (
        message.text == text(language, "stats_3xui_button")
        and active_role in ("moderator", "admin")
    ):
        if active_role == "admin":
            await handle_admin_stats(message, user_repository, "admin")
        else:
            report_service = ReportService(user_repository, xui_service)
            await message.answer(report_service.get_expiring_report(language))
        return

    if (
        message.text == text(language, "moderator_stats_button")
        and active_role in ("moderator", "admin")
        and (
            message.from_user.id in settings.bot_moderator_ids
            or settings.bot_admin_id == message.from_user.id
        )
    ):
        if active_role == "admin":
            await handle_admin_stats(message, user_repository, "admin")
        else:
            await handle_moderator_stats(message, user_repository)
        return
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
                admin_command_keyboard(language)
                if role == "admin"
                else moderator_command_keyboard(language)
                if role == "moderator"
                else admin_user_keyboard(language)
                if message.from_user.id == settings.bot_admin_id
                else moderator_user_keyboard(language)
                if message.from_user.id in settings.bot_moderator_ids
                else command_keyboard(language)
            ),
        )
        return

    await message.answer(text(language, "invalid_command"))


@router.message(F.text.startswith("/"))
async def handle_unknown_command(
    message: Message,
    user_repository: UserRepository,
) -> None:
    user = _ensure_registered(message, user_repository)
    language = user["language"]
    await message.answer(text(language, "invalid_command"))


@router.message()
async def handle_any_first_message(
    message: Message,
    user_repository: UserRepository,
) -> None:
    if message.successful_payment is not None:
        return
    user = _ensure_registered(message, user_repository)
    await message.answer(text(user["language"], "invalid_command"))
