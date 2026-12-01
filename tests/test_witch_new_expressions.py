"""Witch expressions (Task 3) and calmer speech tempo (Task 4).

Task 3: purpose-built eye-wide + item-emphasis witch expressions.

Five new Live2D expressions are appended to the witch model (never reordering
the 12 stock ones) and wired into ``emotionMap``:

- eyes_wide            -> smirk
- eyes_wide_joy        -> joy        (heart, Param60)
- eyes_wide_surprise   -> surprise   (star, Param59)
- anger_focused        -> anger      (Angry, Param53 + brow down)
- sad_soft             -> sadness    (brow up + softer/closed eyes)

All new parameters are Add-blend; values stay moderate.

Task 4: ``.env`` and every offline Kokoro speed fallback use 1.04, and the
smoothed audio chain still contains its ``silenceremove`` filter.
"""

import ast
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENV_PATH = ROOT / ".env"
KOKORO_SERVICE_PATH = ROOT / "tools" / "kokoro_service.py"
KOKORO_BENCHMARK_PATH = ROOT / "tools" / "test_kokoro_offline.py"
KOKORO_SPEED_FILES = (
    KOKORO_SERVICE_PATH,
    ROOT / "tools" / "kokoro_tts.py",
    ROOT / "src" / "open_llm_vtuber" / "tts" / "edge_tts.py",
    KOKORO_BENCHMARK_PATH,
)
RUNTIME = ROOT / "live2d-models" / "witch" / "runtime"
EXPRESSIONS_DIR = RUNTIME / "expressions"
MODEL_PATH = RUNTIME / "witch.model3.json"
MODEL_DICT_PATH = ROOT / "model_dict.json"

# Order in which the five new files are appended to FileReferences.Expressions.
NEW_EXPRESSIONS = (
    "eyes_wide",
    "eyes_wide_joy",
    "eyes_wide_surprise",
    "anger_focused",
    "sad_soft",
)

# Stock expressions established by Task 2; must stay untouched and first.
STOCK_EXPRESSIONS = (
    "h",
    "cw",
    "fz",
    "hdj",
    "ku",
    "mz",
    "sq",
    "x",
    "xx",
    "yj",
    "zs1",
    "zs2",
)

EYE_OPEN_IDS = ("ParamEyeLOpen", "ParamEyeROpen")

# Authoritative ranges from the task brief.
EYE_WIDE_MIN = 0.2
EYE_WIDE_MAX = 0.8
ANGRY_MIN = 10
ANGRY_MAX = 40

# emotion -> new expression file stem
EMOTION_WIRING = {
    "smirk": "eyes_wide",
    "joy": "eyes_wide_joy",
    "surprise": "eyes_wide_surprise",
    "anger": "anger_focused",
    "sadness": "sad_soft",
}

# Parameters that are part of a model blink group must not grow new members.
EXPECTED_GROUPS = [
    {
        "Target": "Parameter",
        "Name": "EyeBlink",
        "Ids": ["ParamEyeLOpen", "ParamEyeROpen"],
    },
    {"Target": "Parameter", "Name": "LipSync", "Ids": ["ParamMouthOpenY"]},
]


def _load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _studio_filter_value(path):
    """Literal string assigned to STUDIO_FILTER in one file (AST, no import)."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "STUDIO_FILTER"
            for target in node.targets
        ):
            return ast.literal_eval(node.value)
    raise AssertionError(f"STUDIO_FILTER assignment not found in {path}")


def _kokoro_speed_defaults(path):
    """String fallbacks passed to getenv("KOKORO_SPEED", ...) in one file."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    defaults = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
        if name != "getenv" or len(node.args) < 2:
            continue
        key, fallback = node.args[0], node.args[1]
        if (
            isinstance(key, ast.Constant)
            and key.value == "KOKORO_SPEED"
            and isinstance(fallback, ast.Constant)
        ):
            defaults.append(fallback.value)
    return defaults


def _expression_path(stem):
    return EXPRESSIONS_DIR / f"{stem}.exp3.json"


def _params(expression):
    return expression.get("Parameters", [])


def _param_map(expression):
    return {p["Id"]: p["Value"] for p in _params(expression)}


def _witch_entry():
    models = _load_json(MODEL_DICT_PATH)
    return next((model for model in models if model["name"] == "witch"), None)


def _registered_expressions():
    model = _load_json(MODEL_PATH)
    return model["FileReferences"]["Expressions"]


class NewExpressionFileTests(unittest.TestCase):
    def test_all_five_new_expression_files_exist(self):
        for stem in NEW_EXPRESSIONS:
            path = _expression_path(stem)
            self.assertTrue(path.is_file(), f"missing expression file: {path}")

    def test_type_is_live2d_expression(self):
        for stem in NEW_EXPRESSIONS:
            expression = _load_json(_expression_path(stem))
            self.assertEqual(
                expression.get("Type"),
                "Live2D Expression",
                f"{stem}: wrong Type",
            )

    def test_every_parameter_uses_add_blend(self):
        for stem in NEW_EXPRESSIONS:
            expression = _load_json(_expression_path(stem))
            self.assertTrue(_params(expression), f"{stem}: no parameters")
            for param in _params(expression):
                self.assertEqual(
                    param.get("Blend"),
                    "Add",
                    f"{stem}: {param.get('Id')} blend {param.get('Blend')!r}",
                )


class EyesWideTests(unittest.TestCase):
    def test_eyes_wide_files_open_both_eyes_within_range(self):
        for stem in ("eyes_wide", "eyes_wide_joy", "eyes_wide_surprise"):
            params = _param_map(_load_json(_expression_path(stem)))
            for eye_id in EYE_OPEN_IDS:
                self.assertIn(eye_id, params, f"{stem}: missing {eye_id}")
                value = params[eye_id]
                self.assertIsInstance(value, (int, float))
                self.assertGreaterEqual(value, EYE_WIDE_MIN, f"{stem}: {eye_id}={value}")
                self.assertLessEqual(value, EYE_WIDE_MAX, f"{stem}: {eye_id}={value}")

    def test_eyes_wide_joy_adds_heart_param60(self):
        params = _param_map(_load_json(_expression_path("eyes_wide_joy")))
        self.assertIn("Param60", params, "eyes_wide_joy: missing heart Param60")
        self.assertGreater(params["Param60"], 0, "heart should be shown (Add > 0)")

    def test_eyes_wide_surprise_adds_star_param59(self):
        params = _param_map(_load_json(_expression_path("eyes_wide_surprise")))
        self.assertIn("Param59", params, "eyes_wide_surprise: missing star Param59")
        self.assertGreater(params["Param59"], 0, "star should be shown (Add > 0)")


class AngerFocusedTests(unittest.TestCase):
    def test_angry_param53_between_10_and_40(self):
        params = _param_map(_load_json(_expression_path("anger_focused")))
        self.assertIn("Param53", params, "anger_focused: missing Angry Param53")
        value = params["Param53"]
        self.assertGreaterEqual(value, ANGRY_MIN)
        self.assertLessEqual(value, ANGRY_MAX)

    def test_brow_down_param_brow_l_y_negative(self):
        params = _param_map(_load_json(_expression_path("anger_focused")))
        self.assertIn("ParamBrowLY", params, "anger_focused: missing ParamBrowLY")
        self.assertLess(params["ParamBrowLY"], 0, "brow down = negative ParamBrowLY")


class SadSoftTests(unittest.TestCase):
    def test_brow_up_param_brow_l_y_positive(self):
        params = _param_map(_load_json(_expression_path("sad_soft")))
        self.assertIn("ParamBrowLY", params, "sad_soft: missing ParamBrowLY")
        self.assertGreater(params["ParamBrowLY"], 0, "brow up = positive ParamBrowLY")

    def test_negative_eye_open_values(self):
        params = _param_map(_load_json(_expression_path("sad_soft")))
        negatives = [
            p
            for p in _params(_load_json(_expression_path("sad_soft")))
            if p["Id"] in EYE_OPEN_IDS and p["Value"] < 0
        ]
        self.assertTrue(
            negatives,
            f"sad_soft: expected negative eye-open Add values, got {params}",
        )


class RegistrationTests(unittest.TestCase):
    def test_stock_expressions_unchanged_and_first(self):
        registered = _registered_expressions()
        stock_names = [e["Name"] for e in registered[: len(STOCK_EXPRESSIONS)]]
        self.assertEqual(stock_names, list(STOCK_EXPRESSIONS))
        self.assertEqual(len(registered), len(STOCK_EXPRESSIONS) + len(NEW_EXPRESSIONS))

    def test_all_five_registered_with_existing_files(self):
        registered = _registered_expressions()
        for stem in NEW_EXPRESSIONS:
            matches = [
                e
                for e in registered
                if e["File"].endswith(f"{stem}.exp3.json") or e["Name"] == stem
            ]
            self.assertEqual(len(matches), 1, f"{stem}: registered {len(matches)} times")
            entry = matches[0]
            self.assertEqual(entry["Name"], stem)
            self.assertEqual(entry["File"], f"expressions/{stem}.exp3.json")
            file_path = (RUNTIME / entry["File"]).resolve()
            self.assertTrue(file_path.is_file(), f"registered file missing: {file_path}")
            self.assertTrue(
                file_path.is_relative_to(RUNTIME.resolve()),
                f"registered file escapes runtime dir: {file_path}",
            )

    def test_blink_and_lipsync_groups_untouched(self):
        model = _load_json(MODEL_PATH)
        self.assertEqual(model["Groups"], EXPECTED_GROUPS)


class EmotionMapWiringTests(unittest.TestCase):
    def test_emotion_map_points_at_new_expression_indices(self):
        witch = _witch_entry()
        self.assertIsNotNone(witch, "no witch entry in model_dict.json")
        emotion_map = witch["emotionMap"]
        registered = _registered_expressions()

        for emotion, stem in EMOTION_WIRING.items():
            expected_index = next(
                i
                for i, e in enumerate(registered)
                if e["File"].endswith(f"{stem}.exp3.json")
            )
            actual = emotion_map.get(emotion)
            self.assertIsInstance(actual, int, f"{emotion}: {actual!r} is not an int")
            self.assertNotIsInstance(actual, bool, f"{emotion}: bool is not an int")
            self.assertEqual(
                actual,
                expected_index,
                f"emotionMap.{emotion}={actual}, expected index {expected_index} ({stem})",
            )

    def test_unaffected_emotions_keep_their_indices(self):
        emotion_map = _witch_entry()["emotionMap"]
        self.assertEqual(emotion_map["neutral"], 0)
        self.assertEqual(emotion_map["fear"], 11)
        self.assertEqual(emotion_map["disgust"], 8)


class CalmSpeechTempoTests(unittest.TestCase):
    def test_env_sets_calmer_kokoro_speed(self):
        text = ENV_PATH.read_text(encoding="utf-8")
        match = re.search(r"(?m)^\s*KOKORO_SPEED\s*=\s*([^\s#]+)", text)
        self.assertIsNotNone(match, "KOKORO_SPEED missing from .env")
        self.assertEqual(match.group(1), "1.04", "KOKORO_SPEED should be 1.04")

    def test_no_stale_1_08_kokoro_speed_defaults(self):
        for path in KOKORO_SPEED_FILES:
            defaults = _kokoro_speed_defaults(path)
            self.assertTrue(defaults, f"{path}: no KOKORO_SPEED fallback found")
            self.assertNotIn(
                "1.08", defaults, f"{path}: stale 1.08 Kokoro speed default"
            )
            self.assertTrue(
                all(value == "1.04" for value in defaults),
                f"{path}: Kokoro speed defaults are {defaults}, expected 1.04",
            )

    def test_kokoro_studio_filter_keeps_silenceremove(self):
        tree = ast.parse(KOKORO_SERVICE_PATH.read_text(encoding="utf-8"))
        value_node = None
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "STUDIO_FILTER"
                for target in node.targets
            ):
                value_node = node.value
                break
        self.assertIsNotNone(
            value_node, "STUDIO_FILTER assignment not found in kokoro_service.py"
        )
        try:
            value = ast.literal_eval(value_node)
        except (ValueError, TypeError, SyntaxError) as exc:
            self.fail(f"STUDIO_FILTER is not a literal string: {exc}")
        self.assertIsInstance(value, str, "STUDIO_FILTER is not a literal string")
        self.assertIn("silenceremove", value, "audio smoothing filter was lost")

    def test_kokoro_benchmark_studio_filter_keeps_silenceremove(self):
        value = _studio_filter_value(KOKORO_BENCHMARK_PATH)
        self.assertIsInstance(
            value, str, "benchmark STUDIO_FILTER is not a literal string"
        )
        self.assertIn(
            "silenceremove", value, "benchmark audio smoothing filter was lost"
        )


if __name__ == "__main__":
    unittest.main()
