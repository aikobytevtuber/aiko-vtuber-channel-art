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

