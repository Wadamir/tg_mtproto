import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock

from bot.services.vpn_extension_service import (
    InvalidExtensionRequest,
    VPNExtensionService,
)


class FakeUserRepository:
    def __init__(self):
        self.request = None
        self.registration = {
            "id": 10,
            "telegram_id": 123,
            "xui_client_id": "client-1",
            "xui_inbound_id": 1,
        }
        self.owner = {
            "telegram_id": 123,
            "first_name": "Test",
            "last_name": "User",
            "username": "tester",
            "language": "en",
        }

    def get_extension_request(self, request_id):
        return self.request

    def get_vpn_registration(self, registration_id):
        return self.registration

    def get(self, telegram_id):
        return self.owner

    def extend_vpn_registration(self, registration_id, expires_at):
        return self.registration

    def handle_extension_request(self, request_id, handled_by, handled_at, status):
        if self.request["status"] != "pending":
            return None
        self.request["status"] = status
        return self.request

    def clear_vpn_registration(self, registration_id):
        return self.registration


class VPNExtensionServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.now = datetime(2026, 12, 4, 15, 0, tzinfo=timezone.utc)
        self.repo = FakeUserRepository()
        self.repo.request = {
            "id": 20,
            "telegram_id": 123,
            "vpn_registration_id": 10,
            "xui_client_id": "client-1",
            "status": "pending",
        }
        self.xui = AsyncMock()

    async def test_approve_calculates_from_live_expiry_and_persists(self):
        live_expiry_ms = int(
            (self.now + timedelta(hours=48)).timestamp() * 1000
        )
        self.xui.get_client_state = AsyncMock(
            side_effect=[
                {"expiryTime": live_expiry_ms},
                {"expiryTime": int(
                    (self.now + timedelta(hours=72)).timestamp() * 1000
                )},
            ]
        )
        self.xui.extend_client = AsyncMock()
        service = VPNExtensionService(
            self.repo,
            self.xui,
            allowed_hours=(24, 168),
            clock=lambda: self.now,
        )

        approval = await service.approve(20, 24, 999)

        self.xui.extend_client.assert_awaited_once()
        self.assertEqual(approval.expires_at, self.now + timedelta(hours=72))
        self.assertEqual(self.repo.request["status"], "approved")

    async def test_approve_rejects_hours_outside_allowlist(self):
        service = VPNExtensionService(
            self.repo,
            self.xui,
            allowed_hours=(24, 168),
            clock=lambda: self.now,
        )

        with self.assertRaises(InvalidExtensionRequest):
            await service.approve(20, 2, 999)

    async def test_approve_rejects_second_processing(self):
        live_expiry_ms = int(
            (self.now + timedelta(hours=48)).timestamp() * 1000
        )
        self.xui.get_client_state = AsyncMock(
            side_effect=[
                {"expiryTime": live_expiry_ms},
                {"expiryTime": int(
                    (self.now + timedelta(hours=72)).timestamp() * 1000
                )},
            ]
        )
        self.xui.extend_client = AsyncMock()
        service = VPNExtensionService(
            self.repo,
            self.xui,
            allowed_hours=(24,),
            clock=lambda: self.now,
        )
        await service.approve(20, 24, 999)
        self.repo.request["status"] = "approved"

        with self.assertRaises(InvalidExtensionRequest):
            await service.approve(20, 24, 999)


if __name__ == "__main__":
    unittest.main()
