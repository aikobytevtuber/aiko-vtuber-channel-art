# Witch Expression Upgrade – Design

## Ziel
Aiko läuft künftig auf dem `witch`-Live2D-Modell und zeigt Gefühle **deutlich, aber
natürlich**: Mimik wechselt passend zum Text, Augen öffnen sich bei Überraschung/
Flirt weiter, und dieitem-Toggles (Herz/Stern) werden als subtile Betonung genutzt.
Die Sprache bleibt smoothed (Kokoro + Filter); Tempo wird leicht gesenkt.

## Was im Modell wirklich vorhanden ist
- 12 Expressions: `cw`, `fz`, `h`, `hdj`, `ku`, `mz`, `sq`, `x`, `xx`, `yj`, `zs1`, `zs2`
- `x` = Herz (`Param60`), `xx` = Stern (`Param59`) – laut `witch.cdi3.json` (星星/心)
- `zs1`/`zs2` = zwei Gesten-Parameter (`Param61`/`Param62`)
- Keine der 12 Expressions ändert `ParamEyeLOpen`/`ParamEyeROpen`
- Nur eine Motion-Gruppe: `Idle` (VTube Studio läuft nicht, daher keine Hotkeys nutzbar)

## Änderungen
1. `conf.yaml`: `live2d_model_name: 'witch'`
2. `model_dict.json`: `emotionMap` für `witch` auf die visuell geprüften Expression-Indizes
   setzen (joy/smirk/sadness/surprise/anger/fear/disgust/neutral). Herz/Stern werden
   an passende Gefühle gekoppelt, nicht an Chat-Keywords.
3. Neue Expression-Dateien im Witch-Runtime-Ordner (Add-Blend, moderat):
   - `eyes_wide.exp3.json`: `ParamEyeLOpen` / `ParamEyeROpen` + Augbrauen leicht anheben
   - `eyes_wide_joy.exp3.json`: Augen weit + Herz-Toggle (für joy/flirt)
   - `eyes_wide_surprise.exp3.json`: Augen weit + Stern-Toggle (für surprise)
   Diese werden in `witch.model3.json` registriert und im `emotionMap` verdrahtet.
4. `.env`: `KOKORO_SPEED=1.04` (kleiner, ruhiger Schritt; Audio-Filter bleiben).
5. Kein Eingriff in OBS, VTube Studio oder den fertigen Frontend-Bundle.

## Verifikation
- Neue Unit-Tests: Expression-Dateien vorhanden/valide, `emotionMap` zeigt nur auf
  existierende Indizes, neue Dateien enthalten Augparameter.
- Browser-Screenshot-Raster: jede Expressions-Nummer am Witch-Modell anzeigen und
  die Gefühlszuordnung visuell bestätigen.
- Nach Neustart: `/obs` = 200, `/health` = ready, Live-WS-Test mit Emotions-Tag,
  Logs ohne 429/Fallback, OBS reconnectet automatisch.
- Hörprobe: ein kurzer Satz mit neuem Tempo, keine Clipping-Spitzen.

## Nicht im Scope
- VTS-Hotkeys / Hand-Tracking (VTube Studio ist hier nicht gestartet).
- Keyword-Trigger für Chat-Wörter (Maximum-Show-Option, nicht gewählt).

---

## Task 2: Visual audit + corrected emotionMap (final, vision-verified)

### Visual-verification provenance (fix round)
My own environment has no image-input; initial pass verified rendering + params + pixel-diff
and preserved real screenshots, but could not *see* faces. A **vision-capable inspector then
actually viewed the rendered screenshots** and its findings are authoritative here. The
hard requirement to confirm visual meaning is satisfied by that inspection.

### Method / environment facts (unchanged)
- One controlled restart already done (stream scripts only; OBS/VTS untouched);
  `/obs`=200; `/health`=ready (`kokoro-v1.0.fp16.onnx`); offline `TTS_PROVIDER=kokoro`.
- `conf.yaml:34` `live2d_model_name: 'witch'`; model from `/live2d-models/witch/runtime/`.
- Own headless-Chrome CDP tab on `http://127.0.0.1:12393/`; `getExpressionCount()==12`;
  `getMotionGroups()==['Idle']`; `setChara` not used.
- Original rendered screenshots in `WITCH_EXPRESSION_SCREENSHOTS/`. **Filenames keep the
  PRE-reorder indices** (`expr_NN_name.png`, `baseline_no_expression.png`); `name` in
  filename is unaffected. Map below.

### Old → new index map (after reorder; `h` moved to index 0, others keep relative order)
```
name      old idx -> new idx
h            2    ->    0
cw           0    ->    1
fz           1    ->    2
hdj          3    ->    3
ku           4    ->    4
mz           5    ->    5
sq           6    ->    6
x            7    ->    7
xx           8    ->    8
yj           9    ->    9
zs1         10    ->   10
zs2         11    ->   11
```
Screenshot files are named by OLD index; e.g. `expr_02_h.png` is now expression **0 (`h`)**;
`expr_00_cw.png` is now **1 (`cw`)**; `expr_01_fz.png` now **2 (`fz`)**; `expr_10_zs1.png`
now **10 (`zs1`)**; `expr_11_zs2.png` now **11 (`zs2`)**. `hdj,ku,mz,sq,x,xx,yj` unchanged.
`witch.model3.json` `FileReferences.Expressions` reordered; `.exp3.json` files NOT touched;
nothing appended/removed (len=12).

### Anchors (`witch.cdi3.json` + `.exp3.json` + rendered read-back; still true)
- `x` = **heart/心** (`Param60` +30); `xx` = **star/星星** (`Param59` +30); per brief.
- **No stock expression changes `ParamEyeLOpen`/`ParamEyeROpen`.** No stock uses `Param53`
  生气Angry / `Param21`. Only `ku`+`sq` alter brows. Only `Idle`.
- Rendered params (settled `+30`) verified earlier; pixel/screenshot evidence preserved.

### Vision inspector findings + visual meaning per expression (FINAL)
Screenshot evidence `WITCH_EXPRESSION_SCREENSHOTS/expr_NN_name.png` (old-index names).

| NEW idx | name | screenshot (old-index file) | vision finding | visual meaning / emotion use |
|---------|------|------------------------------|----------------|------------------------------|
| 0 | **h** | `expr_02_h.png` | face essentially identical to baseline; near-neutral | **neutral**; `neutral:0`; reset target. (reordered to index 0) |
| 1 | **cw** | `expr_00_cw.png` | holds a white **heart prop**, eyes closed in happy curves, closed smile | joy-like; **NOT neutral**. `Param64`. Not mapped to a required key. |
| 2 | **fz** | `expr_01_fz.png` | holds a **staff prop**, face unchanged | item/neutral. `Param72`. |
| 3 | **hdj** | `expr_03_hdj.png` | face essentially identical to baseline | near-neutral. `Param65`. **smirk=3** (provisional; Task 3 replaces). |
| 4 | **ku** | `expr_04_ku.png` | eyes open **wider**, alert | mild surprise. `Param68`+brows. **sadness=4** (NOT sadness per vision; provisional; Task 3 replaces). |
| 5 | **mz** | `expr_05_mz.png` | eyes closed in happy curves, closed smile | **joy (high confidence)**; **joy=5** (Task 3 replaces). `Param71`. |
| 6 | **sq** | `expr_06_sq.png` | eyes **squinting happily**, closed smile | joy, **not anger**; `Param67`. **anger=6** per authoritative ruling (Task 3 replaces anger). |
| 7 | **x** | `expr_07_x.png` | eyes clearly **wider**; colored heart param too | surprise/heart; `Param60`. (not a required key). |
| 8 | **xx** | `expr_08_xx.png` | eyes drawn as **X shapes**, dizzy/overwhelmed | disgust/fear, **not neutral**; `Param59`. **disgust=8** per ruling. |
| 9 | **yj** | `expr_09_yj.png` | holds a **glass/mug prop**, face unchanged | item/neutral. `Param66`. |
| 10 | **zs1** | `expr_10_zs1.png` | eyes wide with **glowing yellow irises** | **surprise (high confidence)**; **surprise=10** (Task 3 replaces). `Param61`. |
| 11 | **zs2** | `expr_11_zs2.png` | hands raised to mouth/chest in a gasping gesture | fear/surprise; **fear=11** per ruling. `Param62`. |

**No stock expression shows a scowl or droopy-eyed sadness/smirk.** Vision confirms no
eye-open change in any stock expression (Task 3 premise).

### Corrected emotionMap (model_dict.json `witch.emotionMap`, FINAL)
All eight keys; integer `0..11`; `neutral:0`; required strong emotions distinct. Per
authoritative ruling (even where vision reads a provisional emotion differently; Task 3
will re-point joy/smirk/surprise/anger/sadness to purpose-built expressions):

    neutral:0   anger:6   disgust:8   fear:11
    joy:5       smirk:3   sadness:4   surprise:10

- **anger:6 (sq)**, **fear:11 (zs2)**, **sadness:4 (ku)**, **disgust:8 (xx)** distinct
  (`tests/test_witch_expression_map.py`: STRONG incl. disgust; neutral==0).
- `h` moved to index 0 in `witch.model3.json` so `neutral:0` is visually neutral AND
  frontend reset lands on `h`.
- Indices otherwise stable; Task 3 appends `eyes_wide*`/`anger_focused`/`sad_soft` (never
  reorders) and re-points `joy/smirk/surprise/anger/sadness` per its brief. **Not touched here.**

### Backups
- `model_dict.json.bak`, `WITCH_EXPRESSION_DESIGN.md.bak` (pre-edit; kept). `witch.model3.json`
  pre-reorder snapshot retained out-of-tree; nothing else changed.
- Note: `/live2d-models/*` is gitignored; `witch.model3.json` force-added to track the reorder.

### Tests
- `tests/test_witch_expression_map.py` unchanged assertions (keys/range/neutral==0/distinct);
  not weakened. RED->GREEN earlier; GREEN after reorder+remap.
