#!/usr/bin/env python3
"""Generate Aiko's Twitch brand graphics from the witch Live2D textures."""

from __future__ import annotations

import math
import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

PALETTE = {
    "ice": "#7DD3FC",
    "lavender": "#C084FC",
    "deep": "#0F172A",
}

ICE = (125, 211, 252)
LAVENDER = (192, 132, 252)
DEEP = (15, 23, 42)
WHITE = (240, 245, 255)

# Normalised regions of texture_00.png. The face cluster sits around 0.69/0.69.
FACE_BOX = (0.53, 0.50, 0.83, 0.82)
BANNER_BOX = (0.38, 0.42, 0.88, 0.88)
OFFLINE_BOX = (0.45, 0.42, 0.85, 0.86)

FONT_CANDIDATES = {
    False: (
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Avenir Next.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ),
    True: (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Supplemental/Avenir Next.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ),
}


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in FONT_CANDIDATES[bold]:
        if Path(candidate).exists():
            try:
                idx = 1 if bold and candidate.endswith(".ttc") else 0
                return ImageFont.truetype(candidate, size, index=idx)
            except Exception:
                try:
                    return ImageFont.truetype(candidate, size)
                except Exception:
                    pass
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


def _gradient(size: tuple[int, int], top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    w, h = size
    base = Image.new("RGBA", size, top + (255,))
    top_r, top_g, top_b = top
    bot_r, bot_g, bot_b = bottom
    dr, dg, db = bot_r - top_r, bot_g - top_g, bot_b - top_b
    draw = ImageDraw.Draw(base)
    for y in range(h):
        t = y / max(1, h - 1)
        draw.line([(0, y), (w, y)], fill=(int(top_r + dr * t), int(top_g + dg * t), int(top_b + db * t), 255))
    return base


def _radial_glow(size: tuple[int, int], center: tuple[int, int], radius: int, color: tuple[int, int, int], alpha: int = 180) -> Image.Image:
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    cx, cy = center
    for r in range(radius, 0, -3):
        a = int(alpha * (1 - (r / radius) ** 1.5))
        if a <= 0:
            continue
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=color + (a,))
    return layer.filter(ImageFilter.GaussianBlur(6))


def _starfield(draw: ImageDraw.ImageDraw, w: int, h: int, seed: int, count: int = 180) -> None:
    rng = random.Random(seed)
    for _ in range(count):
        x, y = rng.randrange(w), rng.randrange(h)
        c = ICE if rng.random() < 0.65 else LAVENDER
        a = rng.randrange(80, 220)
        s = 1 if rng.random() < 0.75 else 2
        draw.ellipse((x - s, y - s, x + s, y + s), fill=c + (a,))
        if rng.random() < 0.08:
            draw.line((x - 4, y, x + 4, y), fill=c + (a // 2,), width=1)
            draw.line((x, y - 4, x, y + 4), fill=c + (a // 2,), width=1)


def _rune_ring(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, color: tuple[int, int, int], alpha: int = 140) -> None:
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color + (alpha,), width=2)
    draw.ellipse((cx - r + 10, cy - r + 10, cx + r - 10, cy + r - 10), outline=color + (alpha // 2,), width=1)
    for i in range(12):
        ang = math.radians(i * 30)
        x1, y1 = cx + int((r - 6) * math.cos(ang)), cy + int((r - 6) * math.sin(ang))
        x2, y2 = cx + int((r + 6) * math.cos(ang)), cy + int((r + 6) * math.sin(ang))
        draw.line((x1, y1, x2, y2), fill=color + (alpha,), width=2)


def _rounded_border(draw: ImageDraw.ImageDraw, size: tuple[int, int], radius: int = 18, width: int = 3) -> None:
    w, h = size
    draw.rounded_rectangle((2, 2, w - 3, h - 3), radius=radius, outline=ICE + (230,), width=width)
    draw.rounded_rectangle((6, 6, w - 7, h - 7), radius=max(4, radius - 4), outline=LAVENDER + (120,), width=1)


def _center_text(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int], text: str, font, fill, shadow=None):
    x0, y0, x1, y1 = box
    bb = draw.textbbox((0, 0), text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = x0 + (x1 - x0 - tw) // 2 - bb[0]
    y = y0 + (y1 - y0 - th) // 2 - bb[1]
    if shadow:
        draw.text((x + shadow[0], y + shadow[1]), text, font=font, fill=shadow[2])
    draw.text((x, y), text, font=font, fill=fill)
    return x, y


def _avatar(face: Image.Image) -> Image.Image:
    image = _gradient((800, 800), (12, 18, 40), (18, 10, 36))
    image.alpha_composite(_radial_glow((800, 800), (400, 360), 360, LAVENDER, 140))
    image.alpha_composite(_radial_glow((800, 800), (400, 420), 280, ICE, 90))
    draw = ImageDraw.Draw(image)
    _starfield(draw, 800, 800, 42, 140)

    # circular portrait
    mask = Image.new("L", (720, 720), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 719, 719), fill=255)
    portrait = Image.new("RGBA", (720, 720), (0, 0, 0, 0))
    portrait.paste(face, (0, 0), mask)
    image.alpha_composite(portrait, (40, 40))

    draw = ImageDraw.Draw(image)
    _rune_ring(draw, 400, 400, 352, ICE, 150)
    _rune_ring(draw, 400, 400, 334, LAVENDER, 90)
    draw.ellipse((34, 34, 766, 766), outline=ICE + (255,), width=5)
    draw.ellipse((22, 22, 778, 778), outline=LAVENDER + (170,), width=2)
    # small sparkles
    for x, y, c in [(92, 120, ICE), (710, 140, LAVENDER), (120, 690, LAVENDER), (690, 670, ICE)]:
        draw.line((x - 10, y, x + 10, y), fill=c + (220,), width=2)
        draw.line((x, y - 10, x, y + 10), fill=c + (220,), width=2)
    return image.convert("RGB")


def _banner(art: Image.Image) -> Image.Image:
    image = _gradient((1200, 480), (10, 16, 34), (20, 12, 40))
    image.alpha_composite(_radial_glow((1200, 480), (860, 220), 320, LAVENDER, 120))
    image.alpha_composite(_radial_glow((1200, 480), (980, 260), 220, ICE, 80))
    # left art panel
    art_panel = art.copy()
    fade = Image.new("L", (520, 480), 255)
    fd = ImageDraw.Draw(fade)
    for x in range(120):
        a = int(255 * (x / 120))
        fd.line((520 - 120 + x, 0, 520 - 120 + x, 480), fill=a)
    art_panel.putalpha(fade)
    image.alpha_composite(art_panel, (0, 0))

    draw = ImageDraw.Draw(image)
    _starfield(draw, 1200, 480, 7, 90)
    # divider
    for i in range(480):
        a = 120 + int(80 * math.sin(i / 30))
        draw.point((522, i), fill=LAVENDER + (max(60, min(220, a)),))
        draw.point((523, i), fill=ICE + (max(40, min(160, a // 2)),))

    # text block
    title = "AIKOBYTE"
    sub = "DIGITAL ASTRAL-WITCH"
    tag = "RIZZ SCANNER ONLINE  •  CYBER MAGIC LIVE"
    title_font = _fit_font(title, 560, 76, bold=True)
    sub_font = _fit_font(sub, 560, 34, bold=True)
    tag_font = _fit_font(tag, 560, 18, bold=False)

    _center_text(draw, (540, 120, 1180, 220), title, title_font, ICE + (255,), shadow=(3, 3, LAVENDER + (220,)))
    _center_text(draw, (540, 225, 1180, 280), sub, sub_font, LAVENDER + (255,))
    # decorative line
    draw.line((620, 295, 1100, 295), fill=ICE + (160,), width=2)
    draw.ellipse((855, 290, 865, 300), fill=LAVENDER + (255,))
    _center_text(draw, (540, 305, 1180, 350), tag, tag_font, WHITE + (210,))
    _rune_ring(draw, 1085, 90, 46, ICE, 110)
    draw.rounded_rectangle((2, 2, 1197, 477), radius=0, outline=ICE + (220,), width=3)
    return image.convert("RGB")


def _offline(art: Image.Image) -> Image.Image:
    image = _gradient((1920, 1080), (8, 14, 32), (20, 10, 38))
    image.alpha_composite(_radial_glow((1920, 1080), (1320, 520), 520, LAVENDER, 120))
    image.alpha_composite(_radial_glow((1920, 1080), (1280, 560), 360, ICE, 90))
    draw = ImageDraw.Draw(image)
    _starfield(draw, 1920, 1080, 1337, 260)

    # art frame
    art_x, art_y = 90, 140
    frame = Image.new("RGBA", (660, 820), (0, 0, 0, 0))
    mask = Image.new("L", (660, 820), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, 659, 819), radius=28, fill=255)
    art_resized = art.resize((660, 820), Image.Resampling.LANCZOS)
    frame.paste(art_resized, (0, 0), mask)
    image.alpha_composite(frame, (art_x, art_y))

    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((art_x - 2, art_y - 2, art_x + 662, art_y + 822), radius=30, outline=ICE + (220,), width=3)
    draw.rounded_rectangle((art_x - 8, art_y - 8, art_x + 668, art_y + 828), radius=34, outline=LAVENDER + (120,), width=1)

    _rune_ring(draw, 1340, 360, 170, ICE, 90)
    _rune_ring(draw, 1340, 360, 130, LAVENDER, 70)

    heading = "AIKO IS RECHARGING HER SPELLBOOK..."
    sub = "STREAM OFFLINE"
    info = "cyber-witch rebooting  •  be right back"

    h_font = _fit_font(heading, 1020, 58, bold=True)
    s_font = _fit_font(sub, 1020, 44, bold=True)
    i_font = _fit_font(info, 1020, 24, bold=False)

    _center_text(draw, (760, 500, 1860, 590), heading, h_font, ICE + (255,), shadow=(4, 4, LAVENDER + (220,)))
    draw.line((980, 605, 1640, 605), fill=LAVENDER + (170,), width=2)
    draw.ellipse((1305, 600, 1315, 610), fill=ICE + (255,))
    _center_text(draw, (760, 620, 1860, 690), sub, s_font, WHITE + (235,))
    _center_text(draw, (760, 700, 1860, 745), info, i_font, LAVENDER + (220,))
    draw.rounded_rectangle((12, 12, 1907, 1067), radius=18, outline=ICE + (200,), width=4)
    return image.convert("RGB")


def _panel(title: str, subtitle: str, accent: tuple[int, int, int]) -> Image.Image:
    image = _gradient((320, 100), (14, 20, 42), (20, 12, 38))
    draw = ImageDraw.Draw(image)
    # subtle stars
    rng = random.Random(sum(ord(c) for c in title))
    for _ in range(18):
        x, y = rng.randrange(320), rng.randrange(100)
        c = ICE if rng.random() < 0.5 else LAVENDER
        draw.point((x, y), fill=c + (120,))
    # left accent
    draw.rounded_rectangle((8, 10, 14, 90), radius=3, fill=accent + (255,))
    draw.rounded_rectangle((2, 2, 317, 97), radius=14, outline=ICE + (210,), width=2)
    draw.line((24, 52, 296, 52), fill=LAVENDER + (90,), width=1)
    draw.text((24, 16), title, font=_font(21, bold=True), fill=ICE + (255,))
    draw.text((24, 60), subtitle, font=_font(13), fill=WHITE + (210,))
    # tiny rune dot
    draw.ellipse((292, 14, 302, 24), outline=accent + (200,), width=1)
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
        offline_art = _crop_from(texture, OFFLINE_BOX, (660, 820))

    images = {
        "profile_avatar.png": _avatar(face),
        "channel_banner.png": _banner(banner_art),
        "offline_screen.png": _offline(offline_art),
        "panel_about.png": _panel("ABOUT AIKO", "Cyber-Witch // chaotic apprentice", LAVENDER),
        "panel_rules.png": _panel("SPELLBOOK RULES", "Be nice. No spam. No cursed rizz.", ICE),
        "panel_commands.png": _panel("CHAT COMMANDS", "!hat !glasses !ghosts !lore", LAVENDER),
    }
    return {name: _save(image, out_dir / name) for name, image in images.items()}


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    made = generate_all(root / "twitch_assets", root / "live2d-models/witch")
    for name, path in made.items():
        print(f"{name}: {path}")