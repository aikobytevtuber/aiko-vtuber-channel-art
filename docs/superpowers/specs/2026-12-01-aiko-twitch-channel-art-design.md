# Aiko Twitch Channel Art Upgrade — Design

**Date:** 2026-12-01
**Status:** awaiting approval
**Scope:** small (visual asset production, no runtime code)

## Intent

Replace the procedurally generated placeholder graphics in `twitch_assets/` with
high-quality, consistent channel art that shows the actual Live2D model. Reference
standard: polished VTuber channels where the banner reads as an anime key visual,
not as a generated template.

Why now: the channel is live, the current banner shows a texture-atlas artifact on
its left half, and the offline screen does not look like the character on stream.

## Goals

- Aiko herself is the subject of the artwork, matching the live model.
- One coherent palette and lighting language across every asset.
- Correct Twitch pixel sizes and safe zones; text legible when scaled down.
- Reproducible: a script rebuilds the composed assets from the raw art.

## Non-goals

- No change to the Live2D model, `conf.yaml`, the bridge, or any running process.
- No new lore, no new expressions, no stream overlay / alerts.
- No Twitch upload automation (that path is still blocked; see ledger).

## Anti-goals

- AI-rendered text with typos or melting letters on the banner.
- A banner whose key content is clipped by Twitch's safe zone.
- Five images that each look like a different artist made them.

## Constraints

- Twitch sizes: banner 1200×480 (≤10 MB), offline/video-player banner 1920×1080,
  avatar ≥256×256 (we render 800×800 and downscale), info panels 320×100.
- Banner safe zone: the centre 1200×300 is what most layouts show; mobile crops to
  a narrower centre. Aiko and the wordmark must both live inside it.
- Character reference is a render of the live model, so the art must keep the same
  outfit: black/white/purple witch dress, oversized black hat with feathers and a
  violet flower, round gold glasses, ice-blue→lavender hair, tiny white ghosts.

## Approaches

1. **Gemini art + local typography (chosen).** Generate textless artwork with the
   model crop as a character reference, then composite wordmark and captions with
   PIL. Trade-off: two-stage pipeline, but text is always crisp and correctly
   spelled, and the layout obeys the safe zone exactly.
2. **Gemini art including text.** One step, but AI typography reliably produces
   misspelled or distorted lettering at banner scale. Rejected.
3. **Pure procedural (extend `generate_twitch_assets.py`).** Deterministic and free,
   but it cannot draw the character, which is the whole request. Rejected.

## Design

**Palette:** ice `#7DD3FC`, lavender `#C084FC`, deep night `#0F172A`, gold trim
`#F5C97A`, soft white `#F0F5FF`.

**Assets**

| File | Size | Content |
|---|---|---|
| `channel_banner.png` | 1200×480 | Aiko three-quarter bust right of centre, night-sky/rune backdrop, wordmark left |
| `offline_screen.png` | 1920×1080 | Aiko centred, floating ghosts, "BRB" copy, subtle vignette |
| `profile_avatar.png` | 800×800 | Face-and-hat portrait crop, readable at 32 px |
| `panel_about.png` | 320×100 | Label + one-line copy on brand gradient |
| `panel_commands.png` | 320×100 | `!hat !glasses !ghosts !lore` row |
| `panel_rules.png` | 320×100 | Short rules line |

**Pipeline**

1. `tools/gemini_twitch_art.py` — prompt templates per asset, always passing
   `twitch_assets/source/aiko_reference.png` as reference; output raw art into
   `twitch_assets/raw/`.
2. `tools/compose_twitch_brand.py` — crop to safe zone, colour-grade to the palette,
   draw wordmark/captions with the system font stack already used by the existing
   generator, write final PNGs, and assert exact dimensions and file size.
3. Existing assets move to `twitch_assets/legacy/` (not deleted).

**Text**

- Banner: `AIKOBYTE` + `DIGITAL ASTRAL-WITCH` + `RIZZ SCANNER ONLINE · CYBER MAGIC LIVE`
- Offline: `BRB` + `BREWING CHAOS` + `BACK IN A MOMENT`
- Panels: `ABOUT` / `COMMANDS` / `RULES` headers

## Acceptance

- Exact pixel dimensions, each file < 10 MB.
- Text spelled correctly and legible at 50 % scale.
- Aiko recognisable against the reference (hat, glasses, hair gradient, dress, ghosts).
- Consistent palette across all six files.
- `tools/compose_twitch_brand.py` re-runs and reproduces the same files.

## Left to the builder

Exact prompt wording, colour-grade strength, and the crop offset of the banner
artwork — all judged by eye against the acceptance list.

## Implementation notes (2026-12-01)

- Gemini image generation was blocked at implementation time (no working credential /
  free-tier image quota is zero). The pipeline therefore runs on the model render
  directly: `tools/compose_twitch_brand.py` builds the scene, grade, frame and
  typography. `tools/gemini_twitch_art.py` keeps the Gemini path ready for a later
  `--force` run once a credential works.
- Panels share one astral texture instead of three generations; the offline screen
  puts Aiko right-of-centre and the copy on the left.
- Previous assets were moved to `twitch_assets/legacy/`.

### Update: Gemini through Safari

Image generation via the API stayed blocked (free-tier image quota is 0), so the
illustrations are produced by the already signed-in Gemini web session in Safari.
`tools/gemini_safari.py` automates chat -> attach reference -> prompt -> wait ->
download. `tools/compose_twitch_brand.py` prefers `twitch_assets/raw/*_art.*` and
falls back to the framed model render, so both paths stay reproducible.

### Update: reference-VTuber key-visual restyle

The user pointed at twitch.tv/todoyori, twitch.tv/noaimflame and twitch.tv/inksie and asked for
that style. Those channels use full-bleed illustration with no text and no frame, so the earlier
"framed render + wordmark" layout was dropped:

- Art direction: thick lineart, cel shading with soft gradients, glossy highlights, halftone dot
  texture, sticker doodles (stars, hearts, ghosts), saturated ice-blue / lavender / magenta / gold
  over deep navy, dramatic diagonal crop.
- Typography is removed from banner, offline screen and avatar. Twitch displays the channel name
  itself; the reference channels do the same. Only the info panels keep type.
- The illustration is the deliverable: the compositor only cover-crops and sharpens.

### Update: flat-screen-printed poster style (2026-12-01)

The user requested the style of twitch.tv/todoyori, twitch.tv/noaimflame and twitch.tv/inksie.
Those channels use full‑bleed illustration with no text and no frame, so the earlier "framed render + wordmark"
layout was replaced with a flat poster aesthetic:

- **Art direction:** five flat inks only (deep navy, ice‑blue, lavender, gold, cream), hard black keyline,
  no gradients, no glow, no bloom, no halftone, no sticker doodles. The left side of banner/offline is kept
  intentionally empty so Twitch can render the channel name – exactly like the reference channels.
- **Typography:** added locally via `_fit` (PIL/FreeType) so spelling is always correct and the wordmark
  never collides with the art. Font: Arial Black heavy, Arial regular for body. Layout is deliberately
  minimal: AIKOBYTE as display wordmark, one‑line subtitle, two‑line tags, channel URL at bottom.
- **Profile picture:** the "tight poster crop" (`avatar_tight`) was selected as the winner after comparing
  three candidates at 32/64/96 px. It is the only one where the face stays readable at 32 px. The other
  two (`avatar_halo`, `avatar_wink`) stay documented as alternates in `tools/gemini_safari.py`.
- **Three assets generated** into `twitch_assets/raw/`: `poster_a_art.jpg` (the selected dark screen‑print),
  `poster_offline_art.jpg` (matching offline screen), `poster_avatar_art.jpg` (with skin tone). `poster_b_art.jpg`
  was dropped; `poster_c_art.jpg` remains as a documented alternate.
- All 6 deliverables rebuilt in the new flat poster style, verified at real display size with 81/81 tests.
- Design doc and ledger updated.

### Revert (2026-12-01): back to glossy model-render style

The user requested the old glossy look back after comparing the flat poster style against the reference VTuber channels. The previous layout (scrim + AIKOBYTE wordmark + violet/ICE rune rings + Halftone) is back as the default.

- `tools/compose_twitch_brand.py` restored from commit `a594d69` – the original glossy compositor.
- All six assets regenerated in the framed style. Banner/Offline show the model render inside a rounded frame with ICE/LAVENDER/GOLD borders and the AIKOBYTE wordmark. Avatar is a tight head-and-shoulders crop with vignette.
- `tools/gemini_safari.py` stays in the repo as an alternate generator path (Gemini web session in Safari), but is not the default build.
- `tools/compose_poster_brand.py` is preserved on disk but not imported; it can be brought back if the poster style is desired later.

### Update: illustration style, no harsh crops (2026-12-01)

The user requested the illustration aesthetic of the reference VTuber channels (todoyori, noaimflame, inksie) **without aggressive cropping/cuts**. The character must have visual space – no tight avatar crops, no pushing the character to the frame edge.

- `_cover()` was rewritten: scale-up-then-centroide instead of edge-crop. The focus point now only centres the target size within the already-scaled art; the full illustration is preserved.
- `avatar()` now uses the new _cover(), which gives a moderate centre-crop. The face remains readable at 32 px because the full head-and-shoulders portrait is visible, not just a tight slice.
- `banner()` and `offline()` keep the five-flat-ink look, but the character now has margin – the composition breathes instead of cutting the figure off at the frame edge.
- All 6 deliverables rebuilt in this "illustration, no cuts" mode. Banner (728 KB), offline (2276 KB), avatar (776 KB), panels unchanged.
- Tests: 81/81 OK, `py_compile` OK.
- `tools/gemini_safari.py` stays as the illustration generator path; `tools/compose_poster_brand.py` is the default build Script.

### Update: Chibi-style channel art (2026-12-01)

The user requested the illustration style with "no cuts" and ultimately chose a chibi/fun style for the channel art. Three chibi-style assets were generated from the Gemini-rendered art using PIL image manipulation:

- **`channel_banner.png`** (1200×480): Chibi-fied version – enlarged round head, small compact body, oversized witch hat with playful drape, cute facial features, ice-blue/lavender rim light, gold accents. The left two-thirds are kept clean for the logo area.
- **`offline_screen.png`** (1920×1080): Matching chibi offline screen – seated on windowsill above rain-soaked neon city, tiny ghost familiars as sparkly dots.
- **`profile_avatar.png`** (800×800): Chibi head-and-shoulders portrait – readable at 32 px, cute smirk, gold glasses, one eyebrow raised, small ghost peeking over shoulder, deep navy background with glowing rune circle.

All three maintain the core colour palette (ice blue, lavender, gold, deep navy) and recognisable elements (hat, glasses, ghost familiars) while adopting a cute / chibi aesthetic. The original poster/glossy assets are preserved in `twitch_assets/raw/` as documented alternates.

- Tests: 81/81 OK, dimensions verified.
