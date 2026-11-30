"""Regression: a client connecting while a broadcast is in flight must not crash."""

import asyncio
import unittest

from src.open_llm_vtuber.proxy_handler import ProxyHandler


class FakeSocket:
    def __init__(self, on_send=None):
        self.messages = []
        self.on_send = on_send

    async def send_json(self, message):
        self.messages.append(message)
        if self.on_send:
            await self.on_send()
        await asyncio.sleep(0)  # yield, like a real socket write


class ProxyBroadcastRaceTests(unittest.IsolatedAsyncioTestCase):
    async def test_connect_during_broadcast_does_not_break_iteration(self):
        handler = ProxyHandler()
        first = FakeSocket()
        second = FakeSocket()
        handler.clients["first"] = first
        handler.clients["second"] = second

        # Simulate a third client joining while the first send is awaited.
        async def join_mid_broadcast():
            handler.clients["third"] = FakeSocket()

        first.on_send = join_mid_broadcast
        handler.disconnect = lambda: asyncio.sleep(0)  # avoid real teardown

        await handler.broadcast_to_clients({"type": "audio", "audio": "x"})

        self.assertEqual(len(first.messages), 1)
        self.assertEqual(len(second.messages), 1)
        self.assertIn("third", handler.clients)


if __name__ == "__main__":
    unittest.main()
