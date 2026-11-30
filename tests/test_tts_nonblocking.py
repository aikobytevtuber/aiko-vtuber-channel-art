"""Kokoro generation must not block the asyncio event loop."""

import asyncio
import os
import threading
import unittest

from src.open_llm_vtuber.tts.edge_tts import TTSEngine


class NonBlockingTTSTests(unittest.IsolatedAsyncioTestCase):
    async def test_kokoro_call_runs_off_the_event_loop(self):
        os.environ["TTS_PROVIDER"] = "kokoro"
        engine = TTSEngine()
        gate = threading.Event()

        def fake_kokoro(text, name, final):
            # If this runs on the event-loop thread, release() can never set
            # the gate and we return the sentinel instead of the audio path.
            gate.wait(timeout=1.5)
            return final if gate.is_set() else "BLOCKED"

        engine._kokoro_generate = fake_kokoro

        async def release():
            await asyncio.sleep(0.05)
            gate.set()

        result = await asyncio.wait_for(
            asyncio.gather(engine.async_generate_audio("hi", "x"), release()),
            timeout=4,
        )

        self.assertEqual(
            result[0],
            engine.generate_cache_file_name("x", "mp3"),
            "Kokoro generation blocked the event loop",
        )


if __name__ == "__main__":
    unittest.main()
