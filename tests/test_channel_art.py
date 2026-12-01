"""The channel art assets match Twitch's required dimensions and size limits."""

import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "twitch_assets"

EXPECTED = {
    "channel_banner.png": (1200, 480),
    "offline_screen.png": (1920, 1080),
    "profile_avatar.png": (800, 800),
    "panel_about.png": (320, 100),
    "panel_commands.png": (320, 100),
    "panel_rules.png": (320, 100),
}

TWITCH_LIMIT = 10 * 1024 * 1024


class ChannelArtTests(unittest.TestCase):
    def test_assets_exist_with_twitch_dimensions(self):
        for name, size in EXPECTED.items():
            with self.subTest(name=name):
                path = ASSETS / name
                self.assertTrue(path.exists(), f"missing {name}")
                with Image.open(path) as image:
                    self.assertEqual(image.size, size)

    def test_assets_stay_under_upload_limit(self):
        for name in EXPECTED:
            with self.subTest(name=name):
                self.assertLess((ASSETS / name).stat().st_size, TWITCH_LIMIT)

    def test_assets_are_opaque_rgb(self):
        for name in EXPECTED:
            with self.subTest(name=name):
                with Image.open(ASSETS / name) as image:
                    self.assertEqual(image.mode, "RGB")

    def test_reference_render_is_present(self):
        reference = ASSETS / "source" / "aiko_reference.png"
        self.assertTrue(reference.exists(), "model render used as art source is missing")
        with Image.open(reference) as image:
            self.assertGreater(image.height, image.width)


if __name__ == "__main__":
    unittest.main()
