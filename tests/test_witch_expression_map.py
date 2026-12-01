"""witch emotionMap points at real expressions; strong emotions stay distinct."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_EMOTIONS = (
    "neutral",
    "joy",
    "smirk",
    "sadness",
    "surprise",
    "anger",
    "fear",
    "disgust",
)

# Strong negative emotions must never collapse onto the same face.
STRONG_EMOTIONS = ("anger", "fear", "sadness", "disgust")


def _witch_entry():
    with open(ROOT / "model_dict.json", encoding="utf-8") as handle:
        models = json.load(handle)
    return next((model for model in models if model["name"] == "witch"), None)


def _witch_expressions():
    witch = _witch_entry()
    model_path = ROOT / witch["url"].lstrip("/")
    with open(model_path, encoding="utf-8") as handle:
        model = json.load(handle)
    return model["FileReferences"]["Expressions"]


class WitchExpressionMapTests(unittest.TestCase):
    def test_all_required_emotion_keys_exist(self):
        witch = _witch_entry()
        self.assertIsNotNone(witch, "no witch entry in model_dict.json")
        emotion_map = witch["emotionMap"]
        for emotion in REQUIRED_EMOTIONS:
            self.assertIn(emotion, emotion_map, f"missing emotion key: {emotion}")

    def test_every_value_is_integer_index_of_existing_expression(self):
        witch = _witch_entry()
        expressions = _witch_expressions()
        emotion_map = witch["emotionMap"]
        max_index = len(expressions) - 1
        for emotion, index in emotion_map.items():
            self.assertIsInstance(index, int, f"{emotion}: {index!r} is not an int")
            self.assertNotIsInstance(index, bool, f"{emotion}: {index!r} is not an int")
            self.assertGreaterEqual(index, 0, f"{emotion}: index {index} < 0")
            self.assertLessEqual(
                index, max_index, f"{emotion}: index {index} > {max_index}"
            )

    def test_no_two_different_strong_emotions_share_one_index(self):
        emotion_map = _witch_entry()["emotionMap"]
        seen = {}
        for emotion in STRONG_EMOTIONS:
            index = emotion_map[emotion]
            self.assertNotIn(
                index,
                seen,
                f"strong emotions {seen.get(index)!r} and {emotion!r} share index {index}",
            )
            seen[index] = emotion

    def test_neutral_stays_at_index_zero(self):
        self.assertEqual(_witch_entry()["emotionMap"]["neutral"], 0)


if __name__ == "__main__":
    unittest.main()
