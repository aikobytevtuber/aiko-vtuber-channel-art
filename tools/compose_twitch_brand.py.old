#!/usr/bin/env python3
"""Compose Aiko's Twitch channel graphics from the real model render.

The raw material is ``twitch_assets/source/aiko_reference.png``: a clean crop of
the live Live2D model. This script builds a cinematic night-sky scene around it,
grades the render into the channel palette and lays out the typography, so every
asset shows the actual character instead of texture-atlas fragments.

Run from the repo root:
    .venv/bin/python tools/compose_twitch_brand.py
"""

from __future__ import annotations

import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

from generate_twitch_assets import (
    DEEP,
    ICE,
    LAVENDER,
    WHITE,
    _font,
    _fit_font,
    _gradient,
    _radial_glow,
    _rune_ring,
    _starfield,
)

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "twitch_assets"
SOURCE = ASSETS / "source" / "aiko_reference.png"
GOLD = (245, 201, 122)

BANNER = (1200, 480)
OFFLINE = (1920, 1080)
AVATAR = (800, 800)


def _scene(size: tuple[int, int], seed: int, density: float = 1.0) -> Image.Image:
    """Deep night sky with nebula haze, bokeh and a starfield."""
    w, h = size
    image = _gradient(size, (7, 11, 28), (19, 10, 38))
    image.alpha_composite(_radial_glow(size, (int(w * 0.74), int(h * 0.32)), int(max(w, h) * 0.60), LAVENDER, 95))
    image.alpha_composite(_radial_glow(size, (int(w * 0.18), int(h * 0.85)), int(max(w, h) * 0.50), ICE, 60))

    bokeh = Image.new("RGBA", size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(bokeh)
    rng = random.Random(seed + 11)
    for _ in range(int(26 * density)):
        x, y = rng.randrange(w), rng.randrange(h)
        r = rng.randrange(max(4, w // 220), max(10, w // 70))
        colour = ICE if rng.random() < 0.55 else LAVENDER
        bd.ellipse((x - r, y - r, x + r, y + r), fill=colour + (rng.randrange(10, 30),))
    image.alpha_composite(bokeh.filter(ImageFilter.GaussianBlur(max(3, w // 180))))

    draw = ImageDraw.Draw(image)
    _starfield(draw, w, h, seed, int(140 * density))
    _rune_ring(draw, int(w * 0.80), int(h * 0.30), int(min(w, h) * 0.30), ICE, 55)
    _rune_ring(draw, int(w * 0.80), int(h * 0.30), int(min(w, h) * 0.24), LAVENDER, 40)
    return image


def _grade(art: Image.Image) -> Image.Image:
    """Pull the render into the ice/lavender palette without flattening it."""
    art = art.convert("RGB")
    art = ImageEnhance.Contrast(art).enhance(1.08)
    art = ImageEnhance.Color(art).enhance(1.12)
    art = Image.blend(art, Image.new("RGB", art.size, (20, 28, 66)), 0.09)
    return art


def _vignette(size: tuple[int, int], strength: int = 110) -> Image.Image:
    """Darkens the edges of a framed render so it reads as art, not a screenshot."""
    w, h = size
    inner = Image.new("L", size, 0)
    ImageDraw.Draw(inner).ellipse(
        (int(w * 0.04), int(-h * 0.06), int(w * 0.96), int(h * 1.06)), fill=255
    )
    inner = inner.filter(ImageFilter.GaussianBlur(max(8, min(w, h) // 7)))
    layer = Image.new("RGBA", size, (4, 6, 18, 0))
    layer.putalpha(Image.eval(inner, lambda value: int(strength * (1 - value / 255))))
    return layer


def _framed(
    base: Image.Image,
    art: Image.Image,
    box: tuple[int, int, int, int],
    focus: tuple[float, float] = (0.5, 0.35),
    radius: int = 22,
    vignette: int = 115,
    glow: int = 90,
) -> None:
    """Place a cover-cropped, colour-graded render inside an astral frame."""
    x0, y0, x1, y1 = box
    width, height = x1 - x0, y1 - y0

    target = width / height
    art_w, art_h = art.size
    if art_w / art_h > target:
        crop_h = art_h
        crop_w = int(art_h * target)
    else:
        crop_w = art_w
        crop_h = int(art_w / target)
    centre_x = int(art_w * focus[0])
    centre_y = int(art_h * focus[1])
    left = min(max(0, centre_x - crop_w // 2), art_w - crop_w)
    top = min(max(0, centre_y - crop_h // 2), art_h - crop_h)

    panel = art.crop((left, top, left + crop_w, top + crop_h))
    panel = _grade(panel.resize((width, height), Image.Resampling.LANCZOS))
    panel = Image.alpha_composite(panel.convert("RGBA"), _vignette((width, height), vignette))

    mask = Image.new("L", (width, height), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, height - 1), radius=radius, fill=255)

    if glow:
        halo = ImageEnhance.Brightness(panel.convert("RGB").filter(ImageFilter.GaussianBlur(30))).enhance(1.55)
        halo_layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
        halo_layer.paste(halo, (x0, y0), mask)
        base.alpha_composite(halo_layer)

    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    layer.paste(panel, (x0, y0), mask)
    base.alpha_composite(layer)

    draw = ImageDraw.Draw(base)
    draw.rounded_rectangle((x0 - 3, y0 - 3, x1 + 2, y1 + 2), radius=radius + 3, outline=ICE + (215,), width=3)
    draw.rounded_rectangle((x0 - 10, y0 - 10, x1 + 9, y1 + 9), radius=radius + 9, outline=LAVENDER + (110,), width=2)
    for cx, cy in ((x0 - 10, y0 - 10), (x1 + 9, y0 - 10), (x0 - 10, y1 + 9), (x1 + 9, y1 + 9)):
        draw.line((cx - 8, cy, cx + 8, cy), fill=GOLD + (220,), width=2)
        draw.line((cx, cy - 8, cx, cy + 8), fill=GOLD + (220,), width=2)


def _scrim(image: Image.Image, box: tuple[int, int, int, int], color: tuple[int, int, int], strength: int, horizontal: bool) -> None:
    """Soft darkening behind text."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    scrim = Image.new("RGBA", (w, h), color + (0,))
    draw = ImageDraw.Draw(scrim)
    span = w if horizontal else h
    for i in range(span):
        t = i / max(1, span - 1)
        alpha = int(strength * (1 - t) ** 1.5)
        if horizontal:
            draw.line((i, 0, i, h), fill=color + (alpha,))
        else:
            draw.line((0, i, w, i), fill=color + (alpha,))
    image.alpha_composite(scrim, (x0, y0))


def _tracked(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, font, fill, tracking: int) -> int:
    """Draw letter-spaced text, returns total width."""
    x, y = xy
    for char in text:
        draw.text((x, y), char, font=font, fill=fill)
        x += draw.textlength(char, font=font) + tracking
    return x - xy[0] - tracking


def _cover(image: Image.Image, size: tuple[int, int], focus: tuple[float, float] = (0.5, 0.5)) -> Image.Image:
    """Scale and crop an illustration to exactly fill ``size``."""
    width, height = size
    target = width / height
    art_w, art_h = image.size
    if art_w / art_h > target:
        crop_h = art_h
        crop_w = int(art_h * target)
    else:
        crop_w = art_w
        crop_h = int(art_w / target)
    left = int((art_w - crop_w) * focus[0])
    top = int((art_h - crop_h) * focus[1])
    return image.crop((left, top, left + crop_w, top + crop_h)).resize(size, Image.Resampling.LANCZOS)


def _sharpen(image: Image.Image) -> Image.Image:
    return image.filter(ImageFilter.UnsharpMask(radius=2, percent=55, threshold=3))


def banner(art: Image.Image) -> Image.Image:
    image = _scene(BANNER, seed=7, density=1.0)
    _framed(image, art, (782, 24, 1142, 452), focus=(0.5, 0.27), radius=26, vignette=105)
    _scrim(image, (0, 0, 790, 480), (6, 9, 24), 200, horizontal=True)

    return _banner_copy(image)


def _banner_copy(image: Image.Image) -> Image.Image:
    draw = ImageDraw.Draw(image)
    left = 74
    wordmark = "AIKOBYTE"
    size = 96
    font = _font(size, bold=True)
    while draw.textlength(wordmark, font=font) + 6 * len(wordmark) > 600 and size > 40:
        size -= 2
        font = _font(size, bold=True)

    # wordmark with a soft glow underneath
    glow = Image.new("RGBA", BANNER, (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    _tracked(gd, (left, 132), wordmark, font, ICE + (150,), 6)
    image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14)))
    draw = ImageDraw.Draw(image)
    _tracked(draw, (left, 132), wordmark, font, WHITE + (255,), 6)

    sub_font = _font(25, bold=True)
    _tracked(draw, (left + 2, 250), "DIGITAL ASTRAL-WITCH", sub_font, LAVENDER + (255,), 4)

    draw.line((left + 2, 300, left + 470, 300), fill=GOLD + (170,), width=2)
    draw.ellipse((left + 462, 294, left + 476, 308), outline=GOLD + (255,), width=2)
    draw.ellipse((left + 466, 298, left + 472, 304), fill=ICE + (255,))

    tag_font = _font(16)
    _tracked(draw, (left + 2, 322), "RIZZ SCANNER ONLINE", tag_font, WHITE + (215,), 3)
    _tracked(draw, (left + 2, 352), "CYBER MAGIC LIVE", tag_font, WHITE + (215,), 3)

    draw.rounded_rectangle((1, 1, 1198, 478), radius=2, outline=ICE + (150,), width=2)
    return image.convert("RGB")


def banner_illustration(illustration: Image.Image) -> Image.Image:
    """Full-bleed key-visual banner: no scrim, no frame, no type.

    The reference channels (todoyori, inksie) run pure illustration banners and
    let Twitch render the channel name underneath, so the art stays untouched.
    """
    image = _cover(illustration.convert("RGB"), BANNER, focus=(0.5, 0.34))
    return _sharpen(image)


def offline(art: Image.Image) -> Image.Image:
    image = _scene(OFFLINE, seed=1337, density=2.2)
    _framed(image, art, (1206, 48, 1666, 1034), focus=(0.5, 0.46), radius=34, vignette=120)
    _scrim(image, (0, 0, 900, 1080), (6, 9, 24), 215, horizontal=True)
    return _offline_copy(image)


def _offline_copy(image: Image.Image, rings: bool = True) -> Image.Image:
    draw = ImageDraw.Draw(image)
    left = 110
    _rune_ring(draw, left + 150, 250, 120, ICE, 60)
    if rings:
        _rune_ring(draw, 760, 840, 320, LAVENDER, 14)
        _rune_ring(draw, 760, 840, 286, ICE, 9)

    head_font = _font(150, bold=True)
    _tracked(draw, (left, 190), "BRB", head_font, WHITE + (255,), 6)

    sub_font = _font(46, bold=True)
    _tracked(draw, (left + 6, 400), "BREWING CHAOS", sub_font, LAVENDER + (255,), 5)

    draw.line((left + 6, 480, left + 620, 480), fill=GOLD + (170,), width=2)
    draw.ellipse((left + 612, 474, left + 626, 488), outline=GOLD + (255,), width=2)

    info_font = _font(24)
    _tracked(draw, (left + 6, 512), "BACK IN A MOMENT", info_font, WHITE + (210,), 3)
    _tracked(draw, (left + 6, 552), "SPELLBOOK IS REBOOTING", info_font, WHITE + (210,), 3)

    draw.line((left + 6, 930, left + 520, 930), fill=ICE + (70,), width=1)
    foot_font = _font(19)
    _tracked(draw, (left + 6, 950), "TWITCH.TV/AIKOBYTE", foot_font, WHITE + (165,), 3)

    draw.rounded_rectangle((14, 14, 1905, 1065), radius=10, outline=ICE + (140,), width=3)
    return image.convert("RGB")


def offline_illustration(illustration: Image.Image) -> Image.Image:
    """Full-bleed offline screen: the illustration already carries the scene."""
    image = _cover(illustration.convert("RGB"), OFFLINE, focus=(0.5, 0.5))
    return _sharpen(image)


def avatar(art: Image.Image) -> Image.Image:
    image = _scene(AVATAR, seed=42, density=1.4)
    draw = ImageDraw.Draw(image)
    _rune_ring(draw, 400, 400, 366, ICE, 150)
    _rune_ring(draw, 400, 400, 344, LAVENDER, 90)

    # face-centred square crop of the render
    side = int(art.width * 0.80)
    cx, cy = art.width // 2, int(art.height * 0.25)
    box = (
        max(0, cx - side // 2),
        max(0, cy - side // 2),
        min(art.width, cx + side // 2),
        min(art.height, cy + side // 2),
    )
    portrait = _grade(art.crop(box).resize((700, 700), Image.Resampling.LANCZOS))

    mask = Image.new("L", (700, 700), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, 699, 699), fill=255)
    image.paste(portrait, (50, 50), mask)

    draw = ImageDraw.Draw(image)
    draw.ellipse((46, 46, 754, 754), outline=ICE + (255,), width=5)
    draw.ellipse((30, 30, 770, 770), outline=LAVENDER + (170,), width=2)
    for x, y, colour in [(100, 128, ICE), (702, 150, LAVENDER), (128, 690, LAVENDER), (688, 676, ICE)]:
        draw.line((x - 11, y, x + 11, y), fill=colour + (220,), width=2)
        draw.line((x, y - 11, x, y + 11), fill=colour + (220,), width=2)
    return image.convert("RGB")


def avatar_illustration(illustration: Image.Image) -> Image.Image:
    """Square avatar from the illustration; the art already has its rune ring."""
    image = _cover(illustration.convert("RGB"), AVATAR, focus=(0.5, 0.44))
    return _sharpen(image)


def _halftone(size: tuple[int, int], spacing: int = 7) -> Image.Image:
    """Transparent overlay of halftone dots in the channel palette."""
    width, height = size
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    for y in range(0, height, spacing):
        for x in range(0, width, spacing):
            offset = (spacing // 2) if (y // spacing) % 2 else 0
            draw.ellipse((x + offset, y, x + offset + 2, y + 2), fill=(255, 255, 255, 26))
    return layer


def _glow_text(draw: ImageDraw.ImageDraw, xy, text, font, colour, glow, spacing=0) -> None:
    """Letter-spaced text with a soft coloured halo behind it."""
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 2)):
        x = xy[0]
        for char in text:
            draw.text((x + dx, xy[1] + dy), char, font=font, fill=glow)
            x += draw.textlength(char, font=font) + spacing
    x = xy[0]
    for char in text:
        draw.text((x, xy[1]), char, font=font, fill=colour)
        x += draw.textlength(char, font=font) + spacing


def _sparkle(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, colour) -> None:
    """Four-point star sparkle, the recurring motif of the key visual."""
    draw.polygon(
        [(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
         (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
         (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
         (cx - r * 0.28, cy - r * 0.28)],
        fill=colour,
    )


def _panel_vivid(title: str, subtitle: str, accent) -> Image.Image:
    """Bold illustrated panel matching the key-visual style."""
    size = (320, 100)
    image = _gradient(size, (24, 16, 62), (10, 22, 66)).convert("RGBA")
    image.alpha_composite(_radial_glow(size, (300, 6), 150, accent, 120))
    image.alpha_composite(_halftone(size))

    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, 318, 98), radius=16, outline=accent + (255,), width=2)
    draw.rounded_rectangle((4, 4, 315, 95), radius=13, outline=(255, 255, 255, 40), width=1)

    # accent bar + sparkle badge on the left
    draw.rounded_rectangle((14, 20, 20, 80), radius=3, fill=accent + (255,))
    _sparkle(draw, 46, 42, 13, accent + (255,))
    _sparkle(draw, 46, 66, 6, (255, 255, 255, 200))

    title_font = _fit_font(title, 214, 24, bold=True)
    _glow_text(draw, (74, 22), title, title_font, (255, 255, 255, 255), accent + (110,), spacing=1)
    draw.line((74, 54, 296, 54), fill=accent + (150,), width=1)
    sub_font = _fit_font(subtitle, 214, 14)
    draw.text((74, 62), subtitle, font=sub_font, fill=(240, 245, 255, 220))
    return image.convert("RGB")


MAGENTA = (236, 92, 200)


def panels() -> dict[str, Image.Image]:
    return {
        "panel_about.png": _panel_vivid("ABOUT AIKO", "Rogue cyber-witch // matcha-powered chaos", LAVENDER),
        "panel_commands.png": _panel_vivid("CHAT COMMANDS", "!hat  !glasses  !ghosts  !lore", MAGENTA),
        "panel_rules.png": _panel_vivid("SPELLBOOK RULES", "Be kind. No spam. No cursed rizz.", ICE),
    }


def _save(image: Image.Image, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    image.save(temporary, format="PNG", optimize=True)
    os.replace(temporary, path)
    return path


def _raw_art(name: str) -> Image.Image | None:
    """Prefer the Gemini illustration when it has been generated."""
    for suffix in (".png", ".jpg", ".jpeg", ".webp"):
        candidate = ASSETS / "raw" / f"{name}_art{suffix}"
        if candidate.exists():
            return Image.open(candidate)
    return None


def build(out_dir: Path = ASSETS, source: Path = SOURCE) -> dict[str, Path]:
    art = Image.open(source)
    banner_raw, offline_raw, avatar_raw = _raw_art("banner"), _raw_art("offline"), _raw_art("avatar")
    images = {
        "channel_banner.png": banner_illustration(banner_raw) if banner_raw else banner(art),
        "offline_screen.png": offline_illustration(offline_raw) if offline_raw else offline(art),
        "profile_avatar.png": avatar_illustration(avatar_raw) if avatar_raw else avatar(art),
        **panels(),
    }
    expected = {
        "channel_banner.png": BANNER,
        "offline_screen.png": OFFLINE,
        "profile_avatar.png": AVATAR,
        "panel_about.png": (320, 100),
        "panel_commands.png": (320, 100),
        "panel_rules.png": (320, 100),
    }
    for name, image in images.items():
        if image.size != expected[name]:
            raise SystemExit(f"{name}: got {image.size}, expected {expected[name]}")
    return {name: _save(image, out_dir / name) for name, image in images.items()}


if __name__ == "__main__":
    made = build()
    for name, path in made.items():
        print(f"{name}: {path} ({path.stat().st_size // 1024} KB)")
