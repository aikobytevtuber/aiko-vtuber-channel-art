#!/usr/bin/env python3
"""Resident, 100% offline Kokoro TTS service.

Keeps the ONNX model in memory so each sentence costs ~3-5s instead of ~20s.
Endpoints: GET /health, POST /tts {"text", "out", "voice"?, "speed"?}
"""
import os

os.environ.setdefault("OMP_NUM_THREADS", "4")
os.environ.setdefault("ORT_LOGGING_LEVEL", "3")

import json
import shutil
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL = os.getenv("KOKORO_MODEL", os.path.join(ROOT, "models", "kokoro-v1.0.fp16.onnx"))
VOICES = os.getenv("KOKORO_VOICES", os.path.join(ROOT, "models", "voices-v1.0.bin"))
VOICE = os.getenv("KOKORO_VOICE", "af_heart")
SPEED = float(os.getenv("KOKORO_SPEED", "1.08"))
PORT = int(os.getenv("KOKORO_PORT", "12394"))
STUDIO_FILTER = (
    "highpass=f=90,"
    "equalizer=f=240:t=q:w=100:g=2,"
    "equalizer=f=8000:t=q:w=1000:g=-3,"
    # Keep this in sync with src/open_llm_vtuber/tts/edge_tts.py.
    "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB,"
    "acompressor=threshold=-20dB:ratio=3:attack=5:release=50,"
    "alimiter=limit=-1.5dB,"
    "afade=t=in:st=0:d=0.015,"
    "areverse,silenceremove=start_periods=1:start_duration=0.12:"
    "start_threshold=-45dB,afade=t=in:st=0:d=0.04,areverse"
)

_engine = None
_lock = threading.Lock()


def load_engine():
    global _engine
    if _engine is None:
        from kokoro_onnx import Kokoro
        started = time.perf_counter()
        _engine = Kokoro(MODEL, VOICES)
        print(f"Kokoro model loaded in {time.perf_counter() - started:.2f}s", flush=True)
    return _engine


def synthesize(text, out_path, voice, speed):
    with _lock:
        started = time.perf_counter()
        samples, sample_rate = load_engine().create(text, voice=voice, speed=speed)
        import soundfile as sf
        wav_path = out_path + ".tmp.wav"
        sf.write(wav_path, samples, sample_rate)
        if shutil.which("ffmpeg"):
            subprocess.run(
                ["ffmpeg", "-y", "-i", wav_path, "-af", STUDIO_FILTER,
                 "-codec:a", "libmp3lame", "-q:a", "3", out_path],
                check=True, timeout=60, stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
            )
            os.remove(wav_path)
        else:
            shutil.move(wav_path, out_path)
        return time.perf_counter() - started


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/health"):
            self._send(200, {"ready": True, "model": os.path.basename(MODEL)})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        if not self.path.startswith("/tts"):
            self._send(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(length))
            text = data["text"]
            out_path = os.path.abspath(data["out"])
            os.makedirs(os.path.dirname(out_path), exist_ok=True)
            seconds = synthesize(
                text, out_path, data.get("voice", VOICE), float(data.get("speed", SPEED))
            )
            self._send(200, {"ok": True, "seconds": round(seconds, 3), "file": out_path})
            print(f"tts {seconds:.2f}s: {text[:60]}", flush=True)
        except Exception as exc:
            self._send(500, {"ok": False, "error": str(exc)})
            print(f"tts error: {exc}", flush=True)


def main():
    load_engine()
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Kokoro TTS service on http://127.0.0.1:{PORT}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
