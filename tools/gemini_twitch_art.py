#!/usr/bin/env python3
"""Generate Aiko's Twitch channel artwork with the Gemini image models.

Reads GEMINI_API_KEY from the project .env, sends the prompt together with the
Live2D reference render, and writes the returned image to disk.

Usage:
    .venv/bin/python tools/gemini_twitch_art.py banner
    .venv/bin/python tools/gemini_twitch_art.py all
"""

from __future__ import annotations

import base64
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "twitch_assets" / "raw"
REFERENCE = ROOT / "twitch_assets" / "source" / "aiko_reference.png"

ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

STYLE = (
    "Cinematic anime key visual, official VTuber channel artwork, extremely high detail, "
    "crisp clean lineart, glossy anime rendering. Dark night-sky backdrop with faint "
    "constellations, floating astral runes and magic circles, drifting star dust. "
    "Ice-blue and lavender rim lighting, gold accents, volumetric glow, soft bokeh, "
    "subtle depth of field. Absolutely no text, no letters, no words, no watermark, "
    "no logo, no signature, no UI."
)

CHARACTER = (
    "Use the character in the reference image: Aiko, an anime cyber-witch. Preserve her "
    "exact design: oversized black witch hat with tall dark feathers, gold star ornaments "
    "and a violet crystal flower on the band; long flowing hair with an ice-blue to "
    "lavender gradient; black-and-white witch dress with purple ruffled sleeves, gold trim "
    "and a crystal brooch; round gold glasses; tiny white ghost familiars."
)

ASSETS = {
    "banner": {
        "aspect": "21:9",
        "prompt": (
            "Ultra-wide cinematic channel banner artwork. "
            + CHARACTER
            + " Place her in the RIGHT third of the frame as a three-quarter bust shot from "
            "the waist up, body angled slightly toward the viewer, looking at the camera with "
            "a confident playful smirk, one hand raised to adjust her round gold glasses. "
            "The LEFT two thirds of the frame must stay mostly empty and dark: deep navy night "
            "sky, a few faint stars, thin glowing rune circles and soft bokeh, clean negative "
            "space with nothing important in it. Strong ice-blue backlight from the left, "
            "lavender fill from the right. " + STYLE
        ),
    },
    "offline": {
        "aspect": "16:9",
        "prompt": (
            "Cinematic key visual for a VTuber 'be right back' screen. "
            + CHARACTER
            + " Show her standing centred, full figure, relaxed confident pose, small smile, "
            "looking at the viewer, three tiny white ghost familiars orbiting around her. "
            "Background: a tall arched window with a rainy neon night city outside, warm candle "
            "glow on the floor, floating astral runes and dust. Generous empty dark space across "
            "the upper third of the frame for a headline. " + STYLE
        ),
    },
    "avatar": {
        "aspect": "1:1",
        "prompt": (
            "Square profile avatar artwork, tight head-and-shoulders portrait. "
            + CHARACTER
            + " Close-up of her face and the brim of her oversized hat, looking straight at the "
            "camera with a cheeky confident smirk, one eyebrow slightly raised, gold glasses "
            "catching the light, ice-blue to lavender hair framing her face. Background: deep "
            "navy night sky with a soft glowing rune circle and star dust. Centred composition, "
            "readable even when scaled down to 32 pixels. " + STYLE
        ),
    },
    "panel": {
        "aspect": "21:9",
        "prompt": (
            "Ultra-wide brand texture strip for small web panels. Abstract astral design only, "
            "no character: deep navy gradient background, thin glowing ice-blue and lavender "
            "rune lines and magic circles, scattered tiny gold stars, soft nebula haze, subtle "
            "diagonal light sweep, decorative gold filigree at both ends. Keep the centre calm "
            "and low contrast so small text can sit on top. " + STYLE
        ),
    },
}

DEFAULT_MODEL = "gemini-3-pro-image"

# Tried in order; the first model that is not out of quota / not available wins.
MODEL_FALLBACKS = (
    "gemini-3-pro-image",
    "gemini-3.1-flash-image",
    "gemini-2.5-flash-image",
    "gemini-3.1-flash-lite-image",
)


def load_api_key() -> str:
    key = os.environ.get("GEMINI_API_KEY")
    if key:
        return key.strip()
    env_path = ROOT / ".env"
    for line in env_path.read_text().splitlines():
        line = line.strip()
        if line.startswith("GEMINI_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'")
    raise SystemExit("GEMINI_API_KEY not found in environment or .env")


def _post(model: str, key: str, payload: dict) -> dict:
    request = urllib.request.Request(
        ENDPOINT.format(model=model) + "?key=" + key,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:600]
        raise GeminiError(exc.code, detail) from exc


class GeminiError(RuntimeError):
    def __init__(self, status: int, detail: str) -> None:
        super().__init__(f"Gemini HTTP {status}: {detail}")
        self.status = status
        self.detail = detail


def _extract_image(data: dict) -> bytes:
    for candidate in data.get("candidates", []):
        for part in candidate.get("content", {}).get("parts", []):
            blob = part.get("inlineData") or part.get("inline_data")
            if blob and blob.get("data"):
                return base64.b64decode(blob["data"])
    raise SystemExit("No image in Gemini response: " + json.dumps(data)[:600])


def generate(name: str, model: str | None = None, force: bool = False) -> Path:
    spec = ASSETS[name]
    RAW.mkdir(parents=True, exist_ok=True)
    out = RAW / f"{name}_art.png"
    if out.exists() and not force:
        print(f"skip {name}: {out} exists (use --force to regenerate)")
        return out

    reference = base64.b64encode(REFERENCE.read_bytes()).decode()
    base_payload = {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {"text": spec["prompt"]},
                    {"inline_data": {"mime_type": "image/png", "data": reference}},
                ],
            }
        ],
        "generationConfig": {"responseModalities": ["IMAGE"]},
    }
    with_aspect = json.loads(json.dumps(base_payload))
    with_aspect["generationConfig"]["imageConfig"] = {"aspectRatio": spec["aspect"]}

    key = load_api_key()
    candidates = [model] if model else list(MODEL_FALLBACKS)
    last_error = None
    for candidate in candidates:
        for payload in (with_aspect, base_payload):
            try:
                data = _post(candidate, key, payload)
            except GeminiError as exc:
                last_error = exc
                if exc.status == 400 and payload is with_aspect:
                    continue  # model rejects imageConfig, retry without it
                break
            out.write_bytes(_extract_image(data))
            print(f"wrote {out} ({out.stat().st_size // 1024} KB) via {candidate}")
            return out
    raise SystemExit(str(last_error))


def main(argv: list[str]) -> int:
    names = list(ASSETS)
    targets = names if not argv or argv[0] == "all" else [argv[0]]
    model = None
    force = "--force" in argv
    for arg in argv:
        if arg.startswith("--model="):
            model = arg.split("=", 1)[1]
    for name in targets:
        if name not in ASSETS:
            raise SystemExit(f"unknown asset '{name}', choose from {names}")
        generate(name, model=model, force=force)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
