#!/usr/bin/env python3
import sys, os, time

def main():
    if len(sys.argv) < 3:
        print("Usage: kokoro_tts.py <text> <output.wav>", file=sys.stderr)
        sys.exit(1)
    text = sys.argv[1]
    out_path = sys.argv[2]
    voice = os.getenv("KOKORO_VOICE", "af_heart")
    speed = float(os.getenv("KOKORO_SPEED", "1.04"))

    from kokoro_onnx import Kokoro
    import soundfile as sf

    model_path = os.getenv("KOKORO_MODEL", "models/kokoro-v1.0.onnx")
    voices_path = os.getenv("KOKORO_VOICES", "models/voices-v1.0.bin")

    kokoro = Kokoro(model_path, voices_path)
    samples, sample_rate = kokoro.create(text, voice=voice, speed=speed)
    sf.write(out_path, samples, sample_rate)
    print(out_path)

if __name__ == "__main__":
    main()
