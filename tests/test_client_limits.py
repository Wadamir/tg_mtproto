import unittest

from bot.workers.client_limits import _find_matching_client


class ClientLimitMatchingTests(unittest.TestCase):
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
