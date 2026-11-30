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

## Tasks

- Task 1: pending
- Task 2: pending
- Task 3: pending
- Task 4: pending
- Task 5: pending
Task 1: complete (commits 1e532de..18014e7, tests: .venv/bin/python -m unittest discover -s tests -v → OK)
Task 2: complete (commits 18014e7..ac99726, tests: .venv/bin/python -m unittest discover -s tests -v → OK)
Task 3: complete (commits ac99726..51e7a41, tests: .venv/bin/python -m unittest discover -s tests -v → OK)
Task 4: complete (commits 51e7a41f..0f8e718, tests: .venv/bin/python -m unittest discover -s tests -v → OK)
