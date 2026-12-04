import asyncio
import logging
import aiohttp
from datetime import datetime, timezone

from bot.config.settings import settings
from bot.repositories.user_repository import UserRepository
from bot.services.xui import XUIService, XUIServiceError


logger = logging.getLogger(__name__)


def _is_limit_reached(client: dict) -> tuple[bool, int, int, str]:
    used = int(client.get("up", 0) or 0) + int(client.get("down", 0) or 0)
    limit_gb = int(client.get("totalGB", 0) or 0)
    limit_bytes = limit_gb * 1024 * 1024 * 1024

    expiry_time = int(client.get("expiryTime", 0) or 0)
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000)
    if expiry_time > 0 and now_ms >= expiry_time:
        return True, used, limit_bytes, "expired"
    if limit_bytes > 0 and used >= limit_bytes:
        return True, used, limit_bytes, "traffic_limit"
    return False, used, limit_bytes, ""


async def run_client_limit_worker(
    repository: UserRepository,
    interval_seconds: int = 300,
    xui: XUIService | None = None,
) -> None:
    if xui is None:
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

    while True:
        try:
            clients = await xui.list_client_usage()
            registrations = repository.active_vpn_registrations()

            for registration in registrations:
                client_email = registration["xui_client_id"]
                matching = next(
                    (
                        client
                        for client in clients
                        if client.get("email") == client_email
                        or client.get("email") == registration.get("xui_client_id")
                    ),
                    None,
                )
                if not matching:
                    continue

                reached, used, limit, reason = _is_limit_reached(matching)
                if not reached:
                    continue

                await xui.delete_client(client_email)
                detected_at = datetime.now(timezone.utc).strftime(
                    "%Y-%m-%d %H:%M:%S UTC"
                )
                repository.save_limit_event(
                    telegram_id=registration["telegram_id"],
                    xui_client_id=registration["xui_client_id"],
                    xui_inbound_id=registration["xui_inbound_id"],
                    used_bytes=used,
                    limit_bytes=limit,
                    reason=reason,
                    detected_at=detected_at,
                )
                repository.mark_registration_deleted(registration["id"])
                logger.info(
                    "VPN client deleted after limit: telegram_id=%s "
                    "email=%s reason=%s [success]",
                    registration["telegram_id"],
                    client_email,
                    reason,
                )
        except (XUIServiceError, aiohttp.ClientError, TimeoutError) as exc:
            logger.exception("Client limit check failed: %s", exc)

        await asyncio.sleep(interval_seconds)
