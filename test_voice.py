#!/usr/bin/env python3
"""CLI test: generate and play a TTS sample."""
import sys, os, subprocess, asyncio
sys.path.insert(0, "src")
from open_llm_vtuber.tts.edge_tts import TTSEngine

async def main():
    text = " ".join(sys.argv[1:]) or "Hello! I am Aiko, your AI VTuber."
    engine = TTSEngine()
    path = await engine.async_generate_audio(text, "cli_test")
    print("Generated:", path)
    if sys.platform == "darwin" and os.path.exists(path) and subprocess.run(["which","afplay"], capture_output=True).returncode == 0:
        subprocess.run(["afplay", path])

if __name__ == "__main__":
    asyncio.run(main())
