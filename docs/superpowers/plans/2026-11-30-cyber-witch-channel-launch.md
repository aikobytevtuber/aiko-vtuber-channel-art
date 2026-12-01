# Cyber-Witch Channel Launch Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the Cyber-Witch persona, chat-driven Live2D prop toggles, generated Twitch graphics, and a configured `aikobyte` channel without interrupting the live stream.

**Architecture:** The Twitch bridge intercepts `!` commands before its existing filter, flips a small JSON state file in the already-served `cache/` directory, and enqueues a director-note prompt so Aiko reacts through the normal LLM/TTS pipeline. A script appended to the existing OBS-mode `frontend/index.html` polls that JSON and calls `getModel().setPartVisible()` on the witch model's hat/glasses/ghost parts. A standalone Pillow generator builds the six brand images from the witch textures.

**Tech Stack:** Python 3.10, unittest, `uv`-managed `.venv`, Pillow 12.3.0, Live2D Cubism SDK via the built frontend bundle, in-app Playwright browser.

**Spec:** `docs/superpowers/specs/2026-11-30-cyber-witch-channel-launch-design.md`

## Global Constraints

- Never close or restart OBS, VTube Studio, or the running stream stack.
- `TTS_PROVIDER=kokoro`, offline only; no Edge/gTTS fallback; do not edit `.env`.
- Secrets stay in `.env`; never print or commit them.
- `conf.yaml` and `frontend/index.html` are local gitignored/submodule state; preserve the existing OBS-mode script byte-for-byte.
- Tests: `.venv/bin/python -m unittest discover -s tests -v`.
- All generated graphics use `#7DD3FC`, `#C084FC`, `#0F172A`.
- Toggle state file `cache/live2d_toggles.json` must be written atomically and default to all parts visible.

## Review Focus

- A viewer types `!hat` while Aiko is speaking — the command must still toggle and enqueue one reaction, not stack a second conversation. → `tests/test_twitch_toggles.py::test_command_while_speaking_still_toggles_once`
- A viewer spams `!glasses` every second — only one toggle per 15 s, and no raw `!glasses` text reaches the LLM. → `test_global_cooldown_blocks_spam`, `test_commands_never_reach_llm_as_chat`
- Twitch goes down mid-command — the bridge reconnects with backoff and the last toggle state remains on disk. → `test_state_file_survives_reload`, `test_reconnect_backoff_unchanged`
- A prompt-injection line is wrapped in a command-looking prefix — it must still be filtered before the LLM. → `test_injection_prefixed_with_bang_is_not_llm_input`
- The generator runs on a clean checkout with no `twitch_assets/` — it must create the directory and all six images at exact sizes without secrets or network access. → `tests/test_generate_twitch_assets.py::test_all_outputs_exact_sizes`
- The frontend bundle loads before the toggle state file exists — the poller must swallow the 404 and keep polling. → `test_poller_handles_missing_state_file` (static guard in `tests/test_twitch_toggles.py`)

---

### Task 1: Cyber-Witch persona prompt and `blush` emotion tag

**Files:**
- Modify: `conf.yaml:44-70` (local, gitignored)
- Modify: `model_dict.json:39-48`
- Create: `tests/test_witch_blush.py`

**Interfaces:**
- Produces: `witch.emotionMap["blush"] == 7`, where index 7 is `x.exp3.json` (`Param60=30`, heart eyes).

- [ ] **Step 1: Write the failing test**

`tests/test_witch_blush.py` must assert: the `witch` entry has a `blush` key; its value is an `int` in range of `FileReferences.Expressions`; the expression at that index has a `Parameters` entry with `Id == "Param60"` and positive `Value`; and `blush` is distinct from `joy`.

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv/bin/python -m unittest tests/test_witch_blush.py -v` → FAIL on missing `blush` key.

- [ ] **Step 3: Add the mapping and replace the persona prompt**

In `model_dict.json`, add `"blush": 7` to the `witch.emotionMap`. In `conf.yaml`, replace the entire block under `persona_prompt: |` with the exact user-supplied Cyber-Witch text (including blank lines and all bullet levels). Do not change any other config key. Back up `conf.yaml` to `conf.yaml.bak` first.

- [ ] **Step 4: Run the test and the existing witch guard suite**

Run: `.venv/bin/python -m unittest discover -s tests -v` → all tests pass, including `test_witch_expression_map.py`.

- [ ] **Step 5: Commit**

`git add model_dict.json tests/test_witch_blush.py docs/superpowers/specs/2026-11-30-cyber-witch-channel-launch-design.md docs/superpowers/plans/2026-11-30-cyber-witch-channel-launch.md && git commit -m "feat(witch): cyber-witch persona and blush emotion tag"`

---

### Task 2: Toggle state module and Twitch chat commands

**Files:**
- Create: `twitch_toggles.py`
- Modify: `twitch_bridge.py:151-175, 218-240`
- Test: `tests/test_twitch_toggles.py`

**Interfaces:**
- `TOGGLE_PARTS: dict[str, tuple[str, ...]]` = `{"hat": ("Part45", "Part42"), "glasses": ("Part53",), "ghosts": ("Part2", "Part7", "Part8", "Part9")}`
- `COMMAND_COOLDOWN = 15.0`
- `TOGGLE_STATE_PATH = Path("cache/live2d_toggles.json")`
- `load_state(path: Path) -> dict[str, bool]` — missing/corrupt file returns all `True`.
- `toggle_state(name: str, path: Path) -> bool` — flips one key and atomically writes the file; returns the new value.
- `handle_command(text: str, nick: str, now: float, path: Path) -> Optional[str]` — returns a director-note prompt for a known, non-cooldowned command; otherwise `None`.
- `COMMAND_REACTIONS: dict[str, tuple[str, ...]]` — exact in-character reaction lines; `!lore` is exactly two sentences.
- Consumes: `twitch_bridge.clean_and_filter` existing filters; Produces: prompts appended to `chat_queue`.

- [ ] **Step 1: Write the failing tests**

Cover exactly these tests: `test_global_cooldown_blocks_spam` (second command inside 15 s blocked, one after allowed), `test_command_while_speaking_still_toggles_once`, `test_commands_never_reach_llm_as_chat`, `test_injection_prefixed_with_bang_is_not_llm_input`, `test_each_command_flips_only_its_parts`, `test_lore_does_not_change_state`, `test_reaction_prompt_contains_exact_line`, `test_state_file_survives_reload`, `test_missing_state_defaults_visible`, `test_corrupt_state_defaults_visible`, `test_atomic_write_leaves_no_temp_file`, `test_reconnect_backoff_unchanged` (assert the existing backoff constants in `twitch_bridge.py` are untouched).

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests/test_twitch_toggles.py -v` → FAIL, module missing.

- [ ] **Step 3: Implement `twitch_toggles.py`**

Keep this module free of IRC/WebSocket I/O. Write state with a temp file in the same directory followed by `os.replace`. Use `time.monotonic()` for cooldowns and a module-level dict keyed by command name. Reaction prompts must read `[Director note: ... Aiko says exactly: "<line>"]` so the existing pipeline speaks them verbatim.

- [ ] **Step 4: Wire the commands into `twitch_bridge.py`**

In `twitch_session()`, immediately after `nick, text = match.group(1), match.group(2)` and before bot filtering, call `handle_command(...)`. On a non-`None` result, append it to `chat_queue` with a `log.info` line and `continue`. Leave `clean_and_filter`'s existing `text.startswith("!")` drop in place for unknown `!` commands.

- [ ] **Step 5: Run the focused and full suites**

Run: `.venv/bin/python -m unittest tests/test_twitch_toggles.py -v` then `.venv/bin/python -m unittest discover -s tests -v` → all pass.

- [ ] **Step 6: Commit**

`git add twitch_toggles.py twitch_bridge.py tests/test_twitch_toggles.py && git commit -m "feat(twitch): !hat !glasses !ghosts !lore with live part toggles"`

---

### Task 3: Frontend toggle poller

**Files:**
- Modify: `frontend/index.html` (submodule working tree)
- Test: `tests/test_twitch_toggles.py`
- Local exclude: `frontend/.git/info/exclude` add `live2d_toggles.json` if needed

**Interfaces:**
- Consumes: `cache/live2d_toggles.json` written by Task 2; Produces: `setPartVisible` calls on `window.getLAppAdapter().getModel()`.

- [ ] **Step 1: Write the failing static guard**

Assert `frontend/index.html` still contains the original OBS-mode script verbatim, and additionally contains: `/cache/live2d_toggles.json`, a 500 ms interval, `setPartVisible`, and all seven part IDs. Assert the script has a `try`/`catch` around each apply so a missing adapter cannot break the page, and include `test_poller_handles_missing_state_file` asserting the script uses `cache: 'no-store'` plus a timestamp query and no unguarded `throw`.

- [ ] **Step 2: Run it to verify it fails**

Run: `.venv/bin/python -m unittest tests/test_twitch_toggles.py -v` → FAIL on missing poller strings.

- [ ] **Step 3: Append a self-contained poller script**

Add a second IIFE after the existing one, preserving the existing script byte-for-byte. Poll with `fetch(url + '?_=' + Date.now(), {cache: 'no-store'})`, compare against the last applied state, and apply only changed parts via `window.getLAppAdapter().getModel().setPartVisible(id, value)`. Guard with `typeof window.getLAppAdapter === 'function'` and wrap the whole body in `try/catch`. No console errors on 404.

- [ ] **Step 4: Run the full suite and smoke-check the live page**

Run: `.venv/bin/python -m unittest discover -s tests -v`; then `curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:12393/index.html` → 200. Do not reload OBS.

- [ ] **Step 5: Commit the test**

`git add tests/test_twitch_toggles.py && git commit -m "test(twitch): guard frontend part-toggle poller"` (the `frontend/` patch stays a local working-tree change, like the existing OBS script).

---

### Task 4: Twitch branding graphics generator

**Files:**
- Create: `tools/generate_twitch_assets.py`
- Create: `tests/test_generate_twitch_assets.py`
- Output: `twitch_assets/` (seven PNGs, tracked)

**Interfaces:**
- `PALETTE = {"ice": "#7DD3FC", "lavender": "#C084FC", "deep": "#0F172A"}`
- `generate_all(out_dir: Path, model_dir: Path) -> dict[str, Path]` — creates `out_dir`, returns the seven output paths.

- [ ] **Step 1: Write the failing tests**

Assert exact sizes: `profile_avatar.png` 800×800, `channel_banner.png` 1200×480, `offline_screen.png` 1920×1080, and each of `panel_about.png`, `panel_rules.png`, `panel_commands.png` 320×100. Assert all files exist, are PNG, contain at least one pixel near each palette colour, and that generating twice is deterministic for the text panels. Also assert the banner contains non-background pixels in the right third (the text area).

- [ ] **Step 2: Run them to verify they fail**

Run: `.venv/bin/python -m unittest tests/test_generate_twitch_assets.py -v` → FAIL, module missing.

- [ ] **Step 3: Implement the generator**

Use Pillow `Image`/`ImageDraw`/`ImageFont` only, no network. Load `witch.8192/texture_00.png` and `texture_01.png` from `model_dir/runtime`, downscale first, then crop a face-centred region for the avatar and a wider strip for the banner. Composite over deep-space backgrounds with ice/lavender glow rings and a thin border. Draw exact texts: banner `AIKOBYTE // DIGITAL ASTRAL-WITCH`, offline `AIKO IS RECHARGING HER SPELLBOOK...` and `STREAM OFFLINE`, panels `ABOUT AIKO`, `SPELLBOOK RULES`, `CHAT COMMANDS` plus the command list `!hat !glasses !ghosts !lore`. Use a bundled system font; if none is found, fall back to `ImageFont.load_default()` with scaling so text stays legible. Write atomically.

- [ ] **Step 4: Run the generator and tests**

Run: `.venv/bin/python tools/generate_twitch_assets.py` then `.venv/bin/python -m unittest discover -s tests -v` → outputs created, all tests pass.

- [ ] **Step 5: Commit**

`git add tools/generate_twitch_assets.py tests/test_generate_twitch_assets.py twitch_assets && git commit -m "assets(witch): generate Twitch branding graphics"`

---

### Task 5: Live verification and Twitch channel setup

**Files:**
- Modify: `.superpowers/sdd/2026-11-30-cyber-witch-channel-launch/progress.md` (ledger)
- No product code changes here.

**Interfaces:**
- Consumes: all four tasks; the user logs into the in-app browser tab.

- [ ] **Step 1: Verify the live stack without restarting anything**

Check `/obs` and `/health` still answer, `frontend/index.html` is served, `/cache/live2d_toggles.json` returns 200 after a test toggle write, and the running bridge process picked up the new command code only after a controlled restart of `twitch_bridge.py` (never OBS/VTube Studio).

- [ ] **Step 2: Open the Twitch tab and wait for the user**

Open `https://www.twitch.tv` in a new in-app browser tab, tell the user it is ready, and wait for their login confirmation. Do not touch account settings before that confirmation.

- [ ] **Step 3: Apply channel settings**

Bio: `Rogue Cyber-Witch AI born from an overclocked server & ancient astral magic. Powered by virtual iced matcha, chaos, and chat's questionable rizz. 🔮⚡`
Title: `[EN] Rogue Cyber-Witch AI rates your rizz & brews chaos 🔮⚡ | !hat !glasses !lore`
Category: `Just Chatting` (fallback `VTubers`); tags: `VTuber`, `AI`, `Anime`, `English`, `ChatInteraction`.
Upload `profile_avatar.png` as avatar, `channel_banner.png` as banner, `offline_screen.png` as offline screen.
Create three info panels using `panel_about.png`, `panel_rules.png`, `panel_commands.png`, titled `About Aiko`, `Spellbook Rules`, `Chat Commands`.

- [ ] **Step 4: Confirm and record evidence**

Take screenshots of the saved settings and the live channel, verify each field by re-reading the page, and write the evidence paths into the ledger. Do not publish an unconfirmed change.

- [ ] **Step 5: Commit the ledger**

`git add .superpowers/sdd/2026-11-30-cyber-witch-channel-launch && git commit -m "docs(witch): channel launch verification ledger"`
