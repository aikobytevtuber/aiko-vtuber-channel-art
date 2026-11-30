#!/usr/bin/env python3
"""Benchmark Kokoro TTS on this CPU, apply the studio filter, and play it.

Run with: .venv-kokoro/bin/python tools/test_kokoro_offline.py "Hello..."
"""
import argparse
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STUDIO_FILTER = (
    "highpass=f=90,"
    "equalizer=f=240:t=q:w=100:g=2,"
    "equalizer=f=8000:t=q:w=1000:g=-3,"
    "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB,"
    "acompressor=threshold=-20dB:ratio=3:attack=5:release=50,"
    "alimiter=limit=-1.5dB,"
    "afade=t=in:st=0:d=0.015,"
    "areverse,silenceremove=start_periods=1:start_duration=0.12:"
    "start_threshold=-45dB,afade=t=in:st=0:d=0.04,areverse"
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("text", nargs="?",
                        default="Hello, I am Aiko. This is a clean offline Kokoro voice test.")
    parser.add_argument("--voice", default=os.getenv("KOKORO_VOICE", "af_heart"))
    parser.add_argument("--speed", type=float, default=float(os.getenv("KOKORO_SPEED", "1.04")))
    parser.add_argument("--no-play", action="store_true")
    args = parser.parse_args()

    from kokoro_onnx import Kokoro
    import soundfile as sf

    model = os.getenv("KOKORO_MODEL", os.path.join(ROOT, "models", "kokoro-v1.0.onnx"))
    voices = os.getenv("KOKORO_VOICES", os.path.join(ROOT, "models", "voices-v1.0.bin"))
    cache = os.path.join(ROOT, "cache")
    os.makedirs(cache, exist_ok=True)
    wav = os.path.join(cache, "kokoro_bench.wav")
    mp3 = os.path.join(cache, "kokoro_bench.mp3")

    t0 = time.perf_counter()
    kokoro = Kokoro(model, voices)
    t1 = time.perf_counter()
    samples, sample_rate = kokoro.create(args.text, voice=args.voice, speed=args.speed)
    t2 = time.perf_counter()
    sf.write(wav, samples, sample_rate)
    if shutil.which("ffmpeg"):
        subprocess.run(
            ["ffmpeg", "-y", "-i", wav, "-af", STUDIO_FILTER,
             "-codec:a", "libmp3lame", "-q:a", "3", mp3],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )
    t3 = time.perf_counter()

    print(f"voice={args.voice} speed={args.speed} sample_rate={sample_rate}")
    print(f"model_load={t1 - t0:.3f}s")
    print(f"synthesis={t2 - t1:.3f}s")
    print(f"filter={t3 - t2:.3f}s")
    print(f"TOTAL_GENERATION={t3 - t0:.3f}s")
    print(f"file={mp3 if os.path.exists(mp3) else wav}")

    if not args.no_play and sys.platform == "darwin" and shutil.which("afplay"):
        subprocess.run(["afplay", mp3 if os.path.exists(mp3) else wav])


if __name__ == "__main__":
    main()
