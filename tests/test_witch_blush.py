"""The new blush tag lands on the heart-eyed witch expression."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _witch_entry():
    with open(ROOT / "model_dict.json", encoding="utf-8") as handle:
        models = json.load(handle)
    return next(model for model in models if model["name"] == "witch")


def _model():
    with open(
        ROOT / _witch_entry()["url"].lstrip("/"), encoding="utf-8"
    ) as handle:
        return json.load(handle)


class WitchBlushTests(unittest.TestCase):
    def test_blush_key_exists_and_is_valid_index(self):
        emotion_map = _witch_entry()["emotionMap"]
        self.assertIn("blush", emotion_map)
        index = emotion_map["blush"]
        self.assertIsInstance(index, int)
        self.assertNotIsInstance(index, bool)
        expressions = _model()["FileReferences"]["Expressions"]
        self.assertGreaterEqual(index, 0)
        self.assertLess(index, len(expressions))

    def test_blush_uses_heart_eyed_expression(self):
        # Literal: index 7 is `x.exp3.json`, whose Param60 (heart) is 30.
        self.assertEqual(_witch_entry()["emotionMap"]["blush"], 7)
        expressions = _model()["FileReferences"]["Expressions"]
        self.assertEqual(expressions[7]["Name"], "x")
        with open(
            ROOT / "live2d-models/witch/runtime" / expressions[7]["File"],
            encoding="utf-8",
        ) as handle:
            expression = json.load(handle)
        heart = [p for p in expression["Parameters"] if p["Id"] == "Param60"]
        self.assertEqual(len(heart), 1)
        self.assertGreater(heart[0]["Value"], 0)

    def test_blush_is_distinct_from_joy(self):
        emotion_map = _witch_entry()["emotionMap"]
        self.assertNotEqual(emotion_map["blush"], emotion_map["joy"])


if __name__ == "__main__":
    unittest.main()
