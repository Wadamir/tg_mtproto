import asyncio
from datetime import datetime, timedelta, timezone
from html import escape

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.admin.system import collect_system_metrics
from bot.admin.access import is_privileged
from bot.config.settings import settings
from bot.i18n import text
from bot.repositories.user_repository import UserRepository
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


@router.message(Command("system"))
async def handle_admin_system(
    message: Message,
    user_repository: UserRepository,
    required_role: str = "admin",
) -> None:
    if not _admin(message, user_repository, required_role):
        await message.answer(text("en", "admin_access_denied"))
        return

    metrics = await asyncio.to_thread(collect_system_metrics)
    load1, load5, load15 = metrics["load_average"]
    memory = metrics["memory"]
    disk = metrics["disk"]
    await message.answer(
        text(
            "ru",
            "admin_system",
            cpu_percent=metrics["cpu_percent"],
            cpu_count=metrics["cpu_count"],
            load1=load1,
            load5=load5,
            load15=load15,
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
        await message.answer(text("en", "admin_access_denied"))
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

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    stats = user_repository.admin_stats(now)
    await message.answer(
        text(
            "ru",
            "admin_stats",
            total_users=stats["total_users"],
            registered_today=stats["registered_today"],
            total_registrations=stats["total_registrations"],
            active_users=stats["active_users"],
            active_vpn=stats["active_vpn"],
            total_visits=stats["total_visits"],
            visits_today=stats["visits_today"],
        )
    )


@router.message(F.text)
async def handle_admin_text_menu(
    message: Message,
    user_repository: UserRepository,
) -> None:
    if not _admin(message, user_repository, "admin"):
        return

    user = user_repository.get(message.from_user.id)
    language = user["language"] if user else "ru"
    if message.text == text(language, "command_system"):
        await handle_admin_system(message, user_repository, "admin")
    elif message.text == text(language, "command_users"):
        await handle_admin_users(message, user_repository, "admin")
    elif message.text == text(language, "command_stats"):
        await handle_admin_stats(message, user_repository, "admin")
