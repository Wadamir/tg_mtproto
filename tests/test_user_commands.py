import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock

from bot.user.commands import _ensure_registered


class EnsureRegisteredTests(unittest.TestCase):
    def test_target_id_uses_no_sender_profile_for_different_user(self):
        repository = MagicMock()
        repository.ensure_user_exists.return_value = {"telegram_id": 999}
        sender = SimpleNamespace(
            id=123,
            first_name="Admin",
            last_name="One",
            username="admin",
            language_code="ru",
        )
        message = SimpleNamespace(from_user=sender)

        result = _ensure_registered(
            message,
            repository,
            telegram_id=999,
        )

        self.assertEqual(result["telegram_id"], 999)
        call = repository.ensure_user_exists.call_args.kwargs
        self.assertEqual(call["telegram_id"], 999)
        self.assertIsNone(call["first_name"])
        self.assertIsNone(call["last_name"])
        self.assertIsNone(call["username"])
        self.assertIsNone(call["language_code"])
