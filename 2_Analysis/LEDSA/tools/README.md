# LEDSA-Kettenskripte (Git-Bash)

Ablaufskripte der H2-LEDSA-Auswertung: welches Skript was in welcher Reihenfolge aufruft. Die Methodik steht in
`METHODS.md` (Repo-Wurzel). Die Skripte laufen mit LEDSA v0.13.0 (FireDynamics/LEDSmokeAnalysis, Release-Tag) unter
Git-Bash auf Windows; die Python-Schritte ohne Rohbilder (Profile, Masken-Auswertung, Tabellen, Figuren) laufen auch
direkt mit dem Analyse-Python (siehe README der Repo-Wurzel).

## Umgebung (`env.sh`, wird von allen Skripten eingebunden)

| Variable | Standard | Inhalt |
|---|---|---|
| `LEDSA_EXPORT` | `<BASIS>/ledsa_v0130` | LEDSA-Code, Release-Tag v0.13.0 (`make_ledsa_export.sh`) |
| `H2_IMAGES_ROOT` | – | Bildarchiv: Ordner mit `<Lauf>/3_LEDSA/<Serienordner>/` (Windows-Schreibweise) |
| `IMG_CACHE` | `<BASIS>/ledsa_imgcache` | lokale Bildkopien `<Lauf>/<Serienordner>` (optional) |
| `LEDSA_PY` | `%USERPROFILE%\.conda\envs\ledsa\python.exe` | Python mit LEDSA-Abhängigkeiten (rawpy, exiv2) für die LEDSA-Schritte |
| `HH2_PY` | `<BASIS>/hh2_analysis_venv/Scripts/python.exe` | Analyse-Python (`env/requirements-analysis.txt`) für Profile und Figuren |
| `H2_LEDSA_RUNS` | `2_Analysis/LEDSA/runs` | Arbeitsordner der Läufe (für Tests auf einen anderen Ordner umstellbar) |

`<BASIS>` = `%LOCALAPPDATA%` unter Windows, sonst `$HOME`. Die Python-Skripte, die Rohbilder lesen, finden das
Bildarchiv über `H2_CAMPAIGN_ROOT` (`ledsa_paths.py`: Ordner, dessen Unterordner `1_Measurements/<Lauf>/3_LEDSA/<Serie>/`
die Rohbilder enthält). In den `config.ini` der Arbeitsordner steht der Platzhalter `<H2_IMAGES_ROOT>`; vor einem
LEDSA-Lauf durch den eigenen Pfad ersetzen.

Einmalig: `bash tools/make_ledsa_export.sh <Klon> v0.13.0` (git archive des Tags nach `LEDSA_EXPORT`). Jedes Skript
prüft, dass LEDSA aus dem Export geladen wird (ein im Python-Env fest installiertes, älteres LEDSA würde sonst still
geladen).

## Alles neu rechnen (braucht die Rohbilder)

`regen_ledsa_0130.sh <Lauf> [<Lauf> ...]`: je Lauf alle ausgewerteten Kameras (`ledsa_h2_config.STRIP_WINDOWS`:
`run_cam.sh`, Nachführung für `H2_uvcb_160_075_R1:B1`, `drop` für `H2_b30_220_300_R2:J1`, Leserauschen
`ledsa_h2_noise.py`), dann alle Räume (`STACKS`: `pair_chain.sh` bzw. `single_chain.sh`). Für Parallelbetrieb
mehrfach mit verschiedenen Läufen starten. Danach `regen_all.sh` (ohne Rohbilder, s. u.).

Weitere Ausgaben aus den Rohbildern: Kästen-Strahlen `ledsa_h2_kasten_rays.py read <Lauf> <Kamera>` →
`runs/<Lauf>/<Ordner>/kasten_rays.csv.gz`, danach `ledsa_h2_kasten_rays.py eval` → `inventory/ledsa_kasten_rays*`
(Vergleiche, Widmann-Exponent der Kästen, Figuren); Fernfeld-Sockel in den Referenzbildern
`ledsa_h2_method_sens.py pedestal` → `inventory/ledsa_pedestal_share.csv` (liest die Schritt-3-Auslesen je Bild, die
nicht im Repo liegen).

## Ohne Rohbilder (aus dem Repo)

`regen_all.sh`: alle Profile und Vergleichstabellen (`ledsa_h2_profiles.py` je Eintrag in `STACKS`), LEM-Belag
(`ledsa_h2_fouling.py`), Rot gegen Grün (`ledsa_h2_colour.py`), Gesamttabelle (`ledsa_h2_summary.py` →
`inventory/ledsa_summary.csv`). Kästen-Auswertung aus den vorhandenen Rohauslesen: `ledsa_h2_kasten_rays.py eval`.
Methoden-Gegenproben LEDSA/LEM: `ledsa_h2_method_sens.py ratios` → `inventory/ledsa_method_sensitivity.csv`
(alter LEM-Filter, SNR 3,6/5, U_B 0,1/0,3, ohne Sockelabzug).

Laufzeit: s3 einer Kamera ~5–10 min bei schnellem Bildzugriff, Kästen-Kameras länger; `regen_all.sh` ~10 min.

## Neue Kamera / neuer Lauf

1. Zuordnung in `setup/ledsa_camera_assignment.csv` prüfen, Drift-Survey ansehen (`inventory/drift_survey_summary.csv`).
2. `ledsa_h2_s1scan.py <Lauf> <Kamera>` (LEDSA-Python, `PYTHONPATH=$LEDSA_EXPORT`) → Kontrollbild ansehen, dann in
   `ledsa_h2_config.py`: `PIXEL_PERCENTILE`, `STRIP_WINDOWS`, ggf. `CAM_CHANNEL`/`CAM_ARRAYS`, `EDGE_SKIP`,
   `REF_IMG_INDEX`; Raum in `STACKS` bzw. `SINGLES`.
3. `prep_cam.sh <Lauf> <Kamera> [--track]`: Kopie → `run_cam.sh` (config, s1, edges, s2, coord, s3_fast) →
   [`ledsa_h2_track.py`, nur senkrechte Streifen] → Leserauschen (`ledsa_h2_noise.py`) → Kopie löschen.
   `run_cam.sh` allein liest ohne Kopie direkt aus dem Bildarchiv.
4. Raum-Kette: `pair_chain.sh <Lauf> <Raum> <unten> <oben>` (F2-Paar, Kästen F2K) bzw.
   `single_chain.sh <Lauf> <Raum> <Ordner>` (F1U/F3U). Darin: Inversion `farbg_sum_col_val` + `sum_col_val` in einem
   `-a`-Lauf, Uhrprüfung (`ledsa_h2_clock.py`), Gültigkeitsmarkierung (`ledsa_h2_saturation.py flag`), Profile.
5. Uhrversatz belegt (Kreuzkorrelation im ungesättigten Anstieg oder „Fenster F3 auf“ im Bild) → `CLOCK_OFFSET_S`,
   `ledsa_h2_config.py retime <Lauf> <Kamera>`, Schritt 4 wiederholen.
6. Defekte Rohbilder → `BAD_IMAGES`, `ledsa_h2_config.py drop <Lauf> <Kamera>` (liest danach neu aus), dann Rauschen
   und Schritt 4.
7. `regen_all.sh`.

## Fallen

- Windows-Python schreibt CRLF; in `$(...)` bleibt das CR (`cam_info` entfernt es) → Schleifen über
  Python-Ausgaben besser in Python.
- Ein abgebrochener Hintergrund-Job beendet die Python-Kindprozesse unter Git-Bash nicht zuverlässig → Prozessliste
  mit Befehlszeile prüfen.
- Bildkopien kameraweise anlegen und löschen (eine Serie 2–16 GB).
