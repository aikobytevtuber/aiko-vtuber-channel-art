"""Studio filters must trim Kokoro's silent chunk edges for smoother speech."""

import importlib.util
import math
import os
import subprocess
import tempfile
import unittest
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _filters():
    from src.open_llm_vtuber.tts import edge_tts

    yield "tts_engine", edge_tts.STUDIO_FILTER

    spec = importlib.util.spec_from_file_location(
        "kokoro_service", os.path.join(ROOT, "tools", "kokoro_service.py")
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    yield "kokoro_service", module.STUDIO_FILTER


def _padded_tone(path):
    rate = 24000
    samples = [0] * int(0.25 * rate)
    samples += [
        int(8000 * math.sin(2 * math.pi * 440 * i / rate))
        for i in range(int(0.6 * rate))
    ]
    samples += [0] * int(0.25 * rate)
    with wave.open(path, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(b"".join(int(s).to_bytes(2, "little", signed=True) for s in samples))


def _padded_tone_with_internal_pause(path):
    rate = 24000
    def tone(seconds):
        return [
            int(8000 * math.sin(2 * math.pi * 440 * i / rate))
            for i in range(int(seconds * rate))
        ]

    samples = [0] * int(0.25 * rate)
    samples += tone(0.5) + [0] * int(0.2 * rate) + tone(0.5)
    samples += [0] * int(0.25 * rate)
    with wave.open(path, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(b"".join(int(s).to_bytes(2, "little", signed=True) for s in samples))


def _duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True, check=True,
    )
    return float(out.stdout.strip())


class AudioSmoothingTests(unittest.TestCase):
    def test_filters_trim_silent_edges_between_sentences(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "padded.wav")
            _padded_tone(src)
            self.assertGreater(_duration(src), 1.0)

            for name, audio_filter in _filters():
                with self.subTest(filter_source=name):
                    dst = os.path.join(tmp, f"{name}.wav")
                    subprocess.run(
                        ["ffmpeg", "-y", "-v", "error", "-i", src,
                         "-af", audio_filter, "-ac", "1", "-ar", "24000",
                         "-c:a", "pcm_s16le", dst],
                        capture_output=True, check=True,
                    )
                    # 0.25s leading + 0.25s trailing silence must be gone.
                    self.assertLess(
                        _duration(dst), 0.85,
                        f"{name} leaves dead air at chunk boundaries",
                    )


    def test_filters_keep_internal_pauses_between_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "paused.wav")
            _padded_tone_with_internal_pause(src)
            self.assertGreater(_duration(src), 1.5)

            for name, audio_filter in _filters():
                with self.subTest(filter_source=name):
                    dst = os.path.join(tmp, f"{name}_paused.wav")
                    subprocess.run(
                        ["ffmpeg", "-y", "-v", "error", "-i", src,
                         "-af", audio_filter, "-ac", "1", "-ar", "24000",
                         "-c:a", "pcm_s16le", dst],
                        capture_output=True, check=True,
                    )
                    duration = _duration(dst)
                    # Both tones (~1.0s) must survive; only the 0.5s of edge
                    # padding may be trimmed.
                    self.assertGreater(
                        duration, 1.0,
                        f"{name} truncated speech at an internal pause",
                    )
                    self.assertLess(duration, 1.35)


if __name__ == "__main__":
    unittest.main()
