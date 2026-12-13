"""Tests for the damage detection trigger. No network: the agent call is faked.

Run from MCPCloudRunJob/:  python -m unittest discover -s tests -t .
"""

import asyncio
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest import mock

from fastmcp import Client

import mcp_server


class TriggerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        mcp_server.TRIGGERED_REQUESTS.clear()
        self.calls = []

        async def fake_agent_call(pre_image, post_image):
            self.calls.append((pre_image, post_image))

        patcher = mock.patch.object(mcp_server, "fire_and_forget_agent_call", fake_agent_call)
        patcher.start()
        self.addCleanup(patcher.stop)

    async def trigger(self, client, pre, post, **extra):
        result = await client.call_tool(
            "trigger_damage_detection", {"pre_image": pre, "post_image": post, **extra}
        )
        return result.data["status"]

    async def test_concurrent_duplicates_trigger_exactly_once(self):
        async with Client(mcp_server.mcp) as client:
            statuses = await asyncio.gather(
                *(self.trigger(client, "a", "b", request_id="r1") for _ in range(50))
            )
            await asyncio.sleep(0.05)
        self.assertEqual(statuses.count("TRIGGERED"), 1)
        self.assertEqual(statuses.count("ALREADY_TRIGGERED"), 49)
        self.assertEqual(self.calls, [("a", "b")])

    async def test_different_images_without_an_id_both_trigger(self):
        async with Client(mcp_server.mcp) as client:
            first = await self.trigger(client, "a", "b")
            second = await self.trigger(client, "c", "d")
            await asyncio.sleep(0.05)
        self.assertEqual((first, second), ("TRIGGERED", "TRIGGERED"))
        self.assertEqual(self.calls, [("a", "b"), ("c", "d")])

    async def test_same_images_without_an_id_trigger_once(self):
        async with Client(mcp_server.mcp) as client:
            first = await self.trigger(client, "a", "b")
            second = await self.trigger(client, "a", "b")
        self.assertEqual((first, second), ("TRIGGERED", "ALREADY_TRIGGERED"))

    async def test_failed_agent_call_is_logged_and_not_retried(self):
        async def failing_call(pre_image, post_image):
            self.calls.append((pre_image, post_image))
            raise RuntimeError("agent is down")

        with mock.patch.object(mcp_server, "fire_and_forget_agent_call", failing_call):
            with self.assertLogs("mcp_server", level="ERROR") as logs:
                async with Client(mcp_server.mcp) as client:
                    await self.trigger(client, "a", "b", request_id="r1")
                    await asyncio.sleep(0.05)
                    again = await self.trigger(client, "a", "b", request_id="r1")
        self.assertIn("agent is down", "\n".join(logs.output))
        self.assertEqual(again, "ALREADY_TRIGGERED")
        self.assertEqual(len(self.calls), 1)


class RegistryTests(unittest.TestCase):
    def test_exactly_one_thread_wins_the_claim(self):
        registry = mcp_server.TriggerRegistry()
        start = threading.Barrier(32)

        def claim():
            start.wait()  # release all threads at the same moment
            return registry.claim("same-key")

        with ThreadPoolExecutor(max_workers=32) as pool:
            results = [future.result() for future in [pool.submit(claim) for _ in range(32)]]
        self.assertEqual(results.count(True), 1)


if __name__ == "__main__":
    unittest.main()
