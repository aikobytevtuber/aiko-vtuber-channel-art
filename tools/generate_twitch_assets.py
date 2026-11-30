#!/usr/bin/env python3
"""Generate Aiko's Twitch brand graphics from the witch Live2D textures."""

from __future__ import annotations

import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

PALETTE = {
    "ice": "#7DD3FC",
    "lavender": "#C084FC",
    "deep": "#0F172A",
}

ICE = (125, 211, 252)
LAVENDER = (192, 132, 252)
DEEP = (15, 23, 42)

# Normalised regions of texture_00.png. The face cluster sits around 0.69/0.69.
FACE_BOX = (0.53, 0.50, 0.83, 0.82)
BANNER_BOX = (0.38, 0.42, 0.88, 0.88)
OFFLINE_BOX = (0.45, 0.42, 0.85, 0.86)

FONT_CANDIDATES = {
    False: (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ),
    True: (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ),
}


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in FONT_CANDIDATES[bold]:
        if Path(candidate).exists():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _fit_font(text: str, max_width: int, size: int, bold: bool = False):
    probe = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    while size > 8:
        font = _font(size, bold)
        if probe.textbbox((0, 0), text, font=font)[2] <= max_width:
            return font
        size -= 2
    return _font(size, bold)


def _load_texture(model_dir: Path, filename: str) -> Image.Image:
    path = model_dir / "runtime" / "witch.8192" / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing witch texture: {path}")
    return Image.open(path).convert("RGBA")


def _crop_from(
    source: Image.Image, box: tuple[float, float, float, float], size: tuple[int, int]
) -> Image.Image:
    width, height = source.size
    pixels = (
        int(box[0] * width),
        int(box[1] * height),
        int(box[2] * width),
        int(box[3] * height),
    )
    return source.crop(pixels).resize(size, Image.Resampling.LANCZOS)


def _glow(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int, colour, rings: int = 6) -> None:
    for index in range(rings):
        spread = index * 9
        alpha = 70 - index * 9
        if alpha <= 0:
            break
        draw.ellipse(
            (cx - radius - spread, cy - radius - spread, cx + radius + spread, cy + radius + spread),
            outline=colour + (alpha,),
            width=2,
        )


def _avatar(face: Image.Image) -> Image.Image:
    image = Image.new("RGBA", (800, 800), DEEP + (255,))
    draw = ImageDraw.Draw(image)
    _glow(draw, 400, 400, 330, LAVENDER, 7)
    image.alpha_composite(face, (40, 40))
    draw = ImageDraw.Draw(image)
    draw.ellipse((28, 28, 772, 772), outline=ICE + (255,), width=8)
    draw.ellipse((16, 16, 784, 784), outline=LAVENDER + (170,), width=4)
    return image.convert("RGB")


def _banner(art: Image.Image) -> Image.Image:
    image = Image.new("RGBA", (1200, 480), DEEP + (255,))
    image.alpha_composite(art, (0, 0))
    draw = ImageDraw.Draw(image)
    draw.rectangle((516, 40, 520, 440), fill=LAVENDER + (255,))
    _glow(draw, 890, 240, 150, ICE, 6)
    _glow(draw, 1060, 120, 80, LAVENDER, 5)

    text = "AIKOBYTE // DIGITAL ASTRAL-WITCH"
    font = _fit_font(text, 560, 38, bold=True)
    width = draw.textbbox((0, 0), text, font=font)[2]
    x = 560 + max(0, (560 - width) // 2)
    draw.text((x + 3, 203), text, font=font, fill=LAVENDER + (255,))
    draw.text((x, 200), text, font=font, fill=ICE + (255,))
    draw.text((x, 258), "RIZZ SCANNER ONLINE", font=_font(18), fill=LAVENDER + (230,))
    draw.rectangle((2, 2, 1197, 477), outline=ICE + (255,), width=3)
    return image.convert("RGB")


def _offline(art: Image.Image) -> Image.Image:
    image = Image.new("RGBA", (1920, 1080), DEEP + (255,))
    draw = ImageDraw.Draw(image)
    rng = random.Random(1337)
    for _ in range(220):
        x, y = rng.randrange(1920), rng.randrange(1080)
        colour = ICE if rng.random() < 0.6 else LAVENDER
        draw.point((x, y), fill=colour + (rng.randrange(60, 180),))
    image.alpha_composite(art, (110, 150))
    draw = ImageDraw.Draw(image)
    _glow(draw, 1320, 540, 300, ICE, 8)
    _glow(draw, 1320, 540, 220, LAVENDER, 5)

    heading = "AIKO IS RECHARGING HER SPELLBOOK..."
    heading_font = _fit_font(heading, 1120, 60, bold=True)
    hw = draw.textbbox((0, 0), heading, font=heading_font)[2]
    hx = 700 + max(0, (1120 - hw) // 2)
    draw.text((hx + 4, 484), heading, font=heading_font, fill=LAVENDER + (255,))
    draw.text((hx, 480), heading, font=heading_font, fill=ICE + (255,))

    sub = "STREAM OFFLINE"
    sub_font = _fit_font(sub, 1120, 40, bold=True)
    sw = draw.textbbox((0, 0), sub, font=sub_font)[2]
    sx = 700 + max(0, (1120 - sw) // 2)
    draw.text((sx, 570), sub, font=sub_font, fill=LAVENDER + (255,))
    draw.rectangle((12, 12, 1907, 1067), outline=ICE + (255,), width=6)
    return image.convert("RGB")


def _panel(title: str, subtitle: str) -> Image.Image:
    image = Image.new("RGBA", (320, 100), DEEP + (255,))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle(
        (2, 2, 317, 97), radius=12, fill=DEEP + (255,), outline=ICE + (255,), width=3
    )
    draw.rounded_rectangle((8, 8, 16, 92), radius=4, fill=LAVENDER + (255,))
    draw.text((28, 17), title, font=_font(22, bold=True), fill=ICE + (255,))
    draw.text((28, 57), subtitle, font=_font(14), fill=LAVENDER + (255,))
    return image.convert("RGB")


def _save(image: Image.Image, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    image.save(temporary, format="PNG", optimize=True)
    os.replace(temporary, path)
    return path


def generate_all(out_dir: Path, model_dir: Path) -> dict[str, Path]:
    """Create all six Twitch graphics and return their paths keyed by filename."""
    out_dir, model_dir = Path(out_dir), Path(model_dir)
    with _load_texture(model_dir, "texture_00.png") as texture:
        face = _crop_from(texture, FACE_BOX, (720, 720))
        banner_art = _crop_from(texture, BANNER_BOX, (520, 480))
        offline_art = _crop_from(texture, OFFLINE_BOX, (620, 780))

    images = {
        "profile_avatar.png": _avatar(face),
        "channel_banner.png": _banner(banner_art),
        "offline_screen.png": _offline(offline_art),
        "panel_about.png": _panel("ABOUT AIKO", "Cyber-Witch // chaotic apprentice"),
        "panel_rules.png": _panel("SPELLBOOK RULES", "Be nice. No spam. No cursed rizz."),
        "panel_commands.png": _panel("CHAT COMMANDS", "!hat !glasses !ghosts !lore"),
    }
    return {name: _save(image, out_dir / name) for name, image in images.items()}


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    made = generate_all(root / "twitch_assets", root / "live2d-models/witch")
    for name, path in made.items():
        print(f"{name}: {path}")
