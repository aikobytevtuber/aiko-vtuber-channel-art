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
