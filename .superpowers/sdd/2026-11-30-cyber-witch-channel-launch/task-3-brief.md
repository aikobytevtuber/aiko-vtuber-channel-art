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

