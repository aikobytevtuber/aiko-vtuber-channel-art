#!/usr/bin/env python3
"""Compose Aiko's Twitch graphics as flat screen-printed posters.

The look: five flat inks, hard edges, heavy black keyline, cream paper, no
gradient, no glow, no halftone. Typography is set here with a heavy grotesque
so the spelling is always right, and the illustrations come from
``twitch_assets/raw/poster_*_art.*`` (see ``tools/gemini_safari.py``).

Run from the repo root:
    .venv/bin/python tools/compose_poster_brand.py
"""

from __future__ import annotations

import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "twitch_assets"
RAW = ASSETS / "raw"

PAPER = (250, 246, 236)
NAVY = (19, 39, 72)
INK = (16, 18, 24)
ICE = (125, 211, 252)
LAVENDER = (192, 132, 252)
GOLD = (226, 178, 96)

BANNER = (1200, 480)
OFFLINE = (1920, 1080)
AVATAR = (800, 800)
PANEL = (320, 100)

BLACK = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
BOLD = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"


def _font(size: int, heavy: bool = True) -> ImageFont.FreeTypeFont:
    path = BLACK if heavy else BOLD
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def _tracked(draw: ImageDraw.ImageDraw, xy, text: str, font, colour, spacing: int = 0) -> int:
    """Draw letter-spaced text and return the final x position."""
    x, y = xy
    for char in text:
        draw.text((x, y), char, font=font, fill=colour)
        x += draw.textlength(char, font=font) + spacing
    return int(x)


def _tracked_width(draw: ImageDraw.ImageDraw, text: str, font, spacing: int = 0) -> int:
    return int(sum(draw.textlength(c, font=font) for c in text) + spacing * max(0, len(text) - 1))


def _fit(draw: ImageDraw.ImageDraw, text: str, width: int, size: int, heavy: bool = True, spacing: int = 0):
    while size > 10:
        font = _font(size, heavy)
        if _tracked_width(draw, text, font, spacing) <= width:
            return font
        size -= 2
    return _font(size, heavy)


def _is_paper(pixel: tuple[int, int, int]) -> bool:
    return pixel[0] > 232 and pixel[1] > 226 and pixel[2] > 208


def _trim_paper(image: Image.Image) -> Image.Image:
    """Drop the paper margin the generator baked in, keeping any bleeding edges."""
    width, height = image.size
    pixels = image.load()

    def row_is_paper(y: int) -> bool:
        samples = range(0, width, 4)
        return sum(_is_paper(pixels[x, y]) for x in samples) > 0.85 * len(samples)

    def col_is_paper(x: int) -> bool:
        samples = range(0, height, 4)
        return sum(_is_paper(pixels[x, y]) for y in samples) > 0.85 * len(samples)

    top = 0
    while top < height // 4 and row_is_paper(top):
        top += 1
    bottom = height - 1
    while bottom > height * 3 // 4 and row_is_paper(bottom):
        bottom -= 1
    left = 0
    while left < width // 4 and col_is_paper(left):
        left += 1
    right = width - 1
    while right > width * 3 // 4 and col_is_paper(right):
        right -= 1
    return image.crop((left, top, right + 1, bottom + 1))


def _cover(image: Image.Image, size: tuple[int, int], focus: tuple[float, float] = (0.5, 0.5)) -> Image.Image:
    """Scale image to size with given focus point (0.5,0.5 = centre).

    The focus is applied *after* the resize, i.e. the whole art is first scaled
    to at least the target size, then centroided. This avoids aggressive edge‑cropping.
    """
    width, height = size
    art_w, art_h = image.size
    # Scale up if smaller, or scale to target maintaining aspect
    scale = max(width / art_w, height / art_h, 1.0)
    new_w, new_h = int(art_w * scale), int(art_h * scale)
    scaled = image.resize((new_w, new_h), Image.Resampling.LANCZOS)
    # Centroide the target size within the scaled art
    left = (new_w - width) // 2
    top = (new_h - height) // 2
    return scaled.crop((left, top, left + width, top + height))


def _paper_mount(field: Image.Image, size: tuple[int, int], margin: tuple[int, int, int, int]) -> Image.Image:
    """Lay the print field onto cream paper, bleeding off the right edge."""
    left, top, right, bottom = margin
    inner = (size[0] - left - right, size[1] - top - bottom)
    canvas = Image.new("RGB", size, PAPER)
    canvas.paste(_cover(field, inner), (left, top))
    return canvas


def _flat_shadow(draw: ImageDraw.ImageDraw, xy, text: str, font, offset: int = 5, colour=LAVENDER) -> None:
    draw.text((xy[0] + offset, xy[1] + offset), text, font=font, fill=colour)


def banner(art: Image.Image) -> Image.Image:
    field = _trim_paper(art.convert("RGB"))
    image = _paper_mount(field, BANNER, (16, 14, 0, 14))
    draw = ImageDraw.Draw(image)

    left = 62
    wordmark = "AIKOBYTE"
    font = _fit(draw, wordmark, 520, 104, heavy=True, spacing=6)
    _flat_shadow(draw, (left, 136), wordmark, font, offset=6, colour=(120, 74, 168))
    _tracked(draw, (left, 136), wordmark, font, PAPER, 6)

    sub = _font(21, heavy=False)
    _tracked(draw, (left + 3, 252), "DIGITAL ASTRAL-WITCH", sub, LAVENDER, 5)

    draw.rectangle((left + 3, 300, left + 440, 304), fill=GOLD)
    draw.ellipse((left + 432, 294, left + 448, 310), fill=GOLD)
    draw.ellipse((left + 436, 298, left + 444, 306), fill=NAVY)

    tag = _font(16, heavy=False)
    _tracked(draw, (left + 3, 326), "RIZZ SCANNER ONLINE", tag, PAPER, 4)
    _tracked(draw, (left + 3, 352), "CYBER MAGIC LIVE", tag, PAPER, 4)
    return image


def offline(art: Image.Image) -> Image.Image:
    field = _trim_paper(art.convert("RGB"))
    image = _paper_mount(field, OFFLINE, (26, 22, 0, 22))
    draw = ImageDraw.Draw(image)

    left = 118
    head = _fit(draw, "BRB", 620, 250, heavy=True, spacing=8)
    _flat_shadow(draw, (left, 232), "BRB", head, offset=10, colour=(120, 74, 168))
    _tracked(draw, (left, 232), "BRB", head, PAPER, 8)

    sub = _fit(draw, "BREWING CHAOS", 640, 58, heavy=True, spacing=5)
    _tracked(draw, (left + 4, 520), "BREWING CHAOS", sub, LAVENDER, 5)

    draw.rectangle((left + 4, 610, left + 620, 616), fill=GOLD)
    draw.ellipse((left + 610, 602, left + 632, 624), fill=GOLD)
    draw.ellipse((left + 616, 608, left + 626, 618), fill=NAVY)

    info = _font(24, heavy=False)
    _tracked(draw, (left + 4, 650), "BACK IN A MOMENT", info, PAPER, 4)
    _tracked(draw, (left + 4, 690), "SPELLBOOK IS REBOOTING", info, PAPER, 4)

    foot = _font(20, heavy=False)
    _tracked(draw, (left + 4, 972), "TWITCH.TV/AIKOBYTE", foot, GOLD, 4)
    return image


def avatar(art: Image.Image) -> Image.Image:
    return _cover(art.convert("RGB"), AVATAR)


def _panel(title: str, subtitle: str, accent, scale: int = 4) -> Image.Image:
    """Draw at 4x and downsample so the flat shapes stay clean at 320 px."""
    width, height = PANEL
    image = Image.new("RGB", (width * scale, height * scale), NAVY)
    draw = ImageDraw.Draw(image)
    s = scale

    draw.ellipse((width * s - 92 * s, -46 * s, width * s + 34 * s, 62 * s), fill=(29, 52, 92))
    draw.rectangle((2 * s, 2 * s, (width - 3) * s, (height - 3) * s), outline=PAPER, width=2 * s)
    draw.rectangle((12 * s, 18 * s, 18 * s, (height - 18) * s), fill=accent)
    mid = height // 2
    draw.ellipse((36 * s, (mid - 12) * s, 60 * s, (mid + 12) * s), outline=accent, width=3 * s)

    title_font = _fit(draw, title, 216 * s, 25 * s, heavy=True, spacing=s)
    draw.text((76 * s, 18 * s), title, font=title_font, fill=PAPER)
    draw.rectangle((76 * s, 52 * s, (width - 24) * s, 54 * s), fill=GOLD)
    sub_font = _fit(draw, subtitle, 214 * s, 14 * s, heavy=False)
    draw.text((76 * s, 62 * s), subtitle, font=sub_font, fill=(214, 206, 196))
    return image.resize(PANEL, Image.Resampling.LANCZOS)


def panels() -> dict[str, Image.Image]:
    return {
        "panel_about.png": _panel("ABOUT AIKO", "Rogue cyber-witch // matcha-powered chaos", LAVENDER),
        "panel_commands.png": _panel("CHAT COMMANDS", "!hat  !glasses  !ghosts  !lore", ICE),
        "panel_rules.png": _panel("SPELLBOOK RULES", "Be kind. No spam. No cursed rizz.", GOLD),
    }


def _save(image: Image.Image, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    image.save(temporary, format="PNG", optimize=True)
    os.replace(temporary, path)
    return path


def _raw(name: str, variant: str = "poster") -> Image.Image:
    """Get art by name and variant (poster or chibi)."""
    suffix = ".jpg"
    candidates = {
        "banner": ["poster_a", "chibi_banner"],
        "offline": ["poster_offline", "chibi_offline"],
        "avatar": ["poster_avatar", "chibi_avatar"],
    }
    names = candidates.get(name, [f"{name}_art"])
    for base_name in names:
        for suffix in (suffix,):
            candidate = RAW / f"{base_name}_art{suffix}"
            if candidate.exists():
                return Image.open(candidate)
    raise SystemExit(f"missing {name}_art.jpg - run tools/gemini_safari.py {name}")


def build(variant: str = "poster") -> dict[str, Path]:
    images = {
        "channel_banner.png": banner(_raw("banner", variant)),
        "offline_screen.png": offline(_raw("offline", variant)),
        "profile_avatar.png": avatar(_raw("avatar", variant)),
        **panels(),
    }
    expected = {
        "channel_banner.png": BANNER,
        "offline_screen.png": OFFLINE,
        "profile_avatar.png": AVATAR,
        "panel_about.png": PANEL,
        "panel_commands.png": PANEL,
        "panel_rules.png": PANEL,
    }
    for name, size in expected.items():
        if images[name].size != size:
            raise AssertionError(f"{name}: {images[name].size} != {size}")
    return {name: _save(image.convert("RGB"), Path(out_dir) / name) for name, image in images.items()}
        "channel_banner.png": BANNER,
        "offline_screen.png": OFFLINE,
        "profile_avatar.png": AVATAR,
        "panel_about.png": PANEL,
        "panel_commands.png": PANEL,
        "panel_rules.png": PANEL,
    }
    for name, size in expected.items():
        if images[name].size != size:
            raise AssertionError(f"{name}: {images[name].size} != {size}")
    return {name: _save(image.convert("RGB"), Path(out_dir) / name) for name, image in images.items()}


if __name__ == "__main__":
    for name, path in build().items():
        print(f"{name}: {path} ({path.stat().st_size // 1024} KB)")
