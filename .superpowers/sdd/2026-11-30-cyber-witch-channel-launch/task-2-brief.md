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

