#!/usr/bin/env python3
"""Create and wire subtle idle/talk motions + expressions for the Aiko model.

The shipped snow_leopard model has no motion or expression files, so the
frontend's startRandomMotion("Idle"/"Talk") calls are no-ops. This script is
idempotent and only writes JSON assets next to the existing .moc3.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "live2d-models" / "snow_leopard" / "runtime"
MOTIONS_DIR = RUNTIME / "motions"
EXPRESSIONS_DIR = RUNTIME / "expressions"
MODEL_JSON = RUNTIME / "snow_leopard.model3.json"
MODEL_DICT = ROOT / "model_dict.json"

EMOTIONS = ["neutral", "joy", "smirk", "sadness", "surprise", "anger", "fear", "disgust"]


def curve(parameter: str, points: list) -> dict:
    """Build a Cubism motion curve; segment type 0 means linear interpolation."""
    segments = [points[0][0], points[0][1]]
    for time, value in points[1:]:
        segments.extend([0, time, value])
    return {"Target": "Parameter", "Id": parameter, "Segments": segments}


def meta(curves: list, duration: float, loop: bool, fade_in: float, fade_out: float) -> dict:
    segment_count = 0
    point_count = 0
    for item in curves:
        segment_count += 1
        point_count += 1
        index = 2
        while index < len(item["Segments"]):
            if item["Segments"][index] == 3:  # cubic Bezier
                segment_count += 1
                point_count += 3
                index += 7
            else:
                segment_count += 1
                point_count += 1
                index += 3
    return {
        "Duration": duration,
        "Fps": 30.0,
        "FadeInTime": fade_in,
        "FadeOutTime": fade_out,
        "Loop": loop,
        "AreBeziersRestricted": False,
        "CurveCount": len(curves),
        "TotalSegmentCount": segment_count,
        "TotalPointCount": point_count,
        "UserDataCount": 0,
        "TotalUserDataSize": 0,
    }


def write_motion(filename: str, curves: list, duration: float, loop: bool,
                 fade_in: float, fade_out: float) -> str:
    payload = {
        "Version": 3,
        "Meta": meta(curves, duration, loop, fade_in, fade_out),
        "Curves": curves,
    }
    path = MOTIONS_DIR / filename
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return f"motions/{filename}"


def build_motions() -> dict:
    idle = write_motion(
        "aiko_idle.motion3.json",
        [
            curve("ParamAngleX", [(0, 0), (1.5, 5), (3.0, -4), (4.5, 4), (6.0, 0)]),
            curve("ParamAngleY", [(0, 0), (2.0, 3), (4.0, -3), (6.0, 0)]),
            curve("ParamAngleZ", [(0, 0), (1.5, -2), (3.0, 2), (4.5, -1), (6.0, 0)]),
            curve("ParamBodyAngleX", [(0, 0), (2.0, 2), (4.0, -2), (6.0, 0)]),
            curve("ParamBodyAngleZ", [(0, 0), (3.0, 1), (6.0, 0)]),
            curve("ParamBreath", [(0, 0), (1.5, 0.5), (3.0, 0), (4.5, 0.5), (6.0, 0)]),
            curve("ParamEyeBallX", [(0, 0), (2.0, 0.2), (4.0, -0.2), (6.0, 0)]),
        ],
        duration=6.0,
        loop=True,
        fade_in=0.8,
        fade_out=0.8,
    )
    talk = write_motion(
        "aiko_talk.motion3.json",
        [
            curve("ParamAngleX", [(0, 0), (0.4, 3), (0.9, -1), (1.5, 2), (2.4, 0)]),
            curve("ParamAngleY", [(0, 0), (0.6, 2), (1.2, -2), (1.8, 1), (2.4, 0)]),
            curve("ParamAngleZ", [(0, 0), (0.5, -3), (1.0, 2), (1.6, -1), (2.4, 0)]),
            curve("ParamBodyAngleX", [(0, 0), (0.7, 2), (1.4, -1), (2.4, 0)]),
            curve("ParamBreath", [(0, 0), (1.2, 0.3), (2.4, 0)]),
        ],
        duration=2.4,
        loop=False,
        fade_in=0.25,
        fade_out=0.4,
    )
    return {"Idle": [{"File": idle}], "Talk": [{"File": talk}]}


EXPRESSION_VALUES = {
    "neutral": {},
    "joy": {
        "ParamEyeLSmile": 1.0, "ParamEyeRSmile": 1.0,
        "ParamMouthForm": 1.0, "ParamEyeLOpen": -0.2, "ParamEyeROpen": -0.2,
    },
    "smirk": {"ParamEyeRSmile": 1.0, "ParamMouthForm": 0.6},
    "sadness": {
        "ParamBrowLY": -0.6, "ParamMouthForm": -0.5,
        "ParamEyeLOpen": -0.3, "ParamEyeROpen": -0.3,
    },
    "surprise": {
        "ParamEyeLOpen": 1.0, "ParamEyeROpen": 1.0,
        "ParamBrowLY": 0.8, "ParamMouthOpenY": 0.4,
    },
    "anger": {
        "ParamBrowLY": -0.8, "ParamEyeLOpen": -0.3,
        "ParamEyeROpen": -0.3, "ParamMouthForm": -0.6,
    },
    "fear": {"ParamBrowLY": 0.7, "ParamEyeLOpen": 1.0, "ParamEyeROpen": 1.0,
             "ParamMouthForm": -0.4},
    "disgust": {"ParamBrowLY": -0.5, "ParamEyeLOpen": -0.5,
                "ParamEyeROpen": -0.5, "ParamMouthForm": -0.8},
}


def build_expressions() -> list:
    EXPRESSIONS_DIR.mkdir(parents=True, exist_ok=True)
    entries = []
    for name in EMOTIONS:
        payload = {
            "Type": "Live2D Expression",
            "FadeInTime": 0.25,
            "FadeOutTime": 0.4,
            "Parameters": [
                {"Id": parameter, "Value": value, "Blend": "Add"}
                for parameter, value in EXPRESSION_VALUES[name].items()
            ],
        }
        filename = f"expressions/aiko_{name}.exp3.json"
        (RUNTIME / filename).write_text(
            json.dumps(payload, indent=2) + "\n", encoding="utf-8"
        )
        entries.append(
            {"Name": name, "File": filename, "FadeInTime": 0.25, "FadeOutTime": 0.4}
        )
    return entries


def main() -> None:
    model = json.loads(MODEL_JSON.read_text(encoding="utf-8"))
    model["FileReferences"]["Motions"] = build_motions()
    model["FileReferences"]["Expressions"] = build_expressions()
    MODEL_JSON.write_text(json.dumps(model, indent=2) + "\n", encoding="utf-8")

    models = json.loads(MODEL_DICT.read_text(encoding="utf-8"))
    for entry in models:
        if entry.get("name") == "snow_leopard":
            entry["idleMotionGroupName"] = "Idle"
            entry["emotionMap"] = {name: index for index, name in enumerate(EMOTIONS)}
    MODEL_DICT.write_text(json.dumps(models, indent=2) + "\n", encoding="utf-8")
    print(f"Wired {len(EMOTIONS)} expressions and Idle/Talk motions for snow_leopard.")


if __name__ == "__main__":
    main()
