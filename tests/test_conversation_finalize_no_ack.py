"""A missing playback ack must not strand the conversation queue forever."""

import asyncio
import json
import unittest

from src.open_llm_vtuber.conversations.conversation_utils import (
    finalize_conversation_turn,
)
from src.open_llm_vtuber.conversations.tts_manager import TTSTaskManager


class FinalizeWithoutAckTests(unittest.IsolatedAsyncioTestCase):
    async def test_chain_end_is_sent_when_client_never_acknowledges_playback(self):
        tts_manager = TTSTaskManager()
        tts_manager.task_list.append(asyncio.create_task(asyncio.sleep(0)))
        sent = []

        async def websocket_send(message: str) -> None:
            sent.append(json.loads(message))

        # The real bug: this never returned because no ack ever arrives.
        await asyncio.wait_for(
            finalize_conversation_turn(
                tts_manager,
                websocket_send,
                "gone-client",
                playback_ack_timeout=0.05,
            ),
            timeout=1.0,
        )

        types = [message.get("type") for message in sent]
        self.assertIn("force-new-message", types)
        self.assertIn("control", types)
        chain_end = [m for m in sent if m.get("type") == "control"
                     and m.get("text") == "conversation-chain-end"]
        self.assertTrue(chain_end, "proxy needs chain-end to unlock the chat queue")


    async def test_default_config_does_not_wait_a_minute_for_missing_ack(self):
        tts_manager = TTSTaskManager()
        tts_manager.task_list.append(asyncio.create_task(asyncio.sleep(0)))
        sent = []

        async def websocket_send(message: str) -> None:
            sent.append(json.loads(message))

        # Production default must release chat promptly even when the OBS
        # frontend never sends its playback acknowledgement.
        await asyncio.wait_for(
            finalize_conversation_turn(tts_manager, websocket_send, "obs-client"),
            timeout=2.0,
        )

        self.assertIn(
            "conversation-chain-end",
            [m.get("text") for m in sent if m.get("type") == "control"],
        )


if __name__ == "__main__":
    unittest.main()
