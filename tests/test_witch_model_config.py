"""Config sanity: Aiko's stream uses the witch Live2D model."""

import json
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


class WitchModelConfigTests(unittest.TestCase):
    def test_conf_selects_witch_model(self):
        with open(ROOT / "conf.yaml", encoding="utf-8") as handle:
            conf = yaml.safe_load(handle)

        self.assertEqual(conf["character_config"]["live2d_model_name"], "witch")

    def test_witch_model_entry_has_an_existing_model_file(self):
        with open(ROOT / "model_dict.json", encoding="utf-8") as handle:
            models = json.load(handle)

        witch = next((model for model in models if model["name"] == "witch"), None)
        self.assertIsNotNone(witch, "no witch entry in model_dict.json")

        url = witch["url"]
        self.assertTrue(url, "witch entry has no url")
        model_path = ROOT / url.lstrip("/")
        self.assertTrue(model_path.is_file(), f"missing witch model file: {url}")


if __name__ == "__main__":
    unittest.main()
