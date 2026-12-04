from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable

from bot.repositories.user_repository import UserRepository
from bot.services.xui import XUIService, XUIServiceError
from bot.utils.time_utils import parse_utc


class VPNExtensionServiceError(RuntimeError):
    pass


class InvalidExtensionRequest(VPNExtensionServiceError):
    pass


class ExtensionRequestPending(VPNExtensionServiceError):
    def __init__(self, requested_at: str, remaining: timedelta):
        super().__init__("VPN extension request is rate limited")
        self.requested_at = requested_at
        self.remaining = remaining


class ExtensionRequestDeclinedWait(VPNExtensionServiceError):
    def __init__(self, remaining: timedelta):
        super().__init__("VPN extension request declined cooldown is active")
        self.remaining = remaining


class MissingVPNRegistration(VPNExtensionServiceError):
    pass


class MissingVPNClient(VPNExtensionServiceError):
    pass


class ExtensionRequestConflict(VPNExtensionServiceError):
    pass


@dataclass(frozen=True)
class VPNExtensionSubmission:
    request: dict
    registration: dict
    user: dict
    live_expiry_ms: int
    live_expiry: datetime | None
    requested_at: str
    now: datetime


@dataclass(frozen=True)
class VPNExtensionApproval:
    request: dict
    registration: dict
    owner: dict | None
    expires_at: datetime
    remaining: timedelta


class VPNExtensionService:
    def __init__(
        self,
        user_repository: UserRepository,
        xui: XUIService,
        allowed_hours: tuple[int, ...] = (),
        clock: Callable[[], datetime] | None = None,
    ):
        self.user_repository = user_repository
        self.xui = xui
        self.allowed_hours = allowed_hours
        self.clock = clock or (lambda: datetime.now(timezone.utc))

    async def submit(self, telegram_id: int, user: dict) -> VPNExtensionSubmission:
        registration = self.user_repository.latest_vpn_registration(telegram_id)
        if registration is None:
            raise MissingVPNRegistration

        now = self.clock()
        client = await self.xui.get_client_state(
            registration["xui_client_id"],
            telegram_id,
        )
        if client is None:
            self.user_repository.clear_vpn_registration(registration["id"])
            raise MissingVPNClient

        live_expiry_ms = int(client.get("expiryTime", 0) or 0)
        live_expiry = (
            datetime.fromtimestamp(live_expiry_ms / 1000, timezone.utc)
            if live_expiry_ms > 0
            else None
        )

        latest = self.user_repository.latest_extension_request(telegram_id)
        latest_at = parse_utc(latest["requested_at"]) if latest else None
        if latest and latest["status"] == "declined":
            declined_at = parse_utc(latest.get("handled_at", ""))
            if declined_at is not None:
                declined_available_at = declined_at + timedelta(hours=24)
                if declined_available_at > now:
                    raise ExtensionRequestDeclinedWait(
                        declined_available_at - now
                    )

        if (
            latest
            and latest["status"] in ("pending", "declined")
            and latest_at is not None
            and latest_at + timedelta(hours=1) > now
        ):
            raise ExtensionRequestPending(
                latest["requested_at"],
                latest_at + timedelta(hours=1) - now,
            )

        requested_at = now.strftime("%Y-%m-%d %H:%M:%S UTC")
        saved = self.user_repository.create_extension_request(
            telegram_id=telegram_id,
            vpn_registration_id=registration["id"],
            xui_client_id=registration["xui_client_id"],
            requested_at=requested_at,
        )
        if saved is None:
            raise ExtensionRequestConflict

        return VPNExtensionSubmission(
            request=saved,
            registration=registration,
            user=user,
            live_expiry_ms=live_expiry_ms,
            live_expiry=live_expiry,
            requested_at=requested_at,
            now=now,
        )

    async def approve(
        self,
        request_id: int,
        hours: int,
        handled_by: int,
    ) -> VPNExtensionApproval:
        if hours not in self.allowed_hours:
            raise InvalidExtensionRequest

        request = self.user_repository.get_extension_request(request_id)
        if request is None or request["status"] != "pending":
            raise InvalidExtensionRequest

        registration = self.user_repository.get_vpn_registration(
            request["vpn_registration_id"]
        )
        if (
            registration is None
            or registration["telegram_id"] != request["telegram_id"]
            or registration["xui_client_id"] != request["xui_client_id"]
        ):
            raise InvalidExtensionRequest

        owner = self.user_repository.get(request["telegram_id"])
        owner_comment = XUIService.build_client_comment(
            request["telegram_id"],
            owner.get("first_name") if owner else None,
            owner.get("last_name") if owner else None,
            owner.get("username") if owner else None,
        )

        now = self.clock()
        client = await self.xui.get_client_state(
            registration["xui_client_id"],
            request["telegram_id"],
        )
        if client is None:
            self.user_repository.clear_vpn_registration(registration["id"])
            raise MissingVPNClient

        live_expiry_ms = int(client.get("expiryTime", 0) or 0)
        live_expiry = (
            datetime.fromtimestamp(live_expiry_ms / 1000, timezone.utc)
            if live_expiry_ms > 0
            else None
        )
        base_expiry = live_expiry if live_expiry and live_expiry > now else now
        new_expiry = base_expiry + timedelta(hours=hours)

        await self.xui.extend_client(
            inbound_id=registration["xui_inbound_id"],
            client_id=registration["xui_client_id"],
            expiry_time_ms=int(new_expiry.timestamp() * 1000),
            comment=owner_comment,
        )
        verification = await self.xui.get_client_state(
            registration["xui_client_id"],
            request["telegram_id"],
        )
        if verification is None:
            raise XUIServiceError("3X-UI client disappeared after extension")

        verified_expiry_ms = int(verification.get("expiryTime", 0) or 0)
        if abs(verified_expiry_ms - int(new_expiry.timestamp() * 1000)) > 1000:
            raise XUIServiceError("3X-UI did not persist the requested expiry")

        verified_expiry = datetime.fromtimestamp(
            verified_expiry_ms / 1000,
            timezone.utc,
        )
        expires_at = verified_expiry.strftime("%Y-%m-%d %H:%M:%S UTC")
        if self.user_repository.extend_vpn_registration(
            registration["id"],
            expires_at,
        ) is None:
            raise XUIServiceError("Could not update local VPN registration")

        handled_at = now.strftime("%Y-%m-%d %H:%M:%S UTC")
        if self.user_repository.handle_extension_request(
            request_id,
            handled_by,
            handled_at,
            status="approved",
        ) is None:
            raise ExtensionRequestConflict

        remaining = max(
            verified_expiry - self.clock(),
            timedelta(0),
        )
        return VPNExtensionApproval(
            request=request,
            registration=registration,
            owner=owner,
            expires_at=verified_expiry,
            remaining=remaining,
        )
