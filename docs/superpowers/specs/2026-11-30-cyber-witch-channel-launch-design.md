# Cyber-Witch Channel Launch — Design

## Intent

Aiko (`aikobyte`) moves from the ice-blue cyber-kitsune persona to a full Cyber-Witch identity, gets a matching on-stream prop control layer driven by chat, a generated set of Twitch brand graphics, and a configured Twitch channel. The stream must keep running throughout; nothing here may require closing OBS or VTube Studio.

## Goals

- Replace `persona_prompt` in `conf.yaml` with the exact user-supplied Cyber-Witch text.
- Add `!hat`, `!glasses`, `!ghosts`, `!lore` to the Twitch bridge with a 15-second cooldown, real Live2D part toggling, and short in-character reactions.
- Map `blush` to the heart-eyed expression and expose it through the existing LLM emotion-tag mechanism.
- Generate six Twitch graphics into `twitch_assets/` from the witch model's textures and the fixed palette.
- Configure channel bio, title, category, tags, and three info panels on twitch.tv/aikobyte.

## Non-goals

- No OBS restart, no VTube Studio changes, no server or frontend rebuild.
- No changes to TTS provider, model selection, or the existing witch expression ordering.
- No new keyword-trigger coupling between arbitrary chat words and expressions.
- No secret or `.env` edit; no cloud TTS fallback.

## Constraints

- `conf.yaml` and `.env` are gitignored local state; prompt changes apply on this machine only.
- `frontend/` is a dirty submodule with a pre-existing OBS-mode script in `index.html`; that script must be preserved byte-for-byte.
- The built frontend bundle only exposes `window.getLAppAdapter().getModel()` — no source, no `setPartVisible` wrapper, no custom WS control handler.
- Static files are mounted from `frontend/` at `/` and from `cache/` at `/cache`; `cache/*` is gitignored.
- Tests run with `.venv/bin/python -m unittest discover -s tests -v` (no `tests/__init__.py`, no pytest).
- Pillow is installed into the active `.venv` (`uv pip install --python .venv/bin/python Pillow`, resolved 12.3.0).

## Approaches

**A — Poll a local JSON state file from the injected frontend script (chosen).** The bridge writes `cache/live2d_toggles.json` atomically; a small script appended to the existing `frontend/index.html` polls `/cache/live2d_toggles.json` every 500 ms and calls `getModel().setPartVisible(id, bool)` on change. No rebuild, no server change, OBS browser source keeps its session and simply reloads when it next reconnects. Cost: up to 500 ms toggle latency, and the state file is shared with any other client viewing the page.

**B — Server broadcast + frontend source rebuild (rejected).** Cleanest long-term, but the frontend is a prebuilt submodule with no source checkout here; rebuilding risks breaking the live OBS source for a cosmetic control.

**C — Expression-only "simulation" (rejected).** Expression files cannot toggle Cubism parts, so this would not actually hide the hat, glasses, or ghosts.

## Decisions (controller calls)

- Toggle state lives at `cache/live2d_toggles.json` (`/cache/live2d_toggles.json`), initial state all parts visible; writes are atomic via temp file + `os.replace`.
- Part sets: hat `Part45`, `Part42`; glasses `Part53`; ghosts `Part2`, `Part7`, `Part8`, `Part9`.
- Poll interval 500 ms with `cache: 'no-store'` plus a timestamp query; errors are swallowed so the page cannot break.
- Cooldown is global per command (15 s). Per-user throttling is already handled by the bridge's existing 3 s per-user cooldown.
- Commands are intercepted before the `!`-filter in `clean_and_filter`; they never reach the LLM as raw chat.
- Reactions are sent as director-note prompts containing an exact in-character line, so the existing audio/emotion pipeline speaks them without a new TTS path.
- `blush` maps to index `7` (`x.exp3.json`, `Param60=30` heart eyes), distinct from `joy=13` which adds wide eyes.
- Palette is fixed: ice blue `#7DD3FC`, lavender `#C084FC`, deep space `#0F172A`.
- Graphics are generated from `texture_00.png` / `texture_01.png` in the witch runtime folder; no external downloads.
- Channel setup is performed by the controller in the in-app browser after the user logs in; live account changes are only made with the user's stated go-ahead.

## Build order

1. Prompt + `blush` mapping and guards.
2. Toggle state module + bridge command handling and tests.
3. Frontend injected poller and static guard test.
4. Pillow graphics generator and output tests.
5. Live verification, then Twitch channel setup in the browser.
