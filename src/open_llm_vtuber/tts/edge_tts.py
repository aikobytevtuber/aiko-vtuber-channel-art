import sys
import os
import json
import asyncio
import subprocess
import shutil
import time
import urllib.request

import edge_tts
from loguru import logger
from .tts_interface import TTSInterface

try:
    from gtts import gTTS
    _HAS_GTTS = True
except Exception:
    _HAS_GTTS = False

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)


def _load_env_file():
    """Minimal .env loader: project values never override real env vars."""
    path = os.path.join(PROJECT_ROOT, ".env")
    if not os.path.isfile(path):
        return
    try:
        with open(path, encoding="utf-8") as handle:
            for line in handle:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
    except OSError as exc:
        logger.warning(f"Could not read .env: {exc}")


_load_env_file()


def _resolve(path):
    return path if os.path.isabs(path) else os.path.join(PROJECT_ROOT, path)


# Studio filter chain (ffmpeg -af)
STUDIO_FILTER = (
    "highpass=f=90,"
    "equalizer=f=240:t=q:w=100:g=2,"
    "equalizer=f=8000:t=q:w=1000:g=-3,"
    # Kokoro pads every sentence with silence. Trim both edges, but use a
    # reversed pass for the tail so pauses between words are preserved.
    "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB,"
    "acompressor=threshold=-20dB:ratio=3:attack=5:release=50,"
    "alimiter=limit=-1.5dB,"
    "afade=t=in:st=0:d=0.015,"
    "areverse,silenceremove=start_periods=1:start_duration=0.12:"
    "start_threshold=-45dB,afade=t=in:st=0:d=0.04,areverse"
)


class TTSEngine(TTSInterface):
    def __init__(self, voice=None, pitch=None, rate=None):
        self.provider = os.getenv("TTS_PROVIDER", "edge").lower()
        self.voice = voice or os.getenv("EDGE_TTS_VOICE", "en-US-AnaNeural")
        self.pitch = pitch or os.getenv("EDGE_TTS_PITCH", "+6Hz")
        self.rate = rate or os.getenv("EDGE_TTS_RATE", "+9%")

        self.temp_audio_file = "temp"
        self.file_extension = "mp3"
        self.new_audio_dir = "cache"
        os.makedirs(self.new_audio_dir, exist_ok=True)

        self._edge_disabled_until = 0.0
        self._fallback_voice = os.getenv("MACOS_FALLBACK_VOICE", "Anna")
        logger.info(f"TTS engine ready: provider={self.provider}")

    def _kokoro_generate(self, text, file_name_no_ext, final_name):
        """Generate audio fully offline via Kokoro ONNX (separate venv)."""
        raw_name = self.generate_cache_file_name(file_name_no_ext, "wav")
        python = _resolve(
            os.getenv("KOKORO_PYTHON", ".venv-kokoro/bin/python")
        )
        script = _resolve(os.getenv("KOKORO_SCRIPT", "tools/kokoro_tts.py"))
        env = {
            **os.environ,
            "KOKORO_MODEL": _resolve(
                os.getenv("KOKORO_MODEL", "models/kokoro-v1.0.onnx")
            ),
            "KOKORO_VOICES": _resolve(
                os.getenv("KOKORO_VOICES", "models/voices-v1.0.bin")
            ),
            "KOKORO_VOICE": os.getenv("KOKORO_VOICE", "af_heart"),
            "KOKORO_SPEED": os.getenv("KOKORO_SPEED", "1.08"),
        }
        payload = {
            "text": text,
            "out": final_name,
            "voice": env["KOKORO_VOICE"],
            "speed": float(env["KOKORO_SPEED"]),
        }
        endpoint = os.getenv("KOKORO_SERVICE", "http://127.0.0.1:12394")
        try:
            request = urllib.request.Request(
                f"{endpoint}/tts",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request, timeout=90) as response:
                json.loads(response.read())
            return final_name
        except Exception as exc:
            logger.warning(f"Kokoro service unavailable ({exc}); using one-shot process.")

        # Service not running (e.g. CLI test): load the model in a subprocess.
        try:
            subprocess.run(
                [python, script, text, raw_name],
                check=True, timeout=120, stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE, env=env,
            )
            return self._postprocess(raw_name, final_name)
        except Exception as exc:
            logger.error(f"Kokoro TTS failed: {exc}")
            try:
                os.remove(raw_name)
            except OSError:
                pass
            return None

    async def async_generate_audio(self, text, file_name_no_ext=None):
        file_name = self.generate_cache_file_name(file_name_no_ext, self.file_extension)
        raw_name = self.generate_cache_file_name(file_name_no_ext, "raw.mp3")

        # Kokoro mode stays 100% offline: no Edge/gTTS network fallback.
        if self.provider == "kokoro":
            # The service call uses blocking urllib; keep the event loop free so
            # chat/websocket heartbeats are handled during long synthesis.
            result = await asyncio.to_thread(
                self._kokoro_generate, text, file_name_no_ext, file_name
            )
            if result:
                return result
            logger.warning("Kokoro failed; using offline macOS 'say' fallback only.")
            result = await asyncio.to_thread(
                self._generate_with_macos_say, text, file_name_no_ext
            )
            if result:
                self._postprocess(result, file_name)
                try:
                    os.remove(result)
                except OSError:
                    pass
                return file_name
            return None

        if self.provider == "fish":
            logger.warning("Fish Audio provider not implemented yet; falling back to edge/gTTS.")

        # 1) Edge TTS async streaming
        if time.time() >= self._edge_disabled_until:
            try:
                communicate = edge_tts.Communicate(
                    text, self.voice, pitch=self.pitch, rate=self.rate
                )
                await communicate.save(raw_name)
                return self._postprocess(raw_name, file_name)
            except Exception as exc:
                logger.warning(f"Edge TTS unavailable ({exc}); falling back to gTTS/macOS say.")
                self._edge_disabled_until = time.time() + 600

        # 2) gTTS
        if _HAS_GTTS:
            try:
                gTTS(text=text, lang="en").save(raw_name)
                return self._postprocess(raw_name, file_name)
            except Exception as exc:
                logger.warning(f"gTTS unavailable ({exc}); falling back to macOS say.")

        # 3) macOS say (offline)
        result = await asyncio.to_thread(self._generate_with_macos_say, text, file_name_no_ext)
        if result:
            self._postprocess(result, file_name)
            try:
                os.remove(result)
            except OSError:
                pass
            return file_name
        return None

    def _postprocess(self, raw_path, final_path):
        """Apply studio filter chain via ffmpeg; copy raw if unavailable."""
        fallback = lambda: shutil.copyfile(raw_path, final_path)
        if not shutil.which("ffmpeg"):
            try:
                fallback()
            except OSError:
                pass
        else:
            try:
                subprocess.run(
                    ["ffmpeg", "-y", "-i", raw_path, "-af", STUDIO_FILTER,
                     "-codec:a", "libmp3lame", "-q:a", "3", final_path],
                    check=True, timeout=60,
                    stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                )
            except Exception as exc:
                logger.warning(f"Post-processing failed ({exc}); using raw audio.")
                try:
                    fallback()
                except OSError:
                    pass
        try:
            os.remove(raw_path)
        except OSError:
            pass
        return final_path

    def generate_audio(self, text, file_name_no_ext=None):
        try:
            return asyncio.run(self.async_generate_audio(text, file_name_no_ext))
        except RuntimeError:
            loop = asyncio.new_event_loop()
            try:
                return loop.run_until_complete(
                    self.async_generate_audio(text, file_name_no_ext)
                )
            finally:
                loop.close()

    def _generate_with_macos_say(self, text, file_name_no_ext=None):
        if sys.platform != "darwin" or not shutil.which("say") or not shutil.which("ffmpeg"):
            return None
        aiff_name = self.generate_cache_file_name(file_name_no_ext, "aiff")
        mp3_name = self.generate_cache_file_name(file_name_no_ext, "raw.mp3")
        try:
            subprocess.run(
                ["say", "-v", self._fallback_voice, "-r", "190", "-o", aiff_name, text],
                check=True, timeout=60,
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            )
            subprocess.run(
                ["ffmpeg", "-y", "-i", aiff_name, "-codec:a", "libmp3lame",
                 "-q:a", "4", mp3_name],
                check=True, timeout=60,
                stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
            )
            os.remove(aiff_name)
            return mp3_name
        except Exception as exc:
            logger.error(f"macOS 'say' fallback failed: {exc}")
            return None


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("text", nargs="?", default="Hello! I am Aiko, your AI VTuber.")
    args = parser.parse_args()

    async def main():
        engine = TTSEngine()
        path = await engine.async_generate_audio(args.text, "cli_test")
        print("Generated:", path)
        if sys.platform == "darwin" and path and shutil.which("afplay"):
            subprocess.run(["afplay", path])

    asyncio.run(main())
