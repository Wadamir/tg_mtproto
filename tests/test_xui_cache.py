import asyncio
import unittest
from unittest.mock import AsyncMock

from bot.services.xui import XUIService


class XUIClientCacheTests(unittest.IsolatedAsyncioTestCase):
    async def test_session_is_reused_and_closed(self):
        xui = XUIService(
            panel_url="https://127.0.0.1:8443/panel/",
            api_token="test",
        )

        first = await xui._get_session()
        second = await xui._get_session()

        self.assertIs(first, second)
        await xui.close()
        self.assertTrue(first.closed)

    async def test_repeated_usage_calls_use_cache(self):
        xui = XUIService(
            panel_url="https://127.0.0.1:8443/panel/",
            api_token="test",
            clients_cache_ttl_seconds=20,
        )
        xui._fetch_client_usage = AsyncMock(
            return_value=[{"id": "uuid-1", "email": "tg_1"}]
        )

        first = await xui.list_client_usage()
        second = await xui.list_client_usage()

        self.assertEqual(first, [{"id": "uuid-1", "email": "tg_1"}])
        self.assertEqual(second, first)
        xui._fetch_client_usage.assert_awaited_once()

    async def test_parallel_usage_calls_share_one_fetch(self):
        xui = XUIService(
            panel_url="https://127.0.0.1:8443/panel/",
            api_token="test",
            clients_cache_ttl_seconds=20,
        )

        async def fetch():
            await asyncio.sleep(0.01)
            return [{"id": "uuid-1"}]

        xui._fetch_client_usage = AsyncMock(side_effect=fetch)

        results = await asyncio.gather(
            xui.list_client_usage(),
            xui.list_client_usage(),
            xui.list_client_usage(),
        )

        self.assertTrue(all(result == [{"id": "uuid-1"}] for result in results))
        xui._fetch_client_usage.assert_awaited_once()

    async def test_invalidation_forces_refresh(self):
        xui = XUIService(
            panel_url="https://127.0.0.1:8443/panel/",
            api_token="test",
            clients_cache_ttl_seconds=20,
        )
        xui._fetch_client_usage = AsyncMock(
            side_effect=[
                [{"id": "uuid-1"}],
                [{"id": "uuid-2"}],
            ]
        )

        await xui.list_client_usage()
        await xui._invalidate_clients_cache()
        refreshed = await xui.list_client_usage()

        self.assertEqual(refreshed, [{"id": "uuid-2"}])
        self.assertEqual(xui._fetch_client_usage.await_count, 2)


if __name__ == "__main__":
    unittest.main()
