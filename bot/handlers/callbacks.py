from datetime import datetime, timedelta, timezone
from html import escape
import logging
import io
import qrcode

import aiohttp
from aiogram import F, Router
from aiogram.types import BufferedInputFile, CallbackQuery, LabeledPrice, Message, PreCheckoutQuery

from bot.repositories.user_repository import UserRepository
from bot.i18n import language_codes, text
from bot.config.settings import settings
from aiogram import Bot
from bot.keyboards.main import (
    admin_command_keyboard,
    admin_user_keyboard,
    command_keyboard,
    moderator_command_keyboard,
    moderator_user_keyboard,
    privileged_command_keyboard,
    role_keyboard,
    vpn_extension_admin_keyboard,
    vpn_reissue_admin_keyboard,
    vpn_recreate_keyboard,
)
from bot.services.xui import XUIService, XUIServiceError


router = Router()
logger = logging.getLogger(__name__)

DONATION_CALLBACK_AMOUNTS = {
    f"donate_{amount}_stars": amount
    for amount in settings.donation_amounts
}


def _parse_utc(value: str) -> datetime | None:
    try:
        return datetime.strptime(value, "%Y-%m-%d %H:%M:%S UTC").replace(
            tzinfo=timezone.utc
        )
    except (TypeError, ValueError):
        return None


def _remaining_text(seconds: float) -> str:
    seconds = max(int(seconds), 0)
    hours, remainder = divmod(seconds, 3600)
    minutes = remainder // 60
    if hours:
        return f"{hours} ч {minutes} мин"
    return f"{minutes} мин"


def _available_roles(telegram_id: int) -> list[str]:
    roles = ["user"]
    if telegram_id in settings.bot_moderator_ids:
        roles.append("moderator")
    if settings.bot_admin_id == telegram_id:
        roles.append("admin")
    return roles


@router.callback_query(F.data.startswith("language_"))
async def handle_language(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None:
        await callback.answer()
        return

    language = callback.data.removeprefix("language_")
    if language not in language_codes():
        await callback.answer(text("en", "invalid_language"))
        return
    registered_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    user = user_repository.save(
        telegram_id=callback.from_user.id,
        first_name=callback.from_user.first_name,
        last_name=callback.from_user.last_name,
        username=callback.from_user.username,
        registered_at=registered_at,
        language=language,
    )

    parts = [
        escape(part)
        for part in (user["first_name"], user["last_name"])
        if part
    ]
    if parts:
        name = " ".join(parts)
    elif callback.from_user.username:
        name = f"@{escape(callback.from_user.username)}"
    else:
        name = str(callback.from_user.id)

    confirmation = text(
        language,
        "hello",
        name=name,
        selected_language=text(language, "language_name"),
    )
    if (
        settings.bot_admin_id == callback.from_user.id
        or callback.from_user.id in settings.bot_moderator_ids
    ):
        confirmation += "\n\n" + text(language, "admin_available_commands")

    active_role = user.get("active_role", "user")
    await callback.message.answer(
        confirmation,
        reply_markup=(
            admin_command_keyboard(language)
            if active_role == "admin"
            and callback.from_user.id == settings.bot_admin_id
            else moderator_command_keyboard(language)
            if active_role == "moderator"
            else admin_user_keyboard(language)
            if callback.from_user.id == settings.bot_admin_id
            else moderator_user_keyboard(language)
            if callback.from_user.id in settings.bot_moderator_ids
            else command_keyboard(language)
        ),
    )
    if callback.from_user.id == settings.bot_admin_id:
        await callback.message.answer(
            text(language, "role_switch_title"),
            reply_markup=role_keyboard(
                language,
                active_role,
                _available_roles(callback.from_user.id),
            ),
        )
    await callback.answer()


@router.callback_query(F.data.in_(DONATION_CALLBACK_AMOUNTS))
async def handle_donate(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer()
        return
    user = user_repository.get(callback.from_user.id)
    if user is None:
        await callback.answer(text("en", "choose_language_first"), show_alert=True)
        return

    callback_key = callback.data
    stars = DONATION_CALLBACK_AMOUNTS.get(callback_key)
    if stars is None:
        await callback.answer(text(user["language"], "invalid_command"))
        return

    await callback.message.answer_invoice(
        title=text(user["language"], "donate_title"),
        description=text(user["language"], "donate_description"),
        payload=f"donate:{callback.from_user.id}:{stars}",
        currency="XTR",
        prices=[
            LabeledPrice(
                label=f"⭐ {stars}",
                amount=stars,
            )
        ],
    )
    await callback.answer()


@router.callback_query(F.data == "vpn_recreate_no")
async def handle_vpn_recreate_no(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer()
        return
    user = user_repository.get(callback.from_user.id)
    language = user["language"] if user else "en"
    await callback.message.answer(text(language, "vpn_recreate_declined"))
    await callback.answer()


@router.callback_query(F.data == "vpn_recreate_yes")
async def handle_vpn_recreate_yes(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer()
        return
    user = user_repository.get(callback.from_user.id)
    language = user["language"] if user else "en"
    if user is None:
        await callback.answer(text("en", "choose_language_first"), show_alert=True)
        return

    registration = user_repository.latest_vpn_registration(callback.from_user.id)
    if registration:
        user_repository.clear_vpn_registration(registration["id"])

    from bot.user.commands import handle_register

    await handle_register(
        callback.message,
        user_repository,
        telegram_id=callback.from_user.id,
    )
    await callback.answer()


@router.callback_query(F.data == "vpn_request_extension")
async def handle_vpn_extension_request(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer()
        return
    user = user_repository.get(callback.from_user.id)
    if user is None:
        await callback.answer(text("en", "choose_language_first"), show_alert=True)
        return
    language = user["language"]
    registration = user_repository.latest_vpn_registration(callback.from_user.id)
    if registration is None:
        await callback.answer(text(language, "vpn_status_none"), show_alert=True)
        return
    now = datetime.now(timezone.utc)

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
        client = await xui.get_client_state(
            registration["xui_client_id"],
            callback.from_user.id,
        )
    except (XUIServiceError, aiohttp.ClientError, TimeoutError):
        await callback.answer(text(language, "vpn_register_error"), show_alert=True)
        return
    if client is None:
        user_repository.clear_vpn_registration(registration["id"])
        await callback.message.answer(
            text(language, "vpn_recreate_prompt"),
            reply_markup=vpn_recreate_keyboard(language),
        )
        await callback.answer()
        return

    live_expiry_ms = int(client.get("expiryTime", 0) or 0)
    live_expiry = (
        datetime.fromtimestamp(live_expiry_ms / 1000, timezone.utc)
        if live_expiry_ms > 0
        else None
    )

    latest = user_repository.latest_extension_request(callback.from_user.id)
    latest_at = _parse_utc(latest["requested_at"]) if latest else None
    decline_available_at = None
    if latest and latest["status"] == "declined":
        declined_at = _parse_utc(latest.get("handled_at", ""))
        if declined_at is not None:
            decline_available_at = declined_at + timedelta(hours=24)
    if decline_available_at is not None and decline_available_at > now:
        await callback.answer(
            text(
                language,
                "vpn_extension_declined_wait",
                remaining=_remaining_text(
                    (decline_available_at - now).total_seconds()
                ),
            ),
            show_alert=True,
        )
        return
    if (
        latest
        and latest["status"] in ("pending", "declined")
        and latest_at is not None
        and latest_at + timedelta(hours=1) > now
    ):
        remaining = latest_at + timedelta(hours=1) - now
        await callback.answer(
            text(language, "vpn_extension_sent", requested_at=latest["requested_at"])
            + "\n"
            + text(language, "support_rate_limited", remaining=_remaining_text(remaining.total_seconds())),
            show_alert=True,
        )
        return

    requested_at = now.strftime("%Y-%m-%d %H:%M:%S UTC")
    saved = user_repository.create_extension_request(
        telegram_id=callback.from_user.id,
        vpn_registration_id=registration["id"],
        xui_client_id=registration["xui_client_id"],
        requested_at=requested_at,
    )
    if saved is None:
        await callback.answer(text(language, "vpn_extension_failed"), show_alert=True)
        return

    name = " ".join(
        part
        for part in (user.get("first_name"), user.get("last_name"))
        if part
    )
    if not name:
        name = f"@{user['username']}" if user.get("username") else str(user["telegram_id"])
    username = f"@{escape(user['username'])}" if user.get("username") else text(language, "not_specified")
    remaining_seconds = (
        max((live_expiry - now).total_seconds(), 0)
        if live_expiry is not None
        else 0
    )
    remaining_text = (
        "∞"
        if live_expiry_ms == 0
        else text(
            language,
            "admin_vpn_remaining",
            days=int(remaining_seconds // 86400),
            hours=int((remaining_seconds % 86400) // 3600),
            minutes=int((remaining_seconds % 3600) // 60),
        )
    )
    if settings.bot_admin_id is not None:
        admin_message = await callback.bot.send_message(
            chat_id=settings.bot_admin_id,
            text=text(
                language,
                "vpn_extension_notification",
                name=escape(name),
                telegram_id=user["telegram_id"],
                username=username,
                remaining=remaining_text,
                requested_at=requested_at,
            ),
            reply_markup=vpn_extension_admin_keyboard(saved["id"]),
        )
        user_repository.save_extension_admin_message(
            saved["id"],
            settings.bot_admin_id,
            admin_message.message_id,
        )
    await callback.answer(text(language, "vpn_extension_requested"), show_alert=True)


@router.callback_query(F.data == "vpn_request_reissue")
async def handle_vpn_reissue_request(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer()
        return
    user = user_repository.get(callback.from_user.id)
    if user is None:
        await callback.answer(text("en", "choose_language_first"), show_alert=True)
        return
    language = user["language"]
    registration = user_repository.latest_vpn_registration(callback.from_user.id)
    if registration is None:
        await callback.answer(text(language, "vpn_status_none"), show_alert=True)
        return

    latest = user_repository.latest_reissue_request(callback.from_user.id)
    if latest and latest["status"] == "pending":
        await callback.answer(text(language, "vpn_reissue_pending"), show_alert=True)
        return

    now = datetime.now(timezone.utc)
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
        client = await xui.get_client_state(
            registration["xui_client_id"],
            callback.from_user.id,
        )
    except (XUIServiceError, aiohttp.ClientError, TimeoutError):
        await callback.answer(text(language, "vpn_register_error"), show_alert=True)
        return
    if client is None:
        await callback.answer(text(language, "vpn_qr_expired"), show_alert=True)
        return

    expiry_ms = int(client.get("expiryTime", 0) or 0)
    if expiry_ms <= 0:
        expires_at = None
        remaining_text = "∞"
    else:
        expires_at = datetime.fromtimestamp(expiry_ms / 1000, timezone.utc)
        remaining_seconds = max((expires_at - now).total_seconds(), 0)
        if remaining_seconds <= 24 * 3600:
            await callback.answer(
                text(language, "vpn_request_extension"),
                show_alert=True,
            )
            return
        remaining_text = text(
            language,
            "admin_vpn_remaining",
            days=int(remaining_seconds // 86400),
            hours=int((remaining_seconds % 86400) // 3600),
            minutes=int((remaining_seconds % 3600) // 60),
        )

    requested_at = now.strftime("%Y-%m-%d %H:%M:%S UTC")
    saved = user_repository.create_reissue_request(
        telegram_id=callback.from_user.id,
        vpn_registration_id=registration["id"],
        xui_client_id=registration["xui_client_id"],
        requested_at=requested_at,
    )
    if saved is None:
        await callback.answer(text(language, "vpn_extension_failed"), show_alert=True)
        return

    name = " ".join(
        part
        for part in (user.get("first_name"), user.get("last_name"))
        if part
    )
    if not name:
        name = f"@{user['username']}" if user.get("username") else str(user["telegram_id"])
    username = f"@{escape(user['username'])}" if user.get("username") else text(language, "not_specified")
    if settings.bot_admin_id is not None:
        admin_message = await callback.bot.send_message(
            chat_id=settings.bot_admin_id,
            text=text(
                language,
                "vpn_reissue_notification",
                name=escape(name),
                telegram_id=user["telegram_id"],
                username=username,
                remaining=remaining_text,
                requested_at=requested_at,
            ),
            reply_markup=vpn_reissue_admin_keyboard(saved["id"]),
        )
        user_repository.save_reissue_admin_message(
            saved["id"],
            settings.bot_admin_id,
            admin_message.message_id,
        )
    await callback.answer(text(language, "vpn_reissue_requested"), show_alert=True)


@router.callback_query(F.data.startswith("vpn_extend_"))
async def handle_vpn_extension_admin(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer()
        return
    if callback.from_user.id != settings.bot_admin_id:
        await callback.answer(text("ru", "admin_access_denied"), show_alert=True)
        return
    await callback.answer("Обработка продления…")
    try:
        action, request_id_text = callback.data.split(":", 1)
        hours = int(action.removeprefix("vpn_extend_"))
        request_id = int(request_id_text)
    except (AttributeError, ValueError):
        await callback.answer(text("ru", "invalid_command"), show_alert=True)
        return
    if hours not in settings.xui_expand_hours:
        await callback.answer(text("ru", "invalid_command"), show_alert=True)
        return

    if request_type == "reissue":
        request = user_repository.get_reissue_request(request_id)
        notification_key = "vpn_reissue_notification"
        admin_keyboard = vpn_reissue_admin_keyboard(request_id)
    else:
        request = user_repository.get_extension_request(request_id)
        notification_key = "vpn_extension_notification"
        admin_keyboard = vpn_extension_admin_keyboard(request_id)
    if request is None or request["status"] != "pending":
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return
    registration = user_repository.get_vpn_registration(request["vpn_registration_id"])
    if registration is None:
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return
    if registration["telegram_id"] != request["telegram_id"]:
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return
    if registration["xui_client_id"] != request["xui_client_id"]:
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return
    owner = user_repository.get(request["telegram_id"])
    owner_comment = XUIService.build_client_comment(
        request["telegram_id"],
        owner.get("first_name") if owner else None,
        owner.get("last_name") if owner else None,
        owner.get("username") if owner else None,
    )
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
        client = await xui.get_client_state(
            registration["xui_client_id"],
            request["telegram_id"],
        )
        if client is None:
            user_repository.clear_vpn_registration(registration["id"])
            await callback.answer(
                text("ru", "vpn_extension_failed"),
                show_alert=True,
            )
            return

        now = datetime.now(timezone.utc)
        live_expiry_ms = int(client.get("expiryTime", 0) or 0)
        live_expiry = (
            datetime.fromtimestamp(live_expiry_ms / 1000, timezone.utc)
            if live_expiry_ms > 0
            else None
        )
        base_expiry = live_expiry if live_expiry and live_expiry > now else now
        new_expiry = base_expiry + timedelta(hours=hours)
        expires_at = new_expiry.strftime("%Y-%m-%d %H:%M:%S UTC")
        await xui.extend_client(
            inbound_id=registration["xui_inbound_id"],
            client_id=registration["xui_client_id"],
            expiry_time_ms=int(new_expiry.timestamp() * 1000),
            comment=owner_comment,
        )
        verification = await xui.get_client_state(
            registration["xui_client_id"],
            request["telegram_id"],
        )
        if verification is None:
            raise XUIServiceError(
                "3X-UI client disappeared after extension"
            )
        verified_expiry_ms = int(
            verification.get("expiryTime", 0) or 0
        )
        if abs(verified_expiry_ms - int(new_expiry.timestamp() * 1000)) > 1000:
            raise XUIServiceError(
                "3X-UI did not persist the requested expiry"
            )
        verified_expiry = datetime.fromtimestamp(
            verified_expiry_ms / 1000,
            timezone.utc,
        )
        expires_at = verified_expiry.strftime(
            "%Y-%m-%d %H:%M:%S UTC"
        )
        updated = user_repository.extend_vpn_registration(
            registration["id"],
            expires_at,
        )
        if updated is None:
            raise XUIServiceError("Could not update local VPN registration")
        handled_at = now.strftime("%Y-%m-%d %H:%M:%S UTC")
        if user_repository.handle_extension_request(
            request_id,
            callback.from_user.id,
            handled_at,
            status="approved",
        ) is None:
            await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
            return
    except (XUIServiceError, aiohttp.ClientError, TimeoutError):
        logger.exception(
            "VPN extension failed for request_id=%s admin_id=%s",
            request_id,
            callback.from_user.id,
        )
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return

    user = owner
    language = user["language"] if user else "ru"
    admin_name = " ".join(
        part
        for part in (
            user.get("first_name") if user else None,
            user.get("last_name") if user else None,
        )
        if part
    )
    if not admin_name:
        admin_name = (
            f"@{user['username']}"
            if user and user.get("username")
            else str(request["telegram_id"])
        )
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        logger.warning(
            "Could not remove VPN extension buttons from admin message",
            exc_info=True,
        )
    final_client = await xui.get_client_state(
        registration["xui_client_id"],
        request["telegram_id"],
    )
    if final_client is not None:
        final_expiry_ms = int(final_client.get("expiryTime", 0) or 0)
        if final_expiry_ms > 0:
            verified_expiry = datetime.fromtimestamp(
                final_expiry_ms / 1000,
                timezone.utc,
            )
            expires_at = verified_expiry.strftime(
                "%Y-%m-%d %H:%M:%S UTC"
            )
            user_repository.sync_vpn_registration_expiry(
                registration["id"],
                expires_at,
            )
    final_remaining_seconds = max(
        (verified_expiry - datetime.now(timezone.utc)).total_seconds(),
        0,
    ) if final_client is not None else 0
    remaining_text = _remaining_text(final_remaining_seconds)
    try:
        await callback.bot.send_message(
            chat_id=request["telegram_id"],
            text=text(
                language,
                "vpn_extension_approved",
                hours=hours,
                expires_at=expires_at,
                remaining=remaining_text,
            ),
        )
    except Exception:
        logger.exception(
            "Could not notify user about approved VPN extension request_id=%s",
            request_id,
        )

    try:
        await callback.bot.send_message(
            chat_id=callback.from_user.id,
            text=text(
                "ru",
                "vpn_extension_admin_approved",
                name=escape(admin_name),
                telegram_id=request["telegram_id"],
                hours=hours,
                expires_at=expires_at,
            ),
        )
    except Exception:
        logger.exception(
            "Could not notify admin about approved VPN extension request_id=%s",
            request_id,
        )

    await callback.answer(
        text(
            "ru",
            "vpn_extension_admin_approved",
            name=escape(admin_name),
            telegram_id=request["telegram_id"],
            hours=hours,
            expires_at=expires_at,
        ),
        show_alert=True,
    )


@router.callback_query(F.data.startswith("vpn_open_request:"))
async def handle_vpn_open_request(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer()
        return
    if callback.from_user.id != settings.bot_admin_id:
        await callback.answer(text("ru", "admin_access_denied"), show_alert=True)
        return
    try:
        _, request_type, request_id_text = callback.data.split(":", 2)
        request_id = int(request_id_text)
    except (AttributeError, ValueError, IndexError):
        await callback.answer(text("ru", "invalid_command"), show_alert=True)
        return

    if request_type == "reissue":
        request = user_repository.get_reissue_request(request_id)
        notification_key = "vpn_reissue_notification"
        admin_keyboard = vpn_reissue_admin_keyboard(request_id)
    else:
        request = user_repository.get_extension_request(request_id)
        notification_key = "vpn_extension_notification"
        admin_keyboard = vpn_extension_admin_keyboard(request_id)
    if request is None or request["status"] != "pending":
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return

    user = user_repository.get(request["telegram_id"])
    name = " ".join(
        part
        for part in (
            user.get("first_name") if user else None,
            user.get("last_name") if user else None,
        )
        if part
    )
    if not name:
        name = (
            f"@{user['username']}"
            if user and user.get("username")
            else str(request["telegram_id"])
        )
    username = (
        f"@{escape(user['username'])}"
        if user and user.get("username")
        else text("ru", "not_specified")
    )

    remaining = "не удалось получить"
    registration = user_repository.get_vpn_registration(request["vpn_registration_id"])
    if registration:
        try:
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
            client = await xui.get_client_state(
                registration["xui_client_id"],
                request["telegram_id"],
            )
            if client is not None:
                expiry_ms = int(client.get("expiryTime", 0) or 0)
                if expiry_ms > 0:
                    expires_at = datetime.fromtimestamp(
                        expiry_ms / 1000,
                        timezone.utc,
                    )
                    delta = expires_at - datetime.now(timezone.utc)
                    if delta.total_seconds() <= 0:
                        remaining = "истек"
                    else:
                        hours = int(delta.total_seconds() // 3600)
                        remaining = f"{hours // 24} дн. {hours % 24} ч."
        except (XUIServiceError, aiohttp.ClientError, TimeoutError):
            remaining = "не удалось получить"

    await callback.message.answer(
        text(
            "ru",
            notification_key,
            name=escape(name),
            telegram_id=request["telegram_id"],
            username=username,
            remaining=remaining,
            requested_at=request["requested_at"],
        ),
        reply_markup=admin_keyboard,
    )
    await callback.answer()


@router.callback_query(F.data.startswith("vpn_decline:"))
async def handle_vpn_extension_decline(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer()
        return
    if callback.from_user.id != settings.bot_admin_id:
        await callback.answer(text("ru", "admin_access_denied"), show_alert=True)
        return

    try:
        request_id = int(callback.data.split(":", 1)[1])
    except (AttributeError, ValueError, IndexError):
        await callback.answer(text("ru", "invalid_command"), show_alert=True)
        return

    request = user_repository.get_extension_request(request_id)
    if request is None or request["status"] != "pending":
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return

    registration = user_repository.get_vpn_registration(request["vpn_registration_id"])
    if (
        registration is None
        or registration["telegram_id"] != request["telegram_id"]
        or registration["xui_client_id"] != request["xui_client_id"]
    ):
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return

    now = datetime.now(timezone.utc)
    handled_at = now.strftime("%Y-%m-%d %H:%M:%S UTC")
    handled = user_repository.handle_extension_request(
        request_id,
        callback.from_user.id,
        handled_at,
        status="declined",
    )
    if handled is None:
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return

    user = user_repository.get(request["telegram_id"])
    language = user["language"] if user else "ru"
    await callback.bot.send_message(
        chat_id=request["telegram_id"],
        text=(
            text(language, "vpn_extension_declined")
            + "\n"
            + text(
                language,
                "vpn_extension_declined_wait",
                remaining=_remaining_text(
                    timedelta(hours=24).total_seconds()
                ),
            )
        ),
    )
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        logger.warning(
            "Could not remove declined VPN extension buttons",
            exc_info=True,
        )
    await callback.answer(
        "Продление отклонено",
        show_alert=True,
    )


@router.callback_query(F.data.startswith("vpn_reissue_approve:"))
async def handle_vpn_reissue_approve(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer()
        return
    if callback.from_user.id != settings.bot_admin_id:
        await callback.answer(text("ru", "admin_access_denied"), show_alert=True)
        return
    try:
        request_id = int(callback.data.split(":", 1)[1])
    except (AttributeError, ValueError, IndexError):
        await callback.answer(text("ru", "invalid_command"), show_alert=True)
        return

    request = user_repository.get_reissue_request(request_id)
    if request is None or request["status"] != "pending":
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return
    registration = user_repository.get_vpn_registration(request["vpn_registration_id"])
    if (
        registration is None
        or registration["telegram_id"] != request["telegram_id"]
        or registration["xui_client_id"] != request["xui_client_id"]
    ):
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return
    owner = user_repository.get(request["telegram_id"])
    if owner is None:
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return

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
        now = datetime.now(timezone.utc)
        old_client = await xui.get_client_state(
            registration["xui_client_id"],
            request["telegram_id"],
        )
        if old_client is None:
            await callback.answer(text("ru", "vpn_qr_expired"), show_alert=True)
            return
        old_email = str(old_client.get("email") or "").strip()
        expiry_ms = int(old_client.get("expiryTime", 0) or 0)
        remaining_ms = max(expiry_ms - int(now.timestamp() * 1000), 0)
        if remaining_ms <= 0:
            await callback.answer(text("ru", "vpn_qr_expired"), show_alert=True)
            return

        if old_email:
            await xui.delete_client(old_email)
        user_repository.mark_registration_deleted(registration["id"])

        issued_at = now.strftime("%Y-%m-%d %H:%M:%S UTC")
        new_registration = await xui.create_registration(
            telegram_id=request["telegram_id"],
            first_name=owner["first_name"],
            last_name=owner["last_name"],
            username=owner["username"],
            registered_at=owner["registered_at"],
            storage_path=settings.db_path,
            issued_at=issued_at,
            duration_days=settings.vpn_duration_days,
            remaining_ms=remaining_ms,
        )
        saved = user_repository.save_vpn_registration(
            telegram_id=request["telegram_id"],
            xui_inbound_id=new_registration["xui_inbound_id"],
            xui_client_id=new_registration["xui_client_id"],
            qr_payload=new_registration["qr_payload"],
            qr_image_path=new_registration["qr_image_path"],
            issued_at=issued_at,
            expires_at=new_registration["expires_at"],
        )
        handled_at = now.strftime("%Y-%m-%d %H:%M:%S UTC")
        if user_repository.handle_reissue_request(
            request_id,
            callback.from_user.id,
            handled_at,
            "approved",
        ) is None:
            await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
            return
    except (XUIServiceError, aiohttp.ClientError, TimeoutError):
        logger.exception(
            "VPN reissue failed for request_id=%s admin_id=%s",
            request_id,
            callback.from_user.id,
        )
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return

    language = owner["language"]
    with open(saved["qr_image_path"], "rb") as qr_file:
        image = BufferedInputFile(qr_file.read(), filename="vpn-qr.png")
    await callback.bot.send_photo(
        chat_id=request["telegram_id"],
        photo=image,
        caption=text(
            language,
            "vpn_reissue_approved",
            expires_at=saved["expires_at"],
        ),
    )
    await callback.bot.send_message(
        chat_id=callback.from_user.id,
        text=text(
            "ru",
            "vpn_reissue_admin_approved",
            name=escape(
                " ".join(
                    part
                    for part in (owner["first_name"], owner["last_name"])
                    if part
                )
                or (
                    f"@{owner['username']}"
                    if owner.get("username")
                    else str(owner["telegram_id"])
                )
            ),
            telegram_id=request["telegram_id"],
        ),
    )
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    await callback.answer(
        "QR-код перевыпущен",
        show_alert=True,
    )


@router.callback_query(F.data.startswith("vpn_reissue_decline:"))
async def handle_vpn_reissue_decline(
    callback: CallbackQuery,
    user_repository: UserRepository,
) -> None:
    if callback.from_user is None or callback.message is None:
        await callback.answer()
        return
    if callback.from_user.id != settings.bot_admin_id:
        await callback.answer(text("ru", "admin_access_denied"), show_alert=True)
        return
    try:
        request_id = int(callback.data.split(":", 1)[1])
    except (AttributeError, ValueError, IndexError):
        await callback.answer(text("ru", "invalid_command"), show_alert=True)
        return
    request = user_repository.get_reissue_request(request_id)
    if request is None or request["status"] != "pending":
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return
    handled_at = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )
    if user_repository.handle_reissue_request(
        request_id,
        callback.from_user.id,
        handled_at,
        "declined",
    ) is None:
        await callback.answer(text("ru", "vpn_extension_failed"), show_alert=True)
        return
    owner = user_repository.get(request["telegram_id"])
    language = owner["language"] if owner else "ru"
    await callback.bot.send_message(
        chat_id=request["telegram_id"],
        text=text(language, "vpn_reissue_declined"),
    )
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    await callback.answer("Перевыпуск отклонён", show_alert=True)


@router.pre_checkout_query()
async def handle_pre_checkout(
    pre_checkout_query: PreCheckoutQuery,
) -> None:
    parts = pre_checkout_query.invoice_payload.split(":")
    valid = (
        len(parts) == 3
        and parts[0] == "donate"
        and parts[1].isdigit()
        and int(parts[1]) == pre_checkout_query.from_user.id
        and parts[2].isdigit()
        and int(parts[2]) in DONATION_CALLBACK_AMOUNTS.values()
    )
    await pre_checkout_query.answer(ok=valid)


@router.message(F.successful_payment)
async def handle_successful_payment(
    message: Message,
    user_repository: UserRepository,
) -> None:
    payment = message.successful_payment
    parts = payment.invoice_payload.split(":")
    if (
        len(parts) != 3
        or parts[0] != "donate"
        or not parts[1].isdigit()
        or not parts[2].isdigit()
        or int(parts[1]) != message.from_user.id
        or int(parts[2]) not in DONATION_CALLBACK_AMOUNTS.values()
    ):
        logger.warning(
            "Rejected successful donation payment with invalid payload from tg_id=%s",
            message.from_user.id,
        )
        return

    stars = int(parts[2])
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    try:
        saved = user_repository.save_donation(
            telegram_id=message.from_user.id,
            stars=stars,
            telegram_payment_charge_id=payment.telegram_payment_charge_id,
            provider_payment_charge_id=payment.provider_payment_charge_id or "",
            currency=payment.currency,
            total_amount=payment.total_amount,
            invoice_payload=payment.invoice_payload,
            created_at=created_at,
        )
    except ValueError:
        logger.exception(
            "Could not save successful donation for tg_id=%s",
            message.from_user.id,
        )
        return

    if saved is not None:
        user = user_repository.get(message.from_user.id)
        language = user["language"] if user else "en"
        logger.info(
            "Donation saved: tg_id=%s stars=%s charge_id=%s",
            message.from_user.id,
            stars,
            payment.telegram_payment_charge_id,
        )
        await message.answer(text(language, "donation_saved", stars=stars))
