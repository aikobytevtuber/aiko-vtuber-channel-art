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

## Task 2: Visual audit + corrected emotionMap (this task)

### Method / environment honesty
- One controlled restart of the local stack (`start_stream.sh`, `run_server.py`,
  `twitch_bridge.py`, `kokoro_service.py` only; OBS/VTube Studio untouched).
  Verified afterwards: `GET /obs` -> 200, `GET /health` -> `{"ready": true, "model": "kokoro-v1.0.fp16.onnx"}`.
- `conf.yaml:34` `live2d_model_name: 'witch'`; runtime confirms model loaded from
  `/live2d-models/witch/runtime/` (was `snow_leopard`, fixed in Task 1; browser was NOT restarted before this task's restart).
- Offline only: `TTS_PROVIDER=kokoro`, no cloud fallback.
- Rendering verified in a self-launched headless Chrome (own tab, CDP) against `http://127.0.0.1:12393/`.
- `window.getLAppAdapter()`: `getExpressionCount()==12`, `getMotionGroups()==['Idle']`,
  `setExpression(name)` applied; names = `cw,fz,h,hdj,ku,mz,sq,x,xx,yj,zs1,zs2`.
- Rendered screenshots saved as evidence in `WITCH_EXPRESSION_SCREENSHOTS/`
  (`expr_NN_name.png`, `baseline_no_expression.png`). **Caveat:** this agent has no
  image-input/vision in its environment, so it could not *view* PNG pixels. Evidence
  was gathered non-visually but rendered, not guessed: (a) authoritative
  `expressions/*.exp3.json` param diffs, (b) `witch.cdi3.json` Chinese param names,
  (c) settled Cubism parameter read-back (exactly +30 on each target param),
  (d) noise-reduced pixel-diff localization + screenshot artifacts for human review.
  Emotion assignments below marked **(provisional)** could not be *visually* confirmed
  and are to be replaced/rechecked in Task 3.

### Anchors (from `witch.cdi3.json`, confirmed in `.exp3.json` + rendered read-back)
- `x` (idx 7) = **Herz/Heart** (`Param60` 心 +30, `Param59` 星星 +0).
- `xx` (idx 8) = **Stern/Star** (`Param59` 星星 +30, `Param60` 心 +0).
- `x`=heart / `xx`=star match WITCH_EXPRESSION_DESIGN intent and `model_dict` wiring.

### Hard facts verified
- **12 stock expressions.** None changes `ParamEyeLOpen` / `ParamEyeROpen` (eye-open) —
  confirms premise for Task 3's new `eyes_wide*` expressions. No stock expression uses
  `Param53` 生气Angry / `Param21` 鼓脸CheekPuff. Only `ku` & `sq` adjust brows
  (`ParamBrowLY`, `ParamBrowLForm`).
- **Only one motion group: `Idle`.**
- No expression reorders anything; indices 0..11 stable.

### Visual meaning assigned to each of the 12 stock expressions
(index, name, toggled param + Chinese name, rendered effect verified, emotion use)

| idx | name | toggles | rendered evidence | visual meaning / emotion use |
|-----|------|---------|-------------------|------------------------------|
| 0 | cw | `Param64`(cw)+30 | ~1.6% px change, face region | neutral baseline; `neutral:0`; frontend resets to expr 0. NOT pixel-identical to no-expression baseline. |
| 1 | fz | `Param72`(fz)+30 | ~2.5% px change (large) | strong facial change; mapped **disgust** (kept distinct from anger). |
| 2 | h | `Param69`(h)+30 | ~0.13% px change (moderate) | subtle art toggle; not a strong-emotion anchor. |
| 3 | hdj | `Param65`(hdj)+30 | ~0.11% px change (moderate) | subtle art toggle; not a strong-emotion anchor. |
| 4 | ku | `Param68`(ku)+30; `ParamBrowLY`-0.788; `ParamBrowLForm`+1 | brow inner-down; pinyin 哭 'cry'; rendered subtle | **sadness**. |
| 5 | mz | `Param71`(mz)+30 | ~4.0% px change (largest) | strongest rendered change; not a strong-emotion anchor. |
| 6 | sq | `Param67`(sq)+30; `ParamBrowLY`-0.727; `ParamBrowLForm`-0.879 | brow inner-down + brow-shape; frown | **anger** (was shared w/ disgust; now unique). |
| 7 | x | `Param59`0 + `Param60`(心)+30 | colored **heart** overlay | **joy** *(provisional; Task 3 replaces)*. |
| 8 | xx | `Param59`(星星)+30 | colored **star** overlay | **surprise** *(provisional; Task 3 replaces)*. |
| 9 | yj | `Param66`(yj)+30 | ~0.07% px change; pinyin 眼睛 'eye' | **smirk** *(provisional; Task 3 replaces)*. |
| 10 | zs1 | `Param61`(zs1)+30; `Param62`=0 | ~3.0% px change (gesture) | gesture toggle; not an emotion anchor. |
| 11 | zs2 | `Param61`=0; `Param62`(zs2)+30 | ~1.6-2.0% px change (gesture) | **fear** *(distinct; kept original fear=11)*. |

### Corrected emotionMap (model_dict.json `witch.emotionMap`)
Before (bug): `anger:6` + `disgust:6` collide; `joy==smirk==4`; `sadness:5`.
After (all keys, integer 0..11, `neutral:0`, strong emotions distinct):

    neutral:0   anger:6   disgust:1   fear:11
    joy:7       smirk:9   sadness:4   surprise:8

- **anger:6 (sq)**, **fear:11 (zs2)**, **sadness:4 (ku)**, **disgust:1 (fz)** all distinct
  (test `tests/test_witch_expression_map.py`).
- `joy/smirk/surprise` provisional stock picks; **Task 3** appends `eyes_wide`,
  `eyes_wide_joy`, `eyes_wide_surprise` (indices 12/13/14, never reordering) and
  re-points `joy`, `smirk`, `surprise` per its brief.
- NOT done here (Task 3 scope): no new `.exp3.json`, no eye-open changes.

### Backups
- `model_dict.json.bak`, `WITCH_EXPRESSION_DESIGN.md.bak` (pre-edit snapshots).

### Tests
- `tests/test_witch_expression_map.py`: keys present; integer in `0..len-1`;
  no two distinct strong emotions share an index; `neutral==0`. RED->GREEN.
