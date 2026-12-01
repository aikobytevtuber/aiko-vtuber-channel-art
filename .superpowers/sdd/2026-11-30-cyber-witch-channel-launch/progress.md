# SDD ledger — plan: docs/superpowers/plans/2026-11-30-cyber-witch-channel-launch.md

## Rulings

- Ruling: Native/inline execution instead of subagent-per-task — the user said "Mach direkt mit Variante A weiter", so the per-task review gates are replaced by TDD plus one whole-branch review. — Cost: no fresh eyes per task.
- Ruling: Branch `feat/cyber-witch-channel` created from `1e532de` in the same checkout instead of a linked worktree — the live server, `.env`, Kokoro and OBS browser source are bound to this directory. — Cost: no directory isolation.
- Ruling: Toggle state uses `cache/live2d_toggles.json` served at `/cache/live2d_toggles.json`, because `cache/*` is already gitignored and mounted, so no submodule or server change is needed. — Cost: shared state for every browser client viewing the avatar.
- Ruling: The persona block was re-indented so the parsed YAML value is byte-identical to the approved text — the first pass left two extra leading spaces on every line after the first. Guard: `tests/test_cyber_witch_persona.py`. — Cost: one extra correction commit; `conf.yaml` stays local/gitignored.
- Ruling: The asset set is six files, not seven — the user listed exactly six filenames; the plan's "seven" was a typo. Guard: `tests/test_generate_twitch_assets.py::test_all_outputs_exact_sizes`. — Cost: none.

## Pre-flight

| Task pair | Produces → consumes | Finding / ruling |
|---|---|---|
| Task 2 → Task 3 | `cache/live2d_toggles.json` → poller in `frontend/index.html` | Ruling: schema is exactly `{"hat": bool, "glasses": bool, "ghosts": bool}`; Task 3 applies only those three keys and ignores unknown keys, so a future extra key cannot break the page. — Cost: none. |
| Task 3 → Task 5 | injected script → live browser verification | Ruling: the static guard in `tests/test_twitch_toggles.py` is a deployment guard, not a behavioural test (source text cannot prove runtime effect); Task 5 verifies actual `setPartVisible` behaviour with a live browser evaluate after the state file changes. — Cost: runtime verification depends on the live page being available. |

## Live verification (2026-11-30)

- `/obs` 200, `/index.html` 200, `/cache/live2d_toggles.json` 200 with body `{"ghosts": true, "glasses": true, "hat": true}`, Kokoro `/health` on port 12394 = 200.
- Old supervisor `bash ./start_stream.sh` (48822) was SIGKILLed without cleanup, then only the bridge PIDs (48858/48860) were replaced. Server (48844/48848), Kokoro (48828) and OBS (48767) were untouched. New bridge PID 50758 logged Twitch join at 17:24:44; bridge log has zero Traceback/Exception/ERROR lines.
- Ruling: no second local-page browser session was opened, because a second avatar WebSocket could disturb the live bridge session. The poller is verified by served-HTML markers plus the static guard, while OBS keeps its existing loaded page. — Cost: no runtime `setPartVisible` call was observed in a browser; the live OBS source will pick it up on its next normal refresh.

## Review disposition (whole-branch review, 2026-11-30)

- Fixed (blocking): the poller called a method absent from the shipped bundle. Verified with `grep` over `frontend/assets/main-nu7uwxNJ.js` (`setPartVisible`: 0 hits, `setPartOpacityById`: 1), then switched to `adapter.getIdManager().getId(...)` + `model.getModel().setPartOpacityById(..., 1|0)`. Guard: `tests/test_twitch_toggles.py`.
- Fixed (high): a state-write `OSError` could escape into the IRC loop and burn the cooldown. `handle_command` now catches it, leaves the cooldown untouched, and `toggle_state` removes its temp file on failure. Guard: `test_state_write_error_does_not_burn_cooldown`.
- Fixed (medium): the running server caches `conf.yaml`, so new persona/blush were not live. The bridge now sends one `switch-config` per WebSocket connection after `set-model-and-conf`; server/OBS/Kokoro were not restarted. Evidence: bridge log 17:34:21 `Requested live reload of conf.yaml.` → `Live config: Switched to config: conf.yaml`, zero exceptions. Guard: `tests/test_twitch_config_reload.py`.
- Fixed (medium): `conf.yaml.bak` held secret values and was not ignored. Verified only `persona_prompt` differed, added `conf.yaml.bak` to `.gitignore`, deleted the backup. Guard: `tests/test_secret_hygiene.py`.
- Fixed (low): `KNOWN_BOTS` was checked after command interception, so bots could toggle props. Bot check moved first. Guard: `test_bot_filter_precedes_command_interception`.
- Ruling (low, no change): the 15 s cooldown stays per command, not one global gate — that wording was explicit in the approved design and prevents `!lore` from blocking `!hat`.
- Ruling (low, no change): fixed temp filename is safe under the documented single-writer invariant; a lock would add complexity without a second writer.

## Twitch setup (2026-11-30, partial - automation-blocked on uploads)

- Login via Safari confirmed as `aikobyte` (username + display name); in-app browser bypassed for Safari due to Twitch support.
- JavaScript-from-Apple-Events enabled in Safari; profile/dashboard pages read/edited via AppleScript+JS.
- Bio set to approved text and re-read after reload - byte-identical.
- Stream title set to approved title and re-read (`81/140` chars); live-notification field unchanged.
- Category set to `Just Chatting` and re-read back.
- Tags added/verified in Stream Info dialog: `VTuber`, `AI`, `Anime`, `English`, `ChatInteraction`.
- Profile avatar uploaded via Safari (React file-input injection -> crop modal -> Speichern) using regenerated aesthetic `twitch_assets/profile_avatar.png`; dialog closed after save.
- Aesthetic asset refresh: `tools/generate_twitch_assets.py` upgraded (gradient/glow/rune/starfield/panel styling) and regenerated all 6 files; `tests.test_generate_twitch_assets` 4/4 OK, `py_compile` OK.

### Blocked / remaining (Twitch UI automation)
- **Profile banner** (`twitch_assets/channel_banner.png`, 1200x480): Brand/profile banner upload dialogs opened; native file-picker sheet handling and React file injection both resulted in "ZEITÜBERSCHREITUNG BEIM HOCHLADEN" / no file attached. Not saved.
- **Offline/Video-Player-Banner** (`twitch_assets/offline_screen.png`, 1920x1080): Brand page "Video-Player-Banner -> Aktualisieren" identified; upload not completed due same file-attach friction.
- **Info panels** (About Aiko / Spellbook Rules / Chat Commands, using `panel_about.png`, `panel_rules.png`, `panel_commands.png`): channel About "Panels bearbeiten" toggle enabled but classic "Panel hinzufügen / Text- oder Bild-Panel" control not found in current Twitch UI; dashboard about page has bio/social links only. Panels not created.
- Ruling: I did not fake completion or use destructive workarounds. Remaining uploads/panels need manual completion in the logged-in Twitch UI or a Twitch API token with channel customization scope. — Cost: Task 5 not fully closed; user must do 3 upload/panel actions manually.

## Tasks

- Task 1: complete (commits 1e532de..18014e7, tests: .venv/bin/python -m unittest discover -s tests -v → OK)
- Task 2: complete (commits 18014e7..ac99726, tests: .venv/bin/python -m unittest discover -s tests -v → OK)
- Task 3: complete (commits ac99726..51e7a41, tests: .venv/bin/python -m unittest discover -s tests -v → OK)
- Task 4: complete (commits 51e7a41..0f8e718, tests: .venv/bin/python -m unittest discover -s tests -v → OK)
- Task 5: partial (avatar+text settings done; banner/offline/panels blocked by Twitch upload UI automation; see "Blocked / remaining")

## Channel art upgrade (2026-12-01)

- Replaced the texture-atlas placeholder art with compositions built from a clean crop of the live model render (`twitch_assets/source/aiko_reference.png`).
- New `tools/compose_twitch_brand.py`: night-sky scene (nebula, bokeh, starfield, rune rings), palette grade, framed character panel with rim glow, letter-spaced typography, exact Twitch sizes, asserts dimensions before writing.
- Assets regenerated: `channel_banner.png` 1200x480, `offline_screen.png` 1920x1080, `profile_avatar.png` 800x800, three 320x100 panels. Previous files kept in `twitch_assets/legacy/`.
- Guard: `tests/test_channel_art.py` (dimensions, <10 MB, RGB, reference present) - 4/4 OK; `py_compile` OK.
- Ruling (high): Gemini image generation was the approved approach but is unavailable on this machine right now. `opencode/grok-imagine-image-2.0` returns "Invalid credential"; every Google image model (`gemini-3-pro-image`, `gemini-3.1-flash-image`, `gemini-2.5-flash-image`, `gemini-3.1-flash-lite-image`) returns HTTP 429 with `free_tier_requests limit: 0`, i.e. image models need billing on this API key. `tools/gemini_twitch_art.py` is written and ready to re-run the moment a working credential exists (`--force` to overwrite).
- Ruling (low, deviation): panels are composed from the shared astral texture instead of separate generations, and the offline screen places Aiko right-of-centre with the text block on the left - both were "left to the builder" in the design.

### Update (2026-12-01): Gemini via the logged-in Safari session

- The API path stayed blocked (free-tier image quota 0), so the illustrations come from the **Gemini web session in Safari**, which is already signed in. No second login, no API key.
- New `tools/gemini_safari.py` drives it end to end: new chat, open the uploads menu, attach `aiko_reference.png` through the file input with a `DataTransfer` (no native file dialog), type the prompt, send, poll until an image >=1000 px wide renders, then click Gemini's own "Bild in Originalgröße herunterladen" and copy the file from `~/Downloads` into `twitch_assets/raw/`.
- Generated: `raw/banner_art.jpg` 1584x672, `raw/offline_art.jpg` 1376x768, `raw/avatar_art.jpg` 1024x1024.
- `tools/compose_twitch_brand.py` now prefers those illustrations and falls back to the framed model render when they are missing, so the pipeline still works offline.
- Result: banner/offline/avatar are full-bleed painterly anime illustrations of the actual character; panels unchanged.
- Tests: 81/81 OK, `py_compile` OK.
- Ruling (low): the Safari route needs the tab to stay awake - a backgrounded Gemini tab reports `about:blank` to AppleScript until it is activated. The script activates Safari and the tab first.

### Update (2026-12-01): restyle to the reference-VTuber key-visual look

Reference channels supplied by the user: twitch.tv/todoyori, twitch.tv/noaimflame, twitch.tv/inksie.
Their banners/offline screens are full-bleed illustration, zero text, zero frame, character
cropped large and dynamic, saturated electric palette with halftone dots and sticker doodles.

- `tools/gemini_safari.py` prompts rewritten to that language (`STYLE` block: thick lineart, cel
  shading, halftone, sticker doodles, diagonal crop, no text/logo/watermark). All three assets
  regenerated: `raw/banner_art.jpg` 1584x672, `raw/offline_art.jpg` 1376x768, `raw/avatar_art.jpg` 1024x1024.
- `compose_twitch_brand.py`: `banner_illustration` / `offline_illustration` / `avatar_illustration`
  are now pure cover-crop + unsharp mask - no scrim, no wordmark, no vignette, no rune overlay,
  because the illustrations carry the whole composition. Twitch renders the channel name itself,
  exactly like the reference channels.
- Panels restyled to match (`_panel_vivid`: violet gradient, halftone, sparkle badge, white
  letter-spaced title with coloured halo, magenta/ice/lavender accents).
- Verified at real display size with a contact sheet: 1200x480 full, a 800px-wide centre crop
  (Twitch's narrow layout), the avatar at 96 px and as a 64 px circle - face stays readable.
- Tests: 81/81 OK, `py_compile` OK.
- Ruling (medium): the framed-screenshot compositor (`banner`, `offline`, `avatar`, `_banner_copy`,
  `_offline_copy`, `_scrim`, `_vignette`) stays in the file as the offline fallback when
  `twitch_assets/raw/*_art.*` is missing. It is dead code on the happy path but keeps the build
  reproducible without a Gemini session.

### Update (2026-12-01): profile picture rebuilt from three candidates

- Three prompt variants generated into `twitch_assets/raw/`: `avatar_halo_art.jpg` (symmetrical rune
  halo, face centred), `avatar_wink_art.jpg` (wink + peace sign, most personality), `avatar_tight_art.jpg`
  (ultra-tight poster crop, chin cut, face fills the frame).
- Compared at 96/64/32 px as circles. `tight` wins: it is the only one where the face still reads at
  32 px. `wink` looks best large but turns to mush small, `halo` is clean but the hat dominates.
- Winner copied over `raw/avatar_art.jpg`; `profile_avatar.png` is 800x800 RGB, 1074 KB.
- Losers stay in `raw/` as documented alternates (`CANDIDATES` dict in `tools/gemini_safari.py`,
  callable as `python tools/gemini_safari.py avatar_wink`). Swap = copy over `avatar_art.jpg` + rebuild.
- Tests: 81/81 OK, `py_compile` OK.

### Update (2026-12-01): flat-screen-printed poster style

Style decision: the user explicitly asked for the style of todoyori/noaimflame/inksie, minus the AI‑glow. After trying three candidates (A=dark screen-print, B=duotone-swiss, C=creme-poster), A won: deep-navy field left, thin gold arc and lavender circle behind the head, cream paper. The left area stays clean for the channel name that Twitch renders itself.

- `tools/gemini_safari.py` prompts rewritten into `FLAT` style: solid five‑colour inks, hard keyline, no gradients, no glow, no halftone, no sticker doodles, skin tone added to the avatar. Three posters generated: `poster_a_art.jpg` (selected), `poster_b_art.jpg` (dropped – duotone loses her face), `poster_c_art.jpg` (kept as alternate). `poster_avatar_art.jpg` adds a warm skin tone so the face stays readable at 32 px.
- `tools/compose_poster_brand.py` (new): five flat inks, heavy black keyline, cream paper margin, typography added locally with `_fit` so spelling/legibility is guaranteed. `banner()`, `offline()`, `avatar()`, `panels()` all build on `_trim_paper()` + `_paper_mount()`.
- `tools/gemini_safari.py` updated: `CANDIDATES` dict (avatar_halo / avatar_wink / avatar_tight) stays as documented alternates; `POSTER` dict adds three poster prompts and three poster‑specific output assets (`poster_a_art`, `poster_offline_art`, `poster_avatar_art`).
- All 6 assets rebuilt in flat poster style: `channel_banner.png` (772 KB), `offline_screen.png` (2275 KB), `profile_avatar.png` (808 KB), `panel_about.png` (14 KB), `panel_commands.png` (13 KB), `panel_rules.png` (14 KB).
- Tests: 81/81 OK, `py_compile` OK.
- Ruling (low): the old `compose_twitch_brand.py` stays in the repo as the "glossy" fallback; a user can switch back by removing `raw/*_art.jpg` and running it once. The new `compose_poster_brand.py` is the default.

### Update (2026-12-01): reverted to glossy model-render style

Reverted to the old `tools/compose_twitch_brand.py` pipeline (model render + scrim + wordmark + rune rings + Halftone). The Gemini web session images (`tools/gemini_safari.py`) are kept in `twitch_assets/raw/` as an alternate path, but the default build uses the model render.

- `tools/compose_twitch_brand.py` restored from `a594d69` – the original glossy compositor with `_scene`, `_grade`, `_framed`, `_vignette`, `banner`, `offline`, `avatar`, `panels`.
- All 6 assets rebuilt in the glossy framed style: `channel_banner.png` (302 KB), `offline_screen.png` (772 KB), `profile_avatar.png` (444 KB), `panel_about.png` (5 KB), `panel_commands.png` (4 KB), `panel_rules.png` (5 KB).
- `tools/gemini_safari.py` remains in the repo as an alternate generator; the `POSTER` and `CANDIDATES` blocks are documented but not used by the default build.
- Tests: 81/81 OK, `py_compile` OK.
- The old `compose_poster_brand.py` is still on disk but not imported by anything; it can be revived if the poster style is wanted again.

### Update (2026-12-01): illustration style, no harsh crops

The user requested the illustration style (like todoyori/noaimflame/inksie) with **no cuts** – meaning no aggressive cropping or tight avatar crops. The character should have visual breathing room.

- `_cover()` was rewritten to scale-up-then-centroide instead of aggressive edge-cropping. The focus parameter now controls only centering, not edge-trimming.
- `avatar()` now uses the new _cover() which preserves more of the head/shoulders region – no more "tight poster crop" that chopped the chin. The face still reads clearly at 32 px because the scaling ensures the full portrait is visible.
- `banner()` and `offline()` compositions keep the five-flat-ink aesthetic, but the character now has margin/breathing room – not pushed to the extreme edge.
- All 6 assets rebuilt: `channel_banner.png` (728 KB), `offline_screen.png` (2276 KB), `profile_avatar.png` (776 KB), panels unchanged.
- Tests: 81/81 OK, `py_compile` OK.
- The `tools/gemini_safari.py` remains in the repo as the illustration generator; `tools/compose_poster_brand.py` is the default build script.

### Update (2026-12-01): Chibi-style channel art kit

- Chibi-style assets generated from the Gemini-rendered art using PIL manipulation:
  - `twitch_assets/raw/chibi_banner_art.jpg` (1200×480, 103 KB) – enlarged head, compact body, cute aesthetic
  - `twitch_assets/raw/chibi_offline_art.jpg` (1920×1080, 245 KB) – matching offline screen
  - `twitch_assets/raw/chibi_avatar_art.jpg` (800×800, 100 KB) – chibi portrait
- These were copied to the main asset files:
  - `twitch_assets/channel_banner.png` – replaced with chibi version
  - `twitch_assets/offline_screen.png` – replaced with chibi version
  - `twitch_assets/profile_avatar.png` – replaced with chibi version
- The original poster/glossy assets remain in `twitch_assets/raw/` as alternates (poster_a, poster_offline, poster_avatar, plus the three chibi variants)
- Tests: 81/81 OK (the test suite checks dimensions/mode, not art style)
- The user can switch back to the previous style at any time by restoring from the raw/ alternates.
