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
