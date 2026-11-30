# Witch Expression Upgrade Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Run Aiko on the `witch` Live2D model with natural-but-clear facial emotion, including wider eyes and heart/star emphasis.

**Architecture:** Model selection stays in `conf.yaml`; expression-to-emotion mapping stays in `model_dict.json`; new `.exp3.json` files add parameters the stock 12 expressions lack. No frontend rebuild, no VTube Studio dependency.

**Tech Stack:** Live2D Cubism 3 model files, Open-LLM-VTuber playground adapter API, Python 3 unittest, ffmpeg for audio checks.

**Spec:** `WITCH_EXPRESSION_DESIGN.md`

## Global Constraints
- `TTS_PROVIDER=kokoro`, offline only; no cloud fallback.
- Secrets stay in `.env` only; nothing secret in `conf.yaml` or model JSON.
- OBS is never restarted; the browser source reconnects on its own.
- No git repo in this project: skip commit steps, keep the original files backed up as `.bak` before editing.
- Tests run with `.venv/bin/python -m unittest discover -s tests -v` (pytest is unavailable).
- Facial effect target: "deutlich, aber natürlich" – no exaggerated cartoon values.

## Review Focus
- Missing/renamed expression file → model fails to load; Task 2 test asserts every registered expression file exists.
- `emotionMap` pointing past the expression array → silent no-op or wrong face; Task 2 test asserts every index is in range.
- New expressions clobbering blinking/lip-sync → Task 3 browser check verifies blink still works and eyes return to normal.
- Emotion tag emitted but not applied by the playground → Task 5 live WS check with `[smirk]`/[surprise] confirms visible change.
- Speed change making speech sluggish or clipping → Task 4 duration/peak check plus existing `test_audio_smoothing.py`.

---

### Task 1: Model switch and config sanity

**Files:**
- Modify: `conf.yaml:34`
- Test: `tests/test_witch_model_config.py`

**Interfaces:**
- Produces: `live2d_model_name == 'witch'`; a `witch` entry in `model_dict.json` with an existing `url`.

- [x] **Step 1: Write the failing test**
  Assert that `conf.yaml` parses and `live2d_model_name` is `'witch'`, and that a `model_dict.json` entry named `witch` has a URL whose file exists.

- [x] **Step 2: Run it to verify it fails**
  Run: `.venv/bin/python -m unittest tests.test_witch_model_config -v`
  Expected: FAIL on `live2d_model_name` still being `snow_leopard`.

- [x] **Step 3: Back up and switch the model**
  Copy `conf.yaml` to `conf.yaml.bak`, then set `live2d_model_name: 'witch'` on line 34. Leave every other config key untouched.

- [x] **Step 4: Run the test to verify it passes**
  Run: `.venv/bin/python -m unittest tests.test_witch_model_config -v`
  Expected: PASS.

### Task 2: Visual expression audit and corrected emotion map

**Files:**
- Modify: `model_dict.json` (`witch.emotionMap`)
- Test: `tests/test_witch_expression_map.py`

**Interfaces:**
- Consumes: `witch` model entry from Task 1.
- Produces: `emotionMap` keys `neutral, joy, smirk, sadness, surprise, anger, fear, disgust` mapping to valid expression indices; documented visual meaning of each of the 12 stock expressions in `WITCH_EXPRESSION_DESIGN.md`.

- [x] **Step 1: Write the failing test**
  Assert every emotion key above exists in `witch.emotionMap`, every value is an integer within `0..len(expressions)-1` of `witch.model3.json`, and no two *different* strong emotions (anger, fear, sadness) share one index.

- [x] **Step 2: Run it to verify it fails**
  Run: `.venv/bin/python -m unittest tests.test_witch_expression_map -v`
  Expected: FAIL because `anger` and `disgust` currently collide at index 6.

- [x] **Step 3: Capture the expression raster**
  Use the browser on `http://127.0.0.1:12393/` with `window.getLAppAdapter().setExpression(i)` for each `i` in `0..11`; screenshot each and record which face matches which emotion in `WITCH_EXPRESSION_DESIGN.md`. Use `x`=heart and `xx`=star from `witch.cdi3.json` (星星/心) as anchors.

- [x] **Step 4: Update the mapping**
  Back up `model_dict.json`, then set `witch.emotionMap` to the indices established by Step 3. Keep `neutral: 0`.

- [x] **Step 5: Run the test to verify it passes**
  Run: `.venv/bin/python -m unittest tests.test_witch_expression_map -v`
  Expected: PASS.

### Task 3: Eye-wide and item-emphasis expressions

**Files:**
- Create: `live2d-models/witch/runtime/expressions/eyes_wide.exp3.json`
- Create: `live2d-models/witch/runtime/expressions/eyes_wide_joy.exp3.json`
- Create: `live2d-models/witch/runtime/expressions/eyes_wide_surprise.exp3.json`
- Create: `live2d-models/witch/runtime/expressions/anger_focused.exp3.json`
- Create: `live2d-models/witch/runtime/expressions/sad_soft.exp3.json`
- Modify: `live2d-models/witch/runtime/witch.model3.json`
- Modify: `model_dict.json`
- Test: `tests/test_witch_new_expressions.py`

**Interfaces:**
- Consumes: audit results from Task 2.
- Produces: expression indices for `surprise`, `smirk`, `joy`, `anger`, `sadness` that use the new files; parameter IDs and moderate values fixed by the test.

- [x] **Step 1: Write the failing test**
  Assert each of the five new `.exp3.json` files exists, has `"Type": "Live2D Expression"`, all have `"Blend": "Add"`, the three `eyes_wide*` files contain both `ParamEyeLOpen` and `ParamEyeROpen` with values in `0.2..0.8`, `eyes_wide_joy` also contains `Param60` (heart) and `eyes_wide_surprise` also contains `Param59` (star), `anger_focused` contains `Param53` (Angry) between 10 and 40 plus `ParamBrowLY` below 0, `sad_soft` contains `ParamBrowLY` above 0 and negative eye-open values, and all five are registered in `witch.model3.json` with files that exist. Assert `emotionMap` points `surprise`, `smirk`, `joy`, `anger`, `sadness` at the indices of their respective new files.

- [x] **Step 2: Run it to verify it fails**
  Run: `.venv/bin/python -m unittest tests.test_witch_new_expressions -v`
  Expected: FAIL on missing `eyes_wide.exp3.json`.

- [x] **Step 3: Create the five expression files**
  Use Add blend, `ParamEyeLOpen`/`ParamEyeROpen` = 0.5 for the plain variant and 0.35–0.5 for the others; add a mild brow lift where the model exposes brow parameters. Keep `anger_focused` and `sad_soft` moderate (no value outside the test's ranges). Do not touch blink group parameters.

- [x] **Step 4: Register and wire them**
  Append the five entries to `FileReferences.Expressions` in `witch.model3.json`; point `emotionMap.surprise` at `eyes_wide_surprise`, `smirk` at `eyes_wide`, `joy` at `eyes_wide_joy`, `anger` at `anger_focused`, `sadness` at `sad_soft` (indices from the new array order). Do not reorder the stock expressions established in Task 2.

- [x] **Step 5: Run the test to verify it passes**
  Run: `.venv/bin/python -m unittest tests.test_witch_new_expressions -v`
  Expected: PASS.

### Task 4: Slightly calmer speech tempo

**Files:**
- Modify: `.env`

**Interfaces:**
- Consumes: smoothed audio chain from earlier work.

- [x] **Step 1: Write the failing test**
  Add to `tests/test_witch_new_expressions.py` a test asserting `.env` contains `KOKORO_SPEED=1.04` and that `STUDIO_FILTER` in `tools/kokoro_service.py` still contains `silenceremove` (regression guard for the smoothing fix).

- [x] **Step 2: Run it to verify it fails**
  Run: `.venv/bin/python -m unittest tests.test_witch_new_expressions -v`
  Expected: FAIL on `KOKORO_SPEED`.

- [x] **Step 3: Change the speed**
  Back up `.env`, set `KOKORO_SPEED=1.04`, leave all other keys unchanged.

- [x] **Step 4: Run the test to verify it passes**
  Run: `.venv/bin/python -m unittest tests.test_witch_new_expressions -v`
  Expected: PASS.

### Task 5: Live verification

**Files:**
- Log: `logs/server.log`

**Interfaces:**
- Consumes: all changes above after a controlled restart of the local stream stack.

- [x] **Step 1: Restart the stack without touching OBS**
  Kill only `start_stream.sh`, `run_server.py`, `twitch_bridge.py`, `kokoro_service.py`; relaunch with `AI_ONLY_STREAM=1 PYTHONUNBUFFERED=1 STARTUP_GRACE=30` and log to `/tmp/scratchpad/s30.log`.

- [x] **Step 2: Check endpoints**
  Run: `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:12393/obs` and `curl -s http://127.0.0.1:12394/health`.
  Expected: `200` and `{"ready": true, ...}`.

- [x] **Step 3: Full test suite and compile**
  Run: `.venv/bin/python -m unittest discover -s tests -v` and `.venv/bin/python -m py_compile src/open_llm_vtuber/tts/edge_tts.py tools/kokoro_service.py`.
  Expected: all tests PASS, compile silent.

- [x] **Step 4: Browser visual check**
  Reload the playground tab, confirm the witch model renders, run `setExpression` on the new indices, screenshot, and confirm eyes widen and heart/star appear without breaking blinking.

- [x] **Step 5: Live WS and log audit**
  Send one text input with an emotion tag, wait for `conversation-chain-end`, then check logs since restart for real `429`, `Chrome tabs open`, or exceptions.
  Expected: one in-character answer, zero of those error signatures.
