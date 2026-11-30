#!/usr/bin/env python3
"""Download the Kokoro ONNX release files into models/ if missing."""
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1"
FILES = {
    "kokoro-v1.0.onnx": 300 * 1024 * 1024,
    "kokoro-v1.0.fp16.onnx": 150 * 1024 * 1024,
    "voices-v1.0.bin": 26 * 1024 * 1024,
}


def main():
    models = os.path.join(ROOT, "models")
    os.makedirs(models, exist_ok=True)
    for name, minimum in FILES.items():
        path = os.path.join(models, name)
        if os.path.isfile(path) and os.path.getsize(path) >= minimum:
            print(f"OK       {name} ({os.path.getsize(path) / 1e6:.0f} MB)")
            continue
        print(f"Downloading {name} ...", flush=True)
        urllib.request.urlretrieve(f"{BASE}/{name}", path)
        size = os.path.getsize(path)
        if size < minimum:
            print(f"ERROR: {name} is only {size} bytes", file=sys.stderr)
            sys.exit(1)
        print(f"Saved    {name} ({size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
