"""A daily-quota 429 must fail fast instead of burning 4 retries / ~42s."""

import unittest

import httpx
from openai import RateLimitError

from src.open_llm_vtuber.agent.stateless_llm.openai_compatible_llm import AsyncLLM

QUOTA_ERROR = (
    "You exceeded your current quota, please check your plan and billing details. "
    "Quota exceeded for metric: generate_content_free_tier_requests, "
    "limit: 20, model: gemini-3-flash. Please retry in 9h8m26s."
)


def _response(message):
    request = httpx.Request("POST", "http://localhost/v1/chat/completions")
    return httpx.Response(429, json={"error": {"message": message}}, request=request)


def quota_error():
    return RateLimitError(QUOTA_ERROR, response=_response(QUOTA_ERROR), body=None)


class QuotaFailFastTests(unittest.IsolatedAsyncioTestCase):
    async def test_daily_quota_error_is_not_retried(self):
        llm = AsyncLLM(model="test", base_url="http://localhost:1/v1", llm_api_key="x")
        calls = []

        async def fake_create(**kwargs):
            calls.append(1)
            raise quota_error()

        llm.client.chat.completions.create = fake_create

        chunks = [
            chunk
            async for chunk in llm.chat_completion(
                [{"role": "user", "content": "hi"}], system="be Aiko"
            )
        ]

        self.assertEqual(len(calls), 1, "daily quota must not be retried")
        self.assertTrue(chunks, "one in-character fallback should be produced")

    async def test_transient_rate_limit_is_still_retried(self):
        llm = AsyncLLM(model="test", base_url="http://localhost:1/v1", llm_api_key="x")
        calls = []

        async def fake_create(**kwargs):
            calls.append(1)
            if len(calls) < 3:
                message = "Rate limit hit, try again shortly"
                raise RateLimitError(message, response=_response(message), body=None)
            raise AssertionError("test should stop before a real stream")

        llm.client.chat.completions.create = fake_create
        # Patch the backoff sleep so the test stays fast.
        import src.open_llm_vtuber.agent.stateless_llm.openai_compatible_llm as mod

        original = mod.asyncio.sleep
        mod.asyncio.sleep = lambda _: original(0)
        try:
            with self.assertRaises(AssertionError):
                [
                    chunk
                    async for chunk in llm.chat_completion(
                        [{"role": "user", "content": "hi"}], system="be Aiko"
                    )
                ]
        finally:
            mod.asyncio.sleep = original

        self.assertEqual(len(calls), 3, "short-term rate limits should still retry")


if __name__ == "__main__":
    unittest.main()
