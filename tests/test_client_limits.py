import unittest

from bot.workers.client_limits import (
    _find_matching_client,
    _is_limit_reached,
)


class ClientLimitMatchingTests(unittest.TestCase):
    def test_reads_totalgb_as_gigabytes_when_value_is_small(self):
        reached, _, limit, reason = _is_limit_reached({
            "up": 10,
            "down": 10,
            "totalGB": 20,
        })

        self.assertFalse(reached)
        self.assertEqual(limit, 20 * 1024 * 1024 * 1024)
        self.assertEqual(reason, "")

    def test_reads_totalgb_as_bytes_when_value_is_large(self):
        limit_in_bytes = 20 * 1024 * 1024 * 1024
        reached, _, limit, reason = _is_limit_reached({
            "up": limit_in_bytes,
            "down": 0,
            "totalGB": limit_in_bytes,
        })

        self.assertTrue(reached)
        self.assertEqual(limit, limit_in_bytes)
        self.assertEqual(reason, "traffic_limit")

    def test_matches_by_xui_client_uuid_not_email(self):
        clients = [
            {
                "id": "uuid-client-1",
                "email": "tg_123_2026-12-04",
            }
        ]
        registration = {
            "xui_client_id": "uuid-client-1",
        }

        matching = _find_matching_client(clients, registration)

        self.assertEqual(matching["email"], "tg_123_2026-12-04")

    def test_does_not_match_email_against_uuid(self):
        clients = [
            {
                "id": "uuid-client-1",
                "email": "tg_123_2026-12-04",
            }
        ]
        registration = {
            "xui_client_id": "tg_123_2026-12-04",
        }

        matching = _find_matching_client(clients, registration)

        self.assertIsNone(matching)


if __name__ == "__main__":
    unittest.main()
