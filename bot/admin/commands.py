import asyncio
import aiohttp
from datetime import datetime, timedelta, timezone
from html import escape

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.admin.system import collect_system_metrics
from bot.admin.access import is_privileged
from bot.config.settings import settings
from bot.i18n import text
from bot.repositories.user_repository import UserRepository
from bot.services.xui import XUIService, XUIServiceError
from bot.i18n import text


router = Router()


def _admin(
    message: Message,
    user_repository: UserRepository,
    required_role: str,
) -> bool:
    if not is_privileged(message):
        return False
    user = user_repository.get(message.from_user.id)
    if not user:
        return False
    return user.get("active_role") == required_role


def _display_name(row: dict) -> str:
    name = " ".join(
        part
        for part in (row.get("first_name"), row.get("last_name"))
        if part
    )
    if name:
        return name
    if row.get("username"):
        return f"@{row['username']}"
    return str(row["telegram_id"])


def _bytes_to_gb(value: int) -> float:
    return round(max(int(value or 0), 0) / (1024 * 1024 * 1024), 2)


@router.message(Command("system"))
async def handle_admin_system(
    message: Message,
    user_repository: UserRepository,
    required_role: str = "admin",
) -> None:
    if not _admin(message, user_repository, required_role):
        await message.answer(text("en", "admin_access_denied"))
        return

    user = user_repository.get(message.from_user.id)
    language = user["language"] if user else "en"
    metrics = await asyncio.to_thread(collect_system_metrics)
    memory = metrics["memory"]
    disk = metrics["disk"]
    if required_role == "moderator":
        await message.answer(
            text(
                language,
                "admin_system_compact",
                cpu_percent=metrics["cpu_percent"],
                uptime=metrics["uptime"],
                memory_percent=memory["percent"],
                bot_rss_mb=metrics["bot_rss_mb"],
                disk_percent=disk["percent"],
                disk_path=metrics["disk_path"],
            )
        )
        return

    cpu_1_min = metrics["cpu_1_min"]
    cpu_1_hour = metrics["cpu_1_hour"]
    cpu_24_hours = metrics["cpu_24_hours"]
    total_load = max(cpu_1_min, cpu_1_hour, cpu_24_hours)
    cpu_count = max(metrics["cpu_count"], 1)
    if total_load < cpu_count * 0.7:
        load_indicator = "🟢"
    elif total_load < cpu_count:
        load_indicator = "🟡"
    else:
        load_indicator = "🔴"
    await message.answer(
        text(
            language,
            "admin_system",
            load_indicator=load_indicator,
            cpu_percent=metrics["cpu_percent"],
            cpu_count=metrics["cpu_count"],
            cpu_1_min=cpu_1_min,
            cpu_1_hour=cpu_1_hour,
            cpu_24_hours=cpu_24_hours,
            uptime=metrics["uptime"],
            memory_used=memory["used_mb"],
            memory_total=memory["total_mb"],
            memory_percent=memory["percent"],
            disk_used=disk["used_gb"],
            disk_total=disk["total_gb"],
            disk_free=disk["free_gb"],
            disk_percent=disk["percent"],
        )
    )


@router.message(Command("users"))
async def handle_admin_users(
    message: Message,
    user_repository: UserRepository,
    required_role: str = "admin",
) -> None:
    if not _admin(message, user_repository, required_role):
        await message.answer(text("ru", "admin_access_denied"))
        return

    users = user_repository.admin_users(limit=20)
    if not users:
        await message.answer(text("ru", "admin_users_empty"))
        return

    now = datetime.now(timezone.utc)
    lines = [text("ru", "admin_users_title", count=len(users))]
    for row in users:
        name = escape(_display_name(row))
        issued = row.get("issued_at") or "—"
        expires = row.get("expires_at") or "—"
        status = "—"
        if expires != "—":
            try:
                expires_dt = datetime.strptime(
                    expires,
                    "%Y-%m-%d %H:%M:%S UTC",
                ).replace(tzinfo=timezone.utc)
                remaining = expires_dt - now
                if remaining.total_seconds() <= 0:
                    status = text("ru", "admin_vpn_expired")
                else:
                    hours = int(remaining.total_seconds() // 3600)
                    status = text(
                        "ru",
                        "admin_vpn_remaining",
                        days=hours // 24,
                        hours=hours % 24,
                    )
            except (TypeError, ValueError):
                status = "—"

        lines.append(
            text(
                "ru",
                "admin_user_row",
                telegram_id=row["telegram_id"],
                name=name,
                registered_at=row["registered_at"],
                issued_at=issued,
                expires_at=expires,
                status=status,
                language=row["language"],
            )
        )

    await message.answer("\n\n".join(lines))


@router.message(Command("stats"))
async def handle_admin_stats(
    message: Message,
    user_repository: UserRepository,
    required_role: str = "admin",
) -> None:
    if not _admin(message, user_repository, required_role):
        await message.answer(text("en", "admin_access_denied"))
        return

    user = user_repository.get(message.from_user.id)
    language = user["language"] if user else "ru"
    now_dt = datetime.now(timezone.utc)
    now = now_dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    stats = user_repository.admin_stats(now)
    base_text = text(
        language,
        "admin_stats",
        total_users=stats["total_users"],
        registered_today=stats["registered_today"],
        total_registrations=stats["total_registrations"],
        active_users=stats["active_users"],
        active_vpn=stats["active_vpn"],
        total_visits=stats["total_visits"],
        visits_today=stats["visits_today"],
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
    )
    try:
        inbounds = await xui.list_inbounds()
        clients = await xui.list_client_usage()

        enabled_inbounds = sum(1 for inbound in inbounds if inbound.get("enable", True))
        inbound_up = sum(int(inbound.get("up", 0) or 0) for inbound in inbounds)
        inbound_down = sum(int(inbound.get("down", 0) or 0) for inbound in inbounds)

        now_ms = int(now_dt.timestamp() * 1000)
        enabled_clients = sum(1 for client in clients if client.get("enable", True))
        active_clients = 0
        expired_clients = 0
        limited_clients = 0
        client_up = 0
        client_down = 0
        for client in clients:
            up = int(client.get("up", 0) or 0)
            down = int(client.get("down", 0) or 0)
            client_up += up
            client_down += down
            limit_bytes = int(client.get("totalGB", 0) or 0) * 1024 * 1024 * 1024
            expiry_time = int(client.get("expiryTime", 0) or 0)
            if expiry_time > 0 and now_ms >= expiry_time:
                expired_clients += 1
            elif limit_bytes > 0 and up + down >= limit_bytes:
                limited_clients += 1
            elif client.get("enable", True):
                active_clients += 1

        expiring = user_repository.expiring_qr_stats(now, 24)
        expiring_lines = []
        for row in expiring["expiring"]:
            name = escape(_display_name(row))
            expiring_lines.append(
                text(
                    language,
                    "stats_expiring_line",
                    name=name,
                    expires_at=row["expires_at"],
                )
            )
        expiring_text = "\n".join(expiring_lines)
        if not expiring_text:
            expiring_text = text(language, "stats_expiring_empty")

        xui_text = text(
            language,
            "admin_3xui_stats",
            inbound_total=len(inbounds),
            inbound_enabled=enabled_inbounds,
            inbound_up=_bytes_to_gb(inbound_up),
            inbound_down=_bytes_to_gb(inbound_down),
            client_total=len(clients),
            client_enabled=enabled_clients,
            client_active=active_clients,
            client_expired=expired_clients,
            client_limited=limited_clients,
            client_up=_bytes_to_gb(client_up),
            client_down=_bytes_to_gb(client_down),
            expiring_count=len(expiring["expiring"]),
            expiring=expiring_text,
        )
    except (XUIServiceError, aiohttp.ClientError, TimeoutError):
        xui_text = text(language, "admin_3xui_stats_unavailable")

    await message.answer(
        base_text + "\n\n" + xui_text
    )
