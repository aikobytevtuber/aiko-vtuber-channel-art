"""Aiko's Live2D model needs idle motion, talk motion and expressions."""

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "live2d-models" / "snow_leopard" / "runtime"
MODEL_JSON = RUNTIME / "snow_leopard.model3.json"


def _load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


class Live2DMotionTests(unittest.TestCase):
    def test_idle_and_talk_motion_groups_exist(self):
        references = _load(MODEL_JSON)["FileReferences"]
        motions = references.get("Motions", {})

        for group in ("Idle", "Talk"):
            entries = motions.get(group, [])
            self.assertTrue(entries, f"missing {group} motion group")
            for entry in entries:
                self.assertTrue((RUNTIME / entry["File"]).is_file())

    def test_idle_motion_moves_head_breath_and_body(self):
        references = _load(MODEL_JSON)["FileReferences"]
        first_idle = references["Motions"]["Idle"][0]
        motion = _load(RUNTIME / first_idle["File"])
        curve_ids = {curve["Id"] for curve in motion["Curves"]}

        self.assertTrue(motion["Meta"]["Loop"])
        for parameter in (
            "ParamAngleX",
            "ParamAngleY",
            "ParamAngleZ",
            "ParamBodyAngleX",
            "ParamBreath",
        ):
            self.assertIn(parameter, curve_ids)

    def test_talk_motion_is_a_non_looping_reaction(self):
        references = _load(MODEL_JSON)["FileReferences"]
        first_talk = references["Motions"]["Talk"][0]
        motion = _load(RUNTIME / first_talk["File"])

        self.assertFalse(motion["Meta"]["Loop"])
        self.assertIn(
            "ParamAngleX", {curve["Id"] for curve in motion["Curves"]}
        )

    def test_expressions_are_wired_to_emotion_map(self):
        references = _load(MODEL_JSON)["FileReferences"]
        expressions = references.get("Expressions", [])
        self.assertGreaterEqual(len(expressions), 5)
        for expression in expressions:
            self.assertTrue((RUNTIME / expression["File"]).is_file())

        models = _load(ROOT / "model_dict.json")
        snow = next(model for model in models if model["name"] == "snow_leopard")
        emotion_map = snow["emotionMap"]

        self.assertIn("neutral", emotion_map)
        self.assertIn("joy", emotion_map)
        self.assertTrue(
            set(emotion_map.values()).issubset(set(range(len(expressions))))
        )


if __name__ == "__main__":
    unittest.main()
