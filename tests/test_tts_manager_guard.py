"""The TTS manager must not hand technical errors to a voice engine."""

import asyncio
import json
import os
import tempfile
import unittest
import warnings
import wave

from src.open_llm_vtuber.agent.output_types import Actions, DisplayText
from src.open_llm_vtuber.conversations.tts_manager import TTSTaskManager
from src.open_llm_vtuber.tts.speech_safety import FALLBACK_LINE

ERROR = "Error calling the chat endpoint: Rate limit exceeded. See the logs."


class RecordingTTS:
    def __init__(self, audio_path) -> None:
        self.audio_path = audio_path
        self.texts = []

    async def async_generate_audio(self, text, file_name_no_ext):
        self.texts.append(text)
        return self.audio_path

    def remove_file(self, path):
        pass


class TTSManagerGuardTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        fd, self.audio_path = tempfile.mkstemp(suffix=".wav")
        os.close(fd)
        with wave.open(self.audio_path, "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(16000)
            wav.writeframes(b"\x00\x40" * 160)

    def tearDown(self):
        os.remove(self.audio_path)

    async def test_raw_error_is_replaced_by_one_fallback_then_silence(self):
        warnings.simplefilter("ignore", ResourceWarning)
        manager = TTSTaskManager()
        engine = RecordingTTS(self.audio_path)
        sent = []

        async def send(payload):
            sent.append(json.loads(payload))

        display = DisplayText(text="hiccup", name="Aiko")
        for _ in range(2):
            await manager.speak(
                tts_text=ERROR,
                display_text=display,
                actions=Actions(),
                live2d_model=None,
                tts_engine=engine,
                websocket_send=send,
            )
            await asyncio.sleep(0.05)

        self.assertEqual(engine.texts, [FALLBACK_LINE])
        self.assertEqual(len(sent), 2)
        self.assertIsNotNone(sent[0]["audio"])
        self.assertIsNone(sent[1]["audio"])


if __name__ == "__main__":
    unittest.main()
