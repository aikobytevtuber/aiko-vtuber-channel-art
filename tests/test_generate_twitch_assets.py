"""Twitch graphics exist at exact sizes, use the palette, and are deterministic."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from tools import generate_twitch_assets as gen

ROOT = Path(__file__).resolve().parents[1]
MODEL_DIR = ROOT / "live2d-models/witch"

EXPECTED_SIZES = {
    "profile_avatar.png": (800, 800),
    "channel_banner.png": (1200, 480),
    "offline_screen.png": (1920, 1080),
    "panel_about.png": (320, 100),
    "panel_rules.png": (320, 100),
    "panel_commands.png": (320, 100),
}


def near(pixel, colour, tolerance=28):
    return all(abs(a - b) <= tolerance for a, b in zip(pixel[:3], colour))


def rgb(hex_colour):
    return tuple(int(hex_colour[i : i + 2], 16) for i in (1, 3, 5))


class GenerateTwitchAssetsTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)

    def test_all_outputs_exact_sizes(self):
        paths = gen.generate_all(self.out, MODEL_DIR)
        self.assertEqual(set(paths), set(EXPECTED_SIZES))
        for name, size in EXPECTED_SIZES.items():
            with self.subTest(name=name):
                path = self.out / name
                self.assertTrue(path.exists())
                with Image.open(path) as image:
                    self.assertEqual(image.format, "PNG")
                    self.assertEqual(image.size, size)

    def test_every_image_uses_all_three_palette_colours(self):
        gen.generate_all(self.out, MODEL_DIR)
        targets = [rgb(gen.PALETTE[key]) for key in ("ice", "lavender", "deep")]
        for name in EXPECTED_SIZES:
            with self.subTest(name=name):
                with Image.open(self.out / name) as image:
                    pixels = image.convert("RGB")
                    for target in targets:
                        self.assertTrue(
                            any(
                                near(pixels.getpixel((x, y)), target)
                                for y in range(0, pixels.height, 4)
                                for x in range(0, pixels.width, 4)
                            ),
                            f"{name} misses {target}",
                        )

    def test_text_panels_are_deterministic(self):
        first = gen.generate_all(self.out / "a", MODEL_DIR)
        second = gen.generate_all(self.out / "b", MODEL_DIR)
        for name in ("panel_about.png", "panel_rules.png", "panel_commands.png"):
            with self.subTest(name=name):
                self.assertEqual(first[name].read_bytes(), second[name].read_bytes())

    def test_banner_has_non_background_content_in_right_third(self):
        gen.generate_all(self.out, MODEL_DIR)
        with Image.open(self.out / "channel_banner.png") as image:
            pixels = image.convert("RGB")
            deep = rgb(gen.PALETTE["deep"])
            x0 = pixels.width // 3 * 2
            hits = sum(
                1
                for y in range(pixels.height)
                for x in range(x0, pixels.width)
                if not near(pixels.getpixel((x, y)), deep, 24)
            )
        self.assertGreater(hits, 4000)


if __name__ == "__main__":
    unittest.main()
