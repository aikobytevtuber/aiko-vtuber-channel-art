#!/usr/bin/env python3
"""Generate illustrations through the logged-in Gemini web session in Safari.

Why Safari: Gemini's image models have no free API quota on the project key, but
the browser session is already signed in. This script drives that session -
new chat, attach the model render, submit the prompt, wait for the image, then
click Gemini's own "download original size" button and copy the file into
``twitch_assets/raw/``.

Usage:
    .venv/bin/python tools/gemini_safari.py offline
    .venv/bin/python tools/gemini_safari.py avatar
"""

from __future__ import annotations

import base64
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "twitch_assets" / "raw"
REFERENCE = ROOT / "twitch_assets" / "source" / "aiko_reference.png"
SMALL = Path("/tmp/aiko_ref_small.jpg")
DOWNLOADS = Path.home() / "Downloads"
JS_TMP = Path("/tmp/aiko_safari_js.js")

CHARACTER = (
    "Using the attached image as the character reference, draw this character: Aiko, a cyber-witch with an "
    "oversized black witch hat with tall dark feathers and a violet crystal flower, long ice-blue to lavender "
    "gradient hair, round gold glasses, a black-and-white witch dress with purple ruffled sleeves and gold "
    "trim, and small white ghost familiars."
)

PROMPTS = {
    "banner": (
        CHARACTER
        + " Wide cinematic anime illustration for a channel banner, 21:9. She stands in the right third of the "
        "frame as a three-quarter bust shot, looking at the viewer with a confident playful smirk, one hand "
        "adjusting her glasses. The left two thirds are dark night sky with faint glowing runes, stars and soft "
        "bokeh, kept clean and empty for a logo. Painterly anime illustration, ice-blue and lavender rim light, "
        "gold accents, cinematic depth of field. No text, no letters, no watermark."
    ),
    "offline": (
        CHARACTER
        + " Cinematic anime illustration for a 'be right back' screen, 16:9. Full figure, centred, relaxed "
        "confident pose, small smile, looking at the viewer, three tiny white ghost familiars floating around "
        "her. Background: a tall arched window with a rainy neon night city, warm candle glow on the floor, "
        "floating astral runes and dust. Keep the upper left area dark and uncluttered for a headline. "
        "Painterly anime illustration, ice-blue and lavender rim light, gold accents. No text, no letters, no "
        "watermark."
    ),
    "avatar": (
        CHARACTER
        + " Square profile avatar illustration, tight head-and-shoulders portrait. Close-up of her face and the "
        "brim of her hat, looking straight at the viewer with a cheeky confident smirk, one eyebrow slightly "
        "raised, gold glasses catching the light. Background: deep navy night sky with a soft glowing rune "
        "circle and star dust. Centred composition, readable when scaled down to 32 pixels. Painterly anime "
        "illustration. No text, no letters, no watermark."
    ),
}


def run_js(code: str) -> str:
    JS_TMP.write_text(code)
    script = (
        f'set js to read POSIX file "{JS_TMP}" as «class utf8»\n'
        'tell application "Safari"\n'
        "  set t to current tab of front window\n"
        "  return (do JavaScript js in t)\n"
        "end tell"
    )
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    return (result.stdout or result.stderr).strip()


def _prepare_reference() -> str:
    """Downscale the render so it fits comfortably through AppleScript."""
    from PIL import Image

    image = Image.open(REFERENCE).convert("RGB")
    image.thumbnail((640, 1040), Image.Resampling.LANCZOS)
    image.save(SMALL, "JPEG", quality=88, optimize=True)
    return base64.b64encode(SMALL.read_bytes()).decode()


def new_chat() -> None:
    run_js("location.href='https://gemini.google.com/app';'nav'")
    time.sleep(9)


def attach_reference(b64: str) -> str:
    run_js(
        "(()=>{const b=[...document.querySelectorAll('button')].find(x=>/upload/i.test(x.getAttribute('aria-label')||''));"
        "if(!b)return 'nobtn';b.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));"
        "b.dispatchEvent(new PointerEvent('pointerup',{bubbles:true}));b.click();return 'menu';})()"
    )
    time.sleep(2.5)
    return run_js(
        "window.__aikoAttach='pending';(async()=>{try{"
        f"const r=await fetch('data:image/jpeg;base64,{b64}');const b=await r.blob();"
        "const f=new File([b],'aiko_reference.jpg',{type:'image/jpeg'});const dt=new DataTransfer();dt.items.add(f);"
        "const inp=document.querySelector('input[type=file]');if(!inp){window.__aikoAttach='no-input';return;}"
        "inp.files=dt.files;inp.dispatchEvent(new Event('input',{bubbles:true}));"
        "inp.dispatchEvent(new Event('change',{bubbles:true}));window.__aikoAttach='ok';"
        "}catch(e){window.__aikoAttach='err:'+e.message;}})();'go'"
    )


def submit(prompt: str) -> str:
    code = (
        "(()=>{window.__aikoSend='pending';"
        "const ed=document.querySelector('rich-textarea [contenteditable=\"true\"]')"
        "||document.querySelector('[contenteditable=\"true\"]');"
        "if(!ed){window.__aikoSend='no-editor';return;}"
        "ed.focus();document.execCommand('insertText',false," + json.dumps(prompt) + ");"
        "setTimeout(()=>{const btn=[...document.querySelectorAll('button')]"
        ".find(b=>/send|senden/i.test(b.getAttribute('aria-label')||''));"
        "if(!btn){window.__aikoSend='no-send';return;}btn.click();"
        "window.__aikoSend='sent:'+ed.innerText.trim().length;},900);})();'go'"
    )
    return run_js(code)


def wait_for_image(timeout: float = 300.0) -> dict:
    """Poll until Gemini has rendered an image wider than the attached reference."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        time.sleep(12)
        probe = run_js(
            "JSON.stringify([...document.querySelectorAll('img')]"
            ".filter(i=>i.naturalWidth>=1000).map(i=>({w:i.naturalWidth,h:i.naturalHeight})))"
        )
        try:
            images = json.loads(probe)
        except json.JSONDecodeError:
            continue
        if images:
            return images[-1]
    raise SystemExit("timed out waiting for Gemini to finish the image")


def download(name: str) -> Path:
    before = {p.name for p in DOWNLOADS.glob("Gemini_Generated_Image*")}
    clicked = run_js(
        "(()=>{const b=[...document.querySelectorAll('button')]"
        ".find(x=>/Originalgröße herunterladen/i.test(x.getAttribute('aria-label')||''));"
        "if(!b)return 'nobtn';b.click();return 'clicked';})()"
    )
    if clicked != "clicked":
        raise SystemExit("Gemini download button not found")

    deadline = time.time() + 60
    while time.time() < deadline:
        time.sleep(2)
        fresh = [p for p in DOWNLOADS.glob("Gemini_Generated_Image*") if p.name not in before]
        if fresh and fresh[0].stat().st_size > 0 and not fresh[0].name.endswith(".download"):
            target = RAW / f"{name}_art{fresh[0].suffix}"
            RAW.mkdir(parents=True, exist_ok=True)
            target.write_bytes(fresh[0].read_bytes())
            return target
    raise SystemExit("Gemini download did not appear in ~/Downloads")


def generate(name: str) -> Path:
    new_chat()
    attach_reference(_prepare_reference())
    time.sleep(5)
    status = run_js("document.body.innerText.includes('hochgeladen')?'uploaded':'no-chip'")
    if status != "uploaded":
        raise SystemExit(f"reference upload failed: {status}")
    submit(PROMPTS[name])
    time.sleep(6)
    sent = run_js("window.__aikoSend")
    if not sent.startswith("sent"):
        raise SystemExit(f"prompt not sent: {sent}")
    size = wait_for_image()
    path = download(name)
    print(f"{name}: {path} ({path.stat().st_size // 1024} KB, source {size['w']}x{size['h']})")
    return path


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else "offline"
    if target not in PROMPTS:
        raise SystemExit(f"unknown asset '{target}', choose from {list(PROMPTS)}")
    generate(target)
