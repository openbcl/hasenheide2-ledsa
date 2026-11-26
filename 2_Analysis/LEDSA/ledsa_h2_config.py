# -*- coding: utf-8 -*-
r"""LEDSA-Konfiguration fuer eine H2-Kamera eines Laufs erzeugen (config.ini fuer die Schritte -s1/-s2/-s3).

Quellen (alles im Repo): setup/ledsa_camera_assignment.csv (Kamera -> Position/Ordner je Lauf), inventory/
series_summary.csv (erstes/letztes Bild, EXIF-Zeit), 1_Measurements/experiment_metadata.txt (Zuendung), Rohbilder
ueber ledsa_paths (sortierte Ablage im Bildarchiv). LEDSA-Stand: Release v0.13.0 (METHODS.md; bis 2026-11
frueherer LEDSA-Stand, Fork mit Seitenband-Sockel), conda-Env "ledsa" + PYTHONPATH.

Zeitbasis: LEDSA 0.13.0 rechnet Experiment_Time = (Kamerazeit - exif_time_infront_real_time) - start_time (#174,
start_time in ECHTZEIT). start_time = Zuendung, exif_time_infront_real_time = Uhrversatz (Kamera minus Echtzeit). So
haben alle Kameras t = 0 bei der Zuendung (Voraussetzung fuer die gestapelte Auswertung, die die Kameras ueber
Experiment_Time und time_sync_tolerance paart). Der fruehere LEDSA-Stand zog den Versatz nicht ab; start_time stand deshalb
in Kamerazeit (Zuendung + Versatz) - gleiche Experiment_Time. Uhrversatz: CLOCK_OFFSET_S, Feinabgleich nach -s3.
Seit 0.13.0 ausserdem: img_rotation = 0 (Sensorlage; 'auto' wuerde B4 drehen und die Suchbereiche ungueltig machen),
Fernfeld-Sockel farfield_distances = FARFIELD_DISTANCES (Groesse farbg_sum_col_val).

Arbeitsordner: 2_Analysis/LEDSA/runs/<Lauf>/<PosID>_<Kamera>/  (LEDSA schreibt dort analysis/, plots/, Flags).
Aufruf: python ledsa_h2_config.py config <Lauf> <Kamera>   (z. B. config H2_uvcb_160_075_R1 B1) -> config.ini
        python -m ledsa -s1                                 (im Arbeitsordner) -> analysis/led_search_areas.csv
        python ledsa_h2_config.py edges <Lauf> <Kamera>     -> End-LEDs + 3D-Endpunkte in die config.ini
"""
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
from ledsa_paths import ROOT                      # noqa: E402

# Arbeitsordner der Laeufe; H2_LEDSA_RUNS lenkt auf einen anderen Ordner (Probelaeufe neben dem gueltigen Stand)
RUNS = Path(os.environ.get("H2_LEDSA_RUNS", HERE / "runs"))
# Uhrversatz Kamera - Echtzeit [s] je (Lauf, Kamera). Feinabgleich per ledsa_h2_clock.py (Kreuzkorrelation
# Einzelkamera-k(t) vs. LEM), danach "retime". B1 10.08./V1: -1 h laut Inventar, Kreuzkorrelation 2026-10-13 weitere
# -35 s (LEM 1,9/2,3 m -30...-38 s, B1 vs. B4 Schichten 1,4-2,5 m Median -35...-39 s; B4 selbst +1,5 s).
# nhep_220_600_R1 (12.08./V3): B1 und J1 beide ~-20 s bei 2,3 m (B1 -20,8/-20,3, J1 -18,4/-19,9 s, r 0,99-1,00) ->
# gemeinsamer Bezug beim Stellen der Kameras oder Abweichung der Messdaten-Zeitbasis (aus diesen Daten nicht trennbar);
# Bezug der Auswertung = Messdaten-Zeitbasis (LEM), daher beide -20 s.
CLOCK_OFFSET_S = {("H2_uvcb_160_075_R1", "B1"): -3635,
                  ("H2_nhep_220_600_R1", "B1"): -20, ("H2_nhep_220_600_R1", "J1"): -20,
                  # nhep_220_600_R2 (13.08./V1): 2,3 m B1 -32,4/-31,3 s, J1 -23,0/-22,4 s (r 0,995/0,998) -> zueinander
                  # ~9 s versetzt (> 3 s Paarungstoleranz des Stapels)
                  ("H2_nhep_220_600_R2", "B1"): -32, ("H2_nhep_220_600_R2", "J1"): -23,
                  # uvcb_220_300_R2 B4 F3U (11.08./V2): "Fenster F3 auf" laut Protokoll 1831 s, in den B4-Bildern (Blick auf
                  # Fenster F3) Fensterbereich bei 1843 s dunkler (Person davor), ab 1848 s heller -> Uhr ~12-17 s vor;
                  # Kreuzkorrelation gegen LEM_6/5 +17,6 / +29,8 s (r 0,9995 / 0,9993 gegen 0,995 / 0,986 bei 0) -> +15 s
                  ("H2_uvcb_220_300_R2", "B4"): 15,
                  # uvcb_160_075_R1 J1 F3U (10.08./V1): "Fenster F3 auf" laut Protokoll 2008 s, in den J1-Bildern 2036-2041 s;
                  # Kreuzkorrelation +29,9 / +51,6 s (1,9 / 2,3 m, r 0,997 / 0,998 gegen 0,980 / 0,945 bei 0) -> +30 s
                  ("H2_uvcb_160_075_R1", "J1"): 30,
                  # nhep_220_300_R1 B4 F3U (11.08./V4): Serie reicht bis ~1678 s, also ~150 s ueber "Fenster F3 auf"
                  # (1527 s, Metadaten 16:42:27) hinaus (bis 2026-11-20 stand hier faelschlich "endet vor der Lueftung");
                  # ein Fensterereignis in den Bildern ist nicht ausgewertet. Versatz stattdessen wie uvcb_220_300_R2 B4:
                  # gleiche Kamera, gleicher Tag, gleiches Hoehenmuster (+17,4 / +27,6 gegen +17,6 / +29,8 s) -> +15 s
                  ("H2_nhep_220_300_R1", "B4"): 15,
                  # b30_220_600_R2 B4 F3U (13.08./V3): drei LEM-Hoehen uebereinstimmend -79,9 / -84,7 / -78,4 s (1,5 / 1,9 /
                  # 2,3 m, r 0,980-0,982 gegen 0,944-0,952 bei 0); Fensterereignis nicht nutzbar (Fensterbereich verraucht).
                  # Restversatz nach -80 s laut clock_offset_F3.csv (frueherer LEDSA-Stand und 0.13.0 gleich): +0,8 / +0,2 / +6,8 s
                  # -> gesamt -79,2 / -79,8 / -73,2 s; die Werte oben stammen aus einem frueheren Stand (Pruefung 2026-11-20)
                  ("H2_b30_220_600_R2", "B4"): -80,
                  # F1U (Brandraum) bleibt auf 0 s (Festlegung 2026-10-15): die Kreuzkorrelation mit der einzigen LEM
                  # (LEM_1 F1 2,3 m) streut je Lauf -64...+19 s (J2 uvcb_160 -9, uvcb_220_R1 -39, uvcb_220_R2 -0,4,
                  # nhep_300_R1 -64; b30 gesaettigt), kein unabhaengiger Beleg (Zuendung im Bild nicht erkennbar, Serien
                  # enden vor dem Putzen der LEM), ab 12.08. 14:20 keine LEM in F1 -> F1-Zeitreihen: Uhr unbestimmt (bis ~60 s)
                  }
# Fernfeld-Sockel (LEDSA 0.13.0, Vorschlag der LEDSA-README; Festlegung 2026-11-11): Baender 150-300 px quer zum Streifen
# H2_LEDSA_FARFIELD (z. B. "25 60") ueberschreibt das fuer Probelaeufe (Test 2026-11-16: Baender wie sidebg)
FARFIELD_DISTANCES = os.environ.get("H2_LEDSA_FARFIELD", "150 300")
# Suchradius [px]: LED-Abstand 16,7 mm bei ~4,5 m -> B1/R50 18 mm ~18 px, B4/D610 60 mm ~37 px
SEARCH_RADIUS_PX = {"B1": 8, "B4": 12, "J1": 8,           # J1/R7 F2U: LED-Abstand 20 px (18-22), uvcb_220_300_R2
                    "B2": 10, "B3": 10}                    # Kasten-Kameras, roter LED-2.2-Streifen: Abstand 24 px
# Schwellen-Perzentil der LED-Suche (-s1, LEDSA-Standard 99,875) je (Lauf, Kamera), wenn der Standard Lichthoefe/
# Nebenpunkte mitnimmt: B1 uvcb_220_300_R2 bei 99,875 (Schwelle 185) 1098 Fundstellen statt 294 (Lichthof, Geisterspalte
# ~9 px neben dem schraegen Streifen, LED 2.2 blau); 99,98 (Schwelle 709) -> genau 150 + 144 (geprueft 99,875-99,98)
# J1 uvcb_220_300_R2: 99,875 -> 1159 Fundstellen; ab 99,97 je Streifen genau 150/144, 99,985 auch ohne 4 Fremdpunkte (294)
# Ab nhep_220_600_R1 per ledsa_h2_s1scan.py bestimmt (kleinstes Perzentil mit genau 150 + 144 und ohne Fremdpunkte)
PIXEL_PERCENTILE = {("H2_uvcb_220_300_R2", "B1"): 99.98, ("H2_uvcb_220_300_R2", "J1"): 99.985,
                    ("H2_nhep_220_600_R1", "B1"): 99.99, ("H2_nhep_220_600_R1", "J1"): 99.99,
                    ("H2_b30_220_300_R3", "B1"): 99.985, ("H2_b30_220_300_R3", "J1"): 99.99,
                    ("H2_nhep_220_600_R2", "B1"): 99.98, ("H2_nhep_220_600_R2", "J1"): 99.98,
                    # nhep_220_300_R1: sonniges Fenster, auch bei 99,99 noch 11 (B1) / 2 (J1) Fremdpunkte im Fenster,
                    # ausserhalb der Streifenfenster
                    ("H2_nhep_220_300_R1", "B1"): 99.99, ("H2_nhep_220_300_R1", "J1"): 99.99,
                    # Kasten B3 b30_220_300_R3, Rotkanal: roter Streifen bei 99,95-99,993 stabil 150 LEDs; uebrige
                    # Gruppen (LED 2.1 gruen und LED 2.2 gruen/blau, ins Rot uebersprechend) ausserhalb des Fensters
                    ("H2_b30_220_300_R3", "B3"): 99.99, ("H2_b30_220_300_R3", "B2"): 99.99,
                    # Kaesten R1/R2: roter Streifen ab 99,95 stabil 150 LEDs (R2 B3 bei 99,875: 270, Lichthof)
                    ("H2_b30_220_300_R1", "B2"): 99.99, ("H2_b30_220_300_R1", "B3"): 99.99,
                    ("H2_b30_220_300_R2", "B2"): 99.99, ("H2_b30_220_300_R2", "B3"): 99.99,
                    ("H2_uvcb_220_300_R2", "B2"): 99.99, ("H2_uvcb_220_300_R2", "B3"): 99.99,
                    ("H2_nhep_220_600_R1", "B2"): 99.99, ("H2_nhep_220_600_R1", "B3"): 99.99,
                    # F2-Paar b30_220_300_R2 (12.08./V2), J1 mit Referenzbild 31 (REF_IMG_INDEX)
                    ("H2_b30_220_300_R2", "B1"): 99.985, ("H2_b30_220_300_R2", "J1"): 99.985,
                    # Einzelkameras uvcb_220_300_R2: J2 F1U ab 99,97 stabil 150, B4 F3U ab 99,98 stabil 144
                    ("H2_uvcb_220_300_R2", "J2"): 99.98, ("H2_uvcb_220_300_R2", "B4"): 99.98,
                    # uebrige Einzelkameras: 99,98, wo der Streifen ab dort stabil ist; 99,99, wo bei 99,98 noch Fremdgruppen
                    ("H2_uvcb_160_075_R1", "J2"): 99.98, ("H2_uvcb_160_075_R1", "J1"): 99.99,
                    ("H2_uvcb_220_300_R1", "J2"): 99.98, ("H2_uvcb_220_300_R1", "J1"): 99.99,
                    ("H2_b30_220_300_R1", "J2"): 99.99, ("H2_nhep_220_300_R1", "J2"): 99.98,
                    ("H2_nhep_220_300_R1", "B4"): 99.98, ("H2_b30_220_300_R2", "B4"): 99.98,
                    ("H2_b30_220_600_R1", "B4"): 99.98, ("H2_nhep_220_300_R2", "B4"): 99.98,
                    ("H2_nhep_220_600_R1", "B4"): 99.98, ("H2_nhep_220_600_R2", "B4"): 99.98,
                    ("H2_b30_220_600_R2", "B4"): 99.98}
# Kanal fuer die LED-Suche: nur die gruenen LED-2.1-Streifen sind in beiden F2-Paar-Kameras vollstaendig im Bild
FIND_CHANNEL = 1
NUM_ARRAYS = 2
# Abweichungen je (Lauf, Kamera): Kasten-Kameras F2LL/F2LU auf den ROTEN LED-2.2-Streifen (Rotkanal, ein Streifen;
# Gruen und Blau von LED 2.2 liegen ~3,5 cm nebeneinander und verschmelzen im Bild). Anlass: B30 im F2-Paar gesaettigt.
_BOXES = [("H2_b30_220_300_R3", "B3"), ("H2_b30_220_300_R3", "B2"), ("H2_b30_220_300_R1", "B2"),
          ("H2_b30_220_300_R1", "B3"), ("H2_b30_220_300_R2", "B2"), ("H2_b30_220_300_R2", "B3"),
          ("H2_uvcb_220_300_R2", "B2"), ("H2_uvcb_220_300_R2", "B3"), ("H2_nhep_220_600_R1", "B2"),
          ("H2_nhep_220_600_R1", "B3")]
CAM_CHANNEL = {k: 0 for k in _BOXES}
CAM_ARRAYS = {k: 1 for k in _BOXES}
# Einzelkameras F1U/F3U: ein Streifen (Gruenkanal)
SINGLES = {  # (Lauf, Raum) -> Kamera; Einzelkamera-Raeume F1U (LED 1) / F3U (LED 3 gruen)
    ("H2_uvcb_220_300_R2", "F1"): "J2", ("H2_uvcb_220_300_R2", "F3"): "B4",
    ("H2_uvcb_160_075_R1", "F1"): "J2", ("H2_uvcb_160_075_R1", "F3"): "J1",
    ("H2_uvcb_220_300_R1", "F1"): "J2", ("H2_uvcb_220_300_R1", "F3"): "J1",
    ("H2_b30_220_300_R1", "F1"): "J2", ("H2_nhep_220_300_R1", "F1"): "J2", ("H2_nhep_220_300_R1", "F3"): "B4",
    ("H2_b30_220_300_R2", "F1"): "B4", ("H2_b30_220_600_R1", "F1"): "B4", ("H2_nhep_220_300_R2", "F1"): "B4",
    ("H2_nhep_220_600_R1", "F1"): "B4", ("H2_nhep_220_600_R2", "F1"): "B4", ("H2_b30_220_600_R2", "F3"): "B4"}
CAM_ARRAYS.update({(run, cam): 1 for (run, _), cam in SINGLES.items()})


def cam_channel(run, cam):
    return CAM_CHANNEL.get((run, cam), FIND_CHANNEL)


def stack_channel(run, room):
    ch = {cam_channel(run, c) for c in STACKS[(run, room)]}
    if len(ch) != 1:
        raise SystemExit(f"[--] Kameras des Stapels {run} {room} in verschiedenen Kanaelen: {ch}")
    return ch.pop()


def stack_dirs(run, room):
    """Arbeitsordner der Stapel-Kameras (untere, obere) laut STACKS und Kamera-Zuordnung; Einzelkamera-Raeume (F1U,
    F3U) haben genau einen Eintrag."""
    a = pd.read_csv(HERE / "setup" / "ledsa_camera_assignment.csv", comment="#")
    return [RUNS / run / f"{a[(a.run == run) & (a.cam == c)].iloc[0].position_id}_{c}" for c in STACKS[(run, room)]]


def build(run, cam):
    from ledsa.core.ConfigData import ConfigData
    a = pd.read_csv(HERE / "setup" / "ledsa_camera_assignment.csv", comment="#")
    r = a[(a.run == run) & (a.cam == cam)].iloc[0]
    s = pd.read_csv(HERE / "inventory" / "series_summary.csv")
    sr = s[(s.run == run) & (s.cam == cam)].iloc[0]
    meta = pd.read_csv(REPO / "1_Measurements" / "experiment_metadata.txt", sep=";").set_index("ID").loc[run]
    ign = pd.to_datetime(f"{meta.Date} {meta.Start_time}")
    off = CLOCK_OFFSET_S.get((run, cam), 0)
    start_cam = ign + pd.Timedelta(seconds=off)                 # nur fuer die Konsole: Zuendung in Kamerazeit
    img_dir = ROOT / Path(r.folder_w)
    cache = os.environ.get("LEDSA_IMG_CACHE")       # lokale Kopie <cache>/<Lauf>/<Ordnername> (EXIF-Lesen ueber das
    if cache:                                        # Netz ist mit exiv2 sehr langsam, ~0,8 MB/s; Kopie per robocopy)
        img_dir = Path(cache) / run / Path(r.folder_w).name
    m0 = re.match(r"^(.*?)(\d+)(\.\w+)$", sr.file_first)
    m1 = re.match(r"^(.*?)(\d+)(\.\w+)$", sr.file_last)
    name_string = f"{m0.group(1)}{{:0{len(m0.group(2))}d}}{m0.group(3)}"     # z. B. DSC_{:04d}.CR3 (fuehrende Nullen)
    first, last = int(m0.group(2)), int(m1.group(2))
    work = RUNS / run / f"{r.position_id}_{cam}"
    work.mkdir(parents=True, exist_ok=True)
    cwd = os.getcwd()
    os.chdir(work)
    try:
        cfg = ConfigData(load_config_file=False, img_directory=str(img_dir) + os.sep, img_name_string=name_string,
                         num_img_overflow=9999, first_img_experiment_id=first, last_img_experiment_id=last,
                         num_cores=8, date=ign.strftime("%d.%m.%Y"), start_time=ign.strftime("%H:%M:%S"),
                         time_diff_to_image_time=off, img_rotation=0, farfield_distances=FARFIELD_DISTANCES,
                         ref_img_id=first + REF_IMG_INDEX.get((run, cam), 9),
                         search_area_radius=SEARCH_RADIUS_PX.get(cam, 10), channel=cam_channel(run, cam),
                         pixel_value_percentile=PIXEL_PERCENTILE.get((run, cam), 99.875),
                         max_num_leds=1300, num_arrays=CAM_ARRAYS.get((run, cam), NUM_ARRAYS), first_img_analysis_id=first,
                         last_img_analysis_id=last)
        cfg.save()
    finally:
        os.chdir(cwd)
    print(f"[ok] {work / 'config.ini'}\n     Bilder {img_dir}\n     {name_string} {first}-{last}, Zuendung {ign:%H:%M:%S} "
          f"(Kamerauhr {start_cam:%H:%M:%S}, Versatz {off} s), Referenzbild {first + REF_IMG_INDEX.get((run, cam), 9)}")
    return work


# Bildfenster je Streifen fuer die End-LEDs (nach -s1 aus dem Kontrollbild abgelesen): (Streifen-Schluessel, Zeile von,
# Zeile bis, Spalte von, Spalte bis, Richtung). Richtung "row": obere LED = kleinste Bildzeile (Kamera aufrecht).
STRIP_WINDOWS = {
    ("H2_uvcb_160_075_R1", "B1"): [(("LED2.1", "gruen", "gerade"), 300, 3600, 2520, 2640, "row"),
                                   (("LED2.1", "gruen", "schraeg"), 300, 3600, 2680, 2790, "row")],
    # B4 um 90 Grad gedreht montiert: Streifen im RAW waagerecht; rechts enden beide Streifen gleich (= oben, 2,53 m),
    # links reicht der gerade Streifen weiter (unten 0,045 statt 0,145 m) -> oben = groesste Spalte ("colmax")
    ("H2_uvcb_160_075_R1", "B4"): [(("LED2.1", "gruen", "gerade"), 1500, 1700, 300, 5750, "colmax"),
                                   (("LED2.1", "gruen", "schraeg"), 1780, 2020, 450, 5750, "colmax")],
    # B1 am 11.08. neu ausgerichtet (Streifen 2600 statt 3000 px lang): gerade = 150 LEDs (Spalte ~2720-2770),
    # schraeg = 144 LEDs (~2860-2895); Streifen bei ~2410 = LED 2.2 blau (im Gruenkanal sichtbar, nicht ausgewertet)
    ("H2_uvcb_220_300_R2", "B1"): [(("LED2.1", "gruen", "gerade"), 300, 3600, 2690, 2800, "row"),
                                   (("LED2.1", "gruen", "schraeg"), 300, 3600, 2840, 2950, "row")],
    # J1 (R7) aufrecht, Streifen durch Verzeichnung gekruemmt: gerade = 150 LEDs (Spalte ~3425-3455, Zeilen 906-3931),
    # schraeg = 144 LEDs (~3585-3630, Zeilen 920-3826)
    ("H2_uvcb_220_300_R2", "J1"): [(("LED2.1", "gruen", "gerade"), 800, 4100, 3380, 3500, "row"),
                                   (("LED2.1", "gruen", "schraeg"), 800, 4100, 3550, 3680, "row")],
    # B1 12.08. (ledsa_h2_s1scan.py): gegenueber 11.08. ~300 px tiefer, Abstand 17 px
    ("H2_nhep_220_600_R1", "B1"): [(("LED2.1", "gruen", "gerade"), 920, 3568, 2714, 2819, "row"),
                                   (("LED2.1", "gruen", "schraeg"), 933, 3470, 2858, 2955, "row")],
    # J1 12.08. (ledsa_h2_s1scan.py): neu ausgerichtet gegenueber 11.08., Abstand 21 px
    ("H2_nhep_220_600_R1", "J1"): [(("LED2.1", "gruen", "gerade"), 351, 3468, 3915, 4050, "row"),
                                   (("LED2.1", "gruen", "schraeg"), 368, 3372, 4071, 4229, "row")],
    # B1 13.08. (ledsa_h2_s1scan.py): Abstand 17-18 px
    ("H2_b30_220_300_R3", "B1"): [(("LED2.1", "gruen", "gerade"), 644, 3296, 3133, 3255, "row"),
                                  (("LED2.1", "gruen", "schraeg"), 655, 3200, 3274, 3390, "row")],
    # J1 13.08. (ledsa_h2_s1scan.py): Abstand 21 px
    ("H2_b30_220_300_R3", "J1"): [(("LED2.1", "gruen", "gerade"), 418, 3535, 3751, 3837, "row"),
                                  (("LED2.1", "gruen", "schraeg"), 434, 3436, 3913, 4015, "row")],
    # B1 13.08./V1 (ledsa_h2_s1scan.py)
    ("H2_nhep_220_600_R2", "B1"): [(("LED2.1", "gruen", "gerade"), 642, 3295, 3227, 3354, "row"),
                                   (("LED2.1", "gruen", "schraeg"), 652, 3198, 3369, 3489, "row")],
    # J1 13.08./V1 (ledsa_h2_s1scan.py)
    ("H2_nhep_220_600_R2", "J1"): [(("LED2.1", "gruen", "gerade"), 387, 3504, 3764, 3841, "row"),
                                   (("LED2.1", "gruen", "schraeg"), 402, 3405, 3934, 4017, "row")],
    # nhep_220_300_R1 11.08./V4 (ledsa_h2_s1scan.py)
    ("H2_nhep_220_300_R1", "B1"): [(("LED2.1", "gruen", "gerade"), 558, 3206, 2769, 2879, "row"),
                                   (("LED2.1", "gruen", "schraeg"), 569, 3106, 2912, 3013, "row")],
    ("H2_nhep_220_300_R1", "J1"): [(("LED2.1", "gruen", "gerade"), 871, 3957, 3317, 3406, "row"),
                                   (("LED2.1", "gruen", "schraeg"), 886, 3853, 3482, 3581, "row")],
    # Kasten B3 (F2LL) b30_220_300_R3: roter LED-2.2-Streifen, 150 LEDs, Spalte 2606-2618, Zeile 308-3828
    ("H2_b30_220_300_R3", "B3"): [(("LED2.2", "rot", "schraeg"), 278, 3858, 2576, 2648, "row")],
    # Kasten B2 (F2LU) b30_220_300_R3: roter LED-2.2-Streifen, 150 LEDs, Spalte 2436-2456, Zeile 312-3860
    ("H2_b30_220_300_R3", "B2"): [(("LED2.2", "rot", "schraeg"), 282, 3890, 2406, 2486, "row")],
    # Kaesten b30_220_300_R1/R2 (11./12.08.: B2 = F2LL, B3 = F2LU), ledsa_h2_s1scan.py im Rotkanal; roter Streifen =
    # Gruppe mit Rot/Gruen 1,33-1,46 der Box-Summen je Kanalpixel (uebrige Gruppen 0,04-0,05; R3 zum Abgleich 1,41/1,51)
    ("H2_b30_220_300_R1", "B2"): [(("LED2.2", "rot", "schraeg"), 246, 3828, 2522, 2596, "row")],
    ("H2_b30_220_300_R1", "B3"): [(("LED2.2", "rot", "schraeg"), 266, 3808, 2512, 2640, "row")],
    ("H2_b30_220_300_R2", "B2"): [(("LED2.2", "rot", "schraeg"), 246, 3822, 2602, 2674, "row")],
    ("H2_b30_220_300_R2", "B3"): [(("LED2.2", "rot", "schraeg"), 254, 3790, 2532, 2630, "row")],
    # F2-Paar b30_220_300_R2 12.08./V2 (ledsa_h2_s1scan.py; J1 auf Bild 31, Bild 10 teilverdeckt)
    ("H2_b30_220_300_R2", "B1"): [(("LED2.1", "gruen", "gerade"), 916, 3564, 2837, 2949, "row"),
                                  (("LED2.1", "gruen", "schraeg"), 928, 3465, 2979, 3084, "row")],
    ("H2_b30_220_300_R2", "J1"): [(("LED2.1", "gruen", "gerade"), 299, 3414, 3847, 3968, "row"),
                                  (("LED2.1", "gruen", "schraeg"), 316, 3318, 4001, 4147, "row")],
    # Einzelkameras F1U/F3U (2026-10-15, ledsa_h2_s1scan.py): F1 nur LED 1 gruen; F3 LED 3 gruen (der rote Streifen
    # 2,4 cm daneben erscheint im Gruenkanal erst unter 99,97 %). B4 F3U im Hochformat (EXIF-Orientierung 8: Spalte 0 =
    # unten) -> Streifen waagerecht, oben = groesste Spalte ("colmax")
    ("H2_uvcb_220_300_R2", "J2"): [(("LED1", "gruen", "gerade"), 903, 4253, 3095, 3166, "row")],
    ("H2_uvcb_220_300_R2", "B4"): [(("LED3", "gruen", "gerade"), 2353, 2594, 576, 5693, "colmax")],
    # uebrige Einzelkameras (2026-10-15, ledsa_h2_s1scan.py, Gruppe +- 30 px; J1/J2 aufrecht, B4 Hochformat Orientierung 8)
    ("H2_uvcb_160_075_R1", "J2"): [(("LED1", "gruen", "gerade"), 815, 4111, 3172, 3275, "row")],
    ("H2_uvcb_160_075_R1", "J1"): [(("LED3", "gruen", "gerade"), 1041, 4042, 3989, 4093, "row")],
    ("H2_uvcb_220_300_R1", "J2"): [(("LED1", "gruen", "gerade"), 704, 4000, 3265, 3441, "row")],
    ("H2_uvcb_220_300_R1", "J1"): [(("LED3", "gruen", "gerade"), 957, 3955, 3941, 4016, "row")],
    ("H2_b30_220_300_R1", "J2"): [(("LED1", "gruen", "gerade"), 898, 4247, 3114, 3184, "row")],
    ("H2_nhep_220_300_R1", "J2"): [(("LED1", "gruen", "gerade"), 915, 4052, 3246, 3313, "row")],
    ("H2_nhep_220_300_R1", "B4"): [(("LED3", "gruen", "gerade"), 2121, 2213, 713, 5830, "colmax")],
    ("H2_b30_220_300_R2", "B4"): [(("LED1", "gruen", "gerade"), 1940, 2046, 611, 5509, "colmax")],
    ("H2_b30_220_600_R1", "B4"): [(("LED1", "gruen", "gerade"), 1821, 1928, 413, 5536, "colmax")],
    ("H2_nhep_220_300_R2", "B4"): [(("LED1", "gruen", "gerade"), 1933, 2039, 1044, 5508, "colmax")],
    ("H2_nhep_220_600_R1", "B4"): [(("LED1", "gruen", "gerade"), 1826, 1933, 412, 5535, "colmax")],
    ("H2_nhep_220_600_R2", "B4"): [(("LED1", "gruen", "gerade"), 1928, 2030, 452, 5541, "colmax")],
    ("H2_b30_220_600_R2", "B4"): [(("LED3", "gruen", "gerade"), 2044, 2120, 569, 5682, "colmax")],
    # Kaesten uvcb_220_300_R2 (11.08./V2) und nhep_220_600_R1 (12.08./V3), roter Streifen Rot/Gruen 1,36-1,53
    ("H2_uvcb_220_300_R2", "B2"): [(("LED2.2", "rot", "schraeg"), 224, 3778, 2534, 2608, "row")],
    ("H2_uvcb_220_300_R2", "B3"): [(("LED2.2", "rot", "schraeg"), 288, 3826, 2516, 2650, "row")],
    ("H2_nhep_220_600_R1", "B2"): [(("LED2.2", "rot", "schraeg"), 256, 3832, 2598, 2670, "row")],
    ("H2_nhep_220_600_R1", "B3"): [(("LED2.2", "rot", "schraeg"), 258, 3790, 2578, 2672, "row")],
}
# Nicht gefundene End-LEDs: (Lauf, Kamera, Streifen) -> (oben, unten, LEDs im Streifen); set_edges legt den Endpunkt
# um so viele LED-Abstaende nach innen. set_edges bricht ab, wenn gefundene LEDs + Ausschluss die Streifenlaenge
# uebersteigen (dann ist der Eintrag veraltet). Entfernt 2026-11-20: uvcb_220_300_R2 B2 (0, 1, 150) -- mit dem frueheren
# LEDSA-Stand fand Schritt 1 die unterste rote LED (Zeile ~3771) nicht (heller Fleck verbrauchte alle Fundstellen, 149 LEDs);
# LEDSA 0.13.0 findet alle 150 (Zeile 3770), der Ausschluss hatte die Hoehen um bis zu ~15 mm gestaucht (Pruefung 2026-11-20).
EDGE_SKIP = {# F1U: unteres Ende von LED 1 verdeckt (nhep_300_R1 J2: Hocker vor dem Streifen; B4 12./13.08.: Brandaufbau),
             # oberes Ende an der Deckenkante sichtbar; unten = 150 - (gefundene LEDs + Luecken im Streifen) (2026-10-15)
             ("H2_nhep_220_300_R1", "J2", ("LED1", "gruen", "gerade")): (0, 9, 150),
             ("H2_b30_220_300_R2", "B4", ("LED1", "gruen", "gerade")): (0, 20, 150),     # 129 + 1 Luecke
             ("H2_b30_220_600_R1", "B4", ("LED1", "gruen", "gerade")): (0, 14, 150),     # 136
             ("H2_nhep_220_300_R2", "B4", ("LED1", "gruen", "gerade")): (0, 32, 150),    # 118
             ("H2_nhep_220_600_R1", "B4", ("LED1", "gruen", "gerade")): (0, 14, 150),    # 135 + 1 Luecke
             ("H2_nhep_220_600_R2", "B4", ("LED1", "gruen", "gerade")): (0, 15, 150)}    # 135


def set_edges(run, cam):
    """End-LEDs je Streifen aus analysis/led_search_areas.csv (Schritt 1) bestimmen und mit den 3D-Endpunkten aus
    setup/ledsa_led_strips.csv in die config.ini schreiben (led_array_edge_indices/_coordinates)."""
    a = pd.read_csv(HERE / "setup" / "ledsa_camera_assignment.csv", comment="#")
    r = a[(a.run == run) & (a.cam == cam)].iloc[0]
    work = RUNS / run / f"{r.position_id}_{cam}"
    sa = pd.read_csv(work / "analysis" / "led_search_areas.csv", comment="#", header=None, names=["id", "row", "col"])
    led = pd.read_csv(HERE / "setup" / "ledsa_led_strips.csv", comment="#")
    idx, coords = [], []
    for key, r0, r1, c0, c1, how in STRIP_WINDOWS[(run, cam)]:
        s = sa[(sa.row >= r0) & (sa.row <= r1) & (sa.col >= c0) & (sa.col <= c1)]
        top, bot = {"row": (s.loc[s.row.idxmin()], s.loc[s.row.idxmax()]),
                    "colmax": (s.loc[s.col.idxmax()], s.loc[s.col.idxmin()])}[how]
        q = led[(led.led_id == key[0]) & (led.colour == key[1]) & (led.mounting == key[2])].iloc[0]
        idx.append(f"{int(top.id)} {int(bot.id)}")
        p_top = np.array([q.x_top_m, q.y_top_m, q.z_top_m], float)
        p_bot = np.array([q.x_bottom_m, q.y_bottom_m, q.z_bottom_m], float)
        s_top, s_bot, n_led = EDGE_SKIP.get((run, cam, key), (0, 0, None))
        if (s_top or s_bot) and len(s) + s_top + s_bot > n_led:
            raise SystemExit(f"[--] {run} {cam} {'/'.join(key)}: {len(s)} LEDs gefunden + Ausschluss {s_top}/{s_bot} > "
                             f"{n_led} LEDs im Streifen -> EDGE_SKIP-Eintrag veraltet")
        if s_top or s_bot:                      # End-LED nicht gefunden: Endpunkt um s LED-Abstaende nach innen
            p_top, p_bot = (p_top + s_top / (n_led - 1) * (p_bot - p_top),
                            p_bot + s_bot / (n_led - 1) * (p_top - p_bot))
            print(f"  {'/'.join(key)}: Endpunkte um {s_top} (oben) / {s_bot} (unten) LED nach innen (n = {n_led})")
        coords.append(" ".join(f"{v:.4f}" for v in (*p_top, *p_bot)) if (s_top or s_bot) else
                      f"{q.x_top_m} {q.y_top_m} {q.z_top_m} {q.x_bottom_m} {q.y_bottom_m} {q.z_bottom_m}")
        print(f"  {'/'.join(key):24s} {len(s):4d} LEDs im Fenster, oben ID {int(top.id)} (Zeile {top.row}), "
              f"unten ID {int(bot.id)} (Zeile {bot.row})")
    txt = (work / "config.ini").read_text(encoding="utf-8")
    txt = re.sub(r"(led_array_edge_indices = ).*", lambda m: m.group(1) + "\n" + "".join(f"\t    {v}\n" for v in idx).rstrip("\n"), txt)
    txt = re.sub(r"(led_array_edge_coordinates = ).*", lambda m: m.group(1) + "\n" + "".join(f"\t    {v}\n" for v in coords).rstrip("\n"), txt)
    (work / "config.ini").write_text(txt, encoding="utf-8")
    print(f"[ok] Endpunkte in {work / 'config.ini'}")


# Inversion wie H1 (Kristian Boerger, config_stacked.ini) und LEDSA-Paper: linear, lambda 0,5, 25 Schichten,
# sum_col_val, 10 Referenzbilder vor der Zuendung, time_sync_tolerance 3 s. Domaene 0 bis LED-Oberkante (H1: 2,5 m =
# LED-Oberkante; H2: 2,53 m). Nur Kanal 1 (gruen), weil die ausgewerteten LED-2.1-Streifen gruen leuchten.
# Seit LEDSA 0.13.0: Hauptgroesse farbg_sum_col_val (Fernfeld-Sockel, Festlegung 2026-11-11), sum_col_val zum Vergleich; LEDSA
# rechnet beide in einem Lauf nach extinction_coefficients/linear/<Groesse>/.
REF_MAIN = "farbg_sum_col_val"
# Gueltigkeitsmaske (eine Quelle fuer ledsa_h2_saturation und ledsa_h2_profiles, seit 2026-11-20): Strahl ungueltig bei
# farbg < SAT_SNR_MIN x sigma_Kamera, Schicht ungueltig bei Weglaengen-Anteil > SAT_W_MAX_MAIN (seit 2026-11-19: 0,5);
# Rohauslese sum_col_val: Schwelle SAT_THRESH, Anteil > SAT_W_MAX; Kameras ohne optisches Schwarz: U_B SAT_U_B.
SAT_SNR_MIN, SAT_W_MAX_MAIN, SAT_THRESH, SAT_W_MAX, SAT_U_B = 3.0, 0.5, 0.10, 0.5, 0.2
# Sockel-Zone (Festlegung 2026-11-25): LEDs, deren Fernfeld-Sockel von Bild zu Bild stark springt (Sprung >
# SAT_PED_JIT x Median der Leiste; Ursache: eine Bandseite mit wenigen Pixeln, wenn die zweite Leiste derselben Kamera
# < 150 px daneben liegt, LEDSA-Glaettung ueber +-9 LEDs, Minimum der Seiten), sind ungueltig, wenn farbg <
# SAT_PED_SNR x Sprung (Bias des Minimums ~0,5 x Sprung -> <= 5 % in T); dann im Einzelkamera-Profil alle Schichten ab
# SAT_PED_MARGIN m vor diesen LEDs bis zum Leistenende auf der von der Kamera abgewandten Seite gesperrt (die
# Inversion gleicht die zu kleine optische Dicke dort aus).
SAT_PED_JIT, SAT_PED_SNR, SAT_PED_MARGIN = 3.0, 10.0, 0.2
# Test Messgrenze (2026-11-25, nur Probelauf, nicht massgeblich): H2_LEDSA_TAU_MAX (z. B. "5.5") sperrt zusaetzlich
# Strahlen mit gemessener optischer Dicke -ln(farbg/farbg0) > Wert (Hauptgroesse, alle Schwellen); ohne Variable aus.
# Anlass METHODS.md "Messgrenze statt k-Grenze": LEDSA/LEM faellt ab tau ~ 5,5-6 (diagnose_messgrenze/). Ergebnis des
# Testlaufs (5,0 / 5,5): verworfen, sperrt auch gueltige b30-Daten (METHODS.md "Test tau-Maske verworfen").
SAT_TAU_MAX = float(os.environ["H2_LEDSA_TAU_MAX"]) if os.environ.get("H2_LEDSA_TAU_MAX") else None
INVERSION = dict(solver="linear", lambda_reg=0.5, num_layers=25, domain_bounds="0.0 2.53",
                 reference_property=f"{REF_MAIN} sum_col_val",
                 num_ref_images=10, camera_channels="1", time_sync_tolerance=3)
STACKS = {("H2_uvcb_160_075_R1", "F2"): ["B1", "B4"],     # untere, obere Kamera
          ("H2_uvcb_220_300_R2", "F2"): ["B1", "J1"],
          ("H2_nhep_220_600_R1", "F2"): ["B1", "J1"],
          ("H2_b30_220_300_R3", "F2"): ["B1", "J1"],
          ("H2_nhep_220_600_R2", "F2"): ["B1", "J1"],
          ("H2_nhep_220_300_R1", "F2"): ["B1", "J1"],
          ("H2_b30_220_300_R2", "F2"): ["B1", "J1"],
          # Kasten-Stapel F2K (13.08.: B3 = F2LL unten z 1,11 m, B2 = F2LU oben z 1,76 m), roter LED-2.2-Streifen
          ("H2_b30_220_300_R3", "F2K"): ["B3", "B2"],
          # bis 12.08.: B2 = F2LL unten, B3 = F2LU oben; b30_300_R2 B3 endet bei Z+553 s (157 Bilder) -> Plateau nur B2
          ("H2_b30_220_300_R1", "F2K"): ["B2", "B3"],
          ("H2_b30_220_300_R2", "F2K"): ["B2", "B3"],
          ("H2_uvcb_220_300_R2", "F2K"): ["B2", "B3"],
          ("H2_nhep_220_600_R1", "F2K"): ["B2", "B3"]}
STACKS.update({key: [cam] for key, cam in SINGLES.items()})        # Einzelkamera-Raeume (kein Stapel)


# Erste F2-LEM-Reaktion (k > 0,01 1/m): b30_300_R3 2,3 m 27 s, uvcb_220_R2 34 s, nhep_600_R1/R2 41/45 s, uvcb_160 53 s
# (2026-10-14). Erst galt t <= -30 s, dann t <= 0; jetzt ref_window (s. u.). Die Auswahl der frueheren Laeufe aendert sich
# dadurch nicht (ihre ersten 10 gueltigen Bilder liegen vor -30 s).
# REF_MIN: nhep_600_R2 hat nur 9 (B1 startet bei -52 s, Bild 4 in B1 und J1 gleichzeitig ~2 % dunkler -> echte
# LED-Schwankung, J1 Bild 1 zu dunkel); I0 aus >= 5 Bildern ist ausreichend, Warnung bei < REF_N
# Referenzfenster datengestuetzt (ref_window): bis erste LEM-Reaktion im Raum (k > 0,01 1/m) minus REF_MARGIN_S,
# hoechstens REF_MAX_S nach der Zuendung. Anlass: nhep_600_R2 B1 beginnt nach der Uhrkorrektur (-32 s) erst 20 s vor
# der Zuendung (bis t = 0 nur 4 brauchbare Bilder); erste F2-LEM-Reaktion dort bei 45 s -> Fenster bis +20 s.
# Stand 2026-11-20 (0.13.0, Pruefung): die erste LEM-Reaktion wird jetzt bei nhep_600_R1/R2 40/39 s gerechnet -> Fenster
# bis 19 s; mit den Sekundenbruchteilen der Canon-Bildzeiten (0.13.0) liegt B1-Bild 9 von nhep_600_R2 bei 19,7 statt
# 19,0 s und faellt heraus -> 6 statt 7 Referenzbilder (>= REF_MIN). Bewusst so belassen.
REF_N, REF_MIN, REF_SCAN, REF_TOL = 10, 5, 20, 0.02
REF_LED_DEV, REF_LED_FRAC = 0.2, 0.02      # Teilverdeckung: hoechstens 2 % der LEDs um > 20 % vom LED-Median
# Referenzbild der LED-Suche (-s1) = erste Datei + 9; abweichend je (Lauf, Kamera) erste Datei + REF_IMG_INDEX
# (b30_220_300_R2 J1: Bild 10 teilverdeckt, Bild 31 bei Z-115 s frei, 2026-10-14)
REF_IMG_INDEX = {("H2_b30_220_300_R2", "J1"): 30}
REF_MARGIN_S, REF_MAX_S, REF_K_ONSET = 20.0, 20.0, 0.01
# Rueckfall, wenn mit REF_MARGIN_S weniger als REF_MIN Bilder bleiben (Serie beginnt kurz vor der Zuendung im
# Brandraum, uvcb_220_300_R2 J2 F1U: Bilder bei -14/-9/-4 s, erste F1-LEM-Reaktion 10 s): Abstand REF_MARGIN_MIN_S,
# mindestens REF_MIN_FALLBACK Bilder, mit Warnung
REF_MARGIN_MIN_S, REF_MIN_FALLBACK = 5.0, 3


def ref_window(run, room, margin=REF_MARGIN_S):
    """Ende des Referenzfensters [s]: erste LEM-Reaktion im Raum minus margin (Standard REF_MARGIN_S), hoechstens
    REF_MAX_S."""
    meas = pd.read_csv(REPO / "1_Measurements" / run / "1_Processed_data" / f"{run}_processed.csv", comment="#",
                       encoding="utf-8-sig")
    t = meas["Time (s)"].to_numpy(float)
    first = []
    for c in meas.columns:
        if re.match(rf"Extinction LEM_\d+_{room[:2]}_[\d.]+ \(1/m\)$", c):   # F2K (Kasten-Stapel) -> Raum F2
            k = meas[c].to_numpy(float)
            i = np.flatnonzero((t > 0) & (k > REF_K_ONSET))
            if len(i):
                first.append(t[i[0]])
    t_on = min(first) if first else np.inf
    w = min(t_on - margin, REF_MAX_S)
    print(f"  Referenzfenster bis {w:.0f} s (erste LEM-Reaktion in {room} bei {t_on:.0f} s)")
    return w


def select_ref_images(works, t_max=0.0, ch=1, n_min=REF_MIN):
    """Referenzbilder fuer I0: LEDSA nimmt standardmaessig img_id <= 10 (ExtinctionCoefficients). Das erste Bild jeder
    J1-Serie (Canon R7) ist aber zu dunkel (uvcb_220_R2 Bild 1/2: 3 %/77 %, nhep_600 42 %, b30_300_R3 22 % der
    Normalhelligkeit, 2026-10-14) -> I0 zu klein, k zu klein (~0,01-0,03 1/m, ueberlebt die t=0-Basis, weil LEDSA
    vor dem Brand auf T <= 1 bzw. k >= 0 kappt). Daher: je Kamera Helligkeit der ersten REF_SCAN Bilder (Median ueber
    alle LEDs von sum_col_value / LED-Median), gueltig bei |rel - 1| <= REF_TOL und Experiment_Time <= t_max
    (ref_window: vor der ersten LEM-Reaktion im Raum);
    die ersten REF_N Bildnummern, die bei ALLEN Kameras gueltig sind (der Stapel nutzt eine Liste fuer alle Kameras,
    jeweils auf deren eigene img_id). Braucht die Auslese (-s3)."""
    ok_sets = []
    for work in works:
        rows = []
        for i in range(1, REF_SCAN + 1):
            f = work / "analysis" / f"channel{ch}" / f"{i}_led_positions.csv"
            d = pd.read_csv(f, comment="#", header=None, skipinitialspace=True)
            rows.append(d.set_index(0)[2].rename(i))
        s = pd.concat(rows, axis=1)
        info = pd.read_csv(work / "analysis" / "image_infos_analysis.csv")
        t = info.set_index(info.columns[0])[info.columns[3]]
        # Normierung nur auf Bilder im Referenzfenster (seit 2026-10-15: uvcb_220_300_R2 J2 F1U beginnt 14 s vor der
        # Zuendung im Brandraum, von den ersten 20 Bildern sind die meisten verraucht -> der Median ueber alle 20 lag zu
        # tief und die sauberen Bilder galten als "zu hell"); bei < 3 Bildern im Fenster wie bisher alle REF_SCAN
        pre = [i for i in s.columns if t[i] <= t_max]
        base = s[pre].median(axis=1) if len(pre) >= 3 else s.median(axis=1)
        led_rel = s.div(base, axis=0)
        rel = led_rel.median()
        # zweites Kriterium (2026-10-14): Teilverdeckung (b30_220_300_R2 J1 Bild 10: 23 von 150 LEDs je Streifen hinter
        # einer vorbeigehenden Person) aendert den Median nicht -> Anteil LEDs mit |rel - 1| > REF_LED_DEV
        part = ((led_rel - 1).abs() > REF_LED_DEV).mean()
        ok = {i for i in rel.index if abs(rel[i] - 1) <= REF_TOL and part[i] <= REF_LED_FRAC and t[i] <= t_max}
        bad = {i: round(rel[i], 3) for i in rel.index if abs(rel[i] - 1) > REF_TOL}
        occl = {i: round(part[i], 3) for i in rel.index if part[i] > REF_LED_FRAC}
        print(f"  {work.name}: Helligkeit Bild 1-{REF_SCAN} rel. {rel.min():.3f}-{rel.max():.3f}"
              + (f", ausgeschlossen {bad}" if bad else "")
              + (f", teilverdeckt (Anteil LEDs > {REF_LED_DEV:.0%} daneben) {occl}" if occl else ""))
        ok_sets.append(ok)
    common = sorted(set.intersection(*ok_sets))[:REF_N]
    if len(common) < n_min:
        raise SystemExit(f"[--] nur {len(common)} gemeinsame gueltige Referenzbilder (< {n_min}): {common}")
    if len(common) < REF_N:
        print(f"  [!] nur {len(common)} statt {REF_N} gemeinsame gueltige Referenzbilder: {common}")
    return common


def analysis_configs(run, room, ref_prop=None):
    """config_analysis.ini je Kamera (Einzelinversion) und config_stacked.ini im Ordner stacked_<Raum>.
    ref_prop: Sensitivitaet, z. B. bgsub_sum_col_val (LEDSA-Hintergrundabzug, Randring-Median); Ergebnisdateien tragen
    die Groesse im Namen und ueberschreiben sich nicht. Danach ohne ref_prop erneut aufrufen (Standard wiederherstellen)."""
    import configparser
    from ledsa.analysis.ConfigDataAnalysis import ConfigDataAnalysis
    inv = dict(INVERSION, reference_property=ref_prop or INVERSION["reference_property"])
    a = pd.read_csv(HERE / "setup" / "ledsa_camera_assignment.csv", comment="#")
    pos = pd.read_csv(HERE / "setup" / "ledsa_camera_positions.csv", comment="#").set_index("position_id")
    cams = STACKS[(run, room)]
    works = [RUNS / run / f"{a[(a.run == run) & (a.cam == c)].iloc[0].position_id}_{c}" for c in cams]
    ch = stack_channel(run, room)
    inv["camera_channels"] = str(ch)
    try:
        refs = select_ref_images(works, ref_window(run, room), ch)
    except SystemExit as e:                               # zu wenige Bilder vor dem Rauch: Rueckfall (REF_MARGIN_MIN_S)
        print(f"  [!] {e}; Rueckfall: Abstand {REF_MARGIN_MIN_S:.0f} s, mindestens {REF_MIN_FALLBACK} Bilder")
        refs = select_ref_images(works, ref_window(run, room, REF_MARGIN_MIN_S), ch, REF_MIN_FALLBACK)
    ref_str = " ".join(map(str, refs))
    print(f"  Referenzbilder (img_id je Kamera): {ref_str}")
    sims = []
    for cam in cams:
        r = a[(a.run == run) & (a.cam == cam)].iloc[0]
        work = RUNS / run / f"{r.position_id}_{cam}"
        n_arr = len(STRIP_WINDOWS[(run, cam)])
        xyz = " ".join(f"{v:g}" for v in pos.loc[r.position_id, ["x_m", "y_m", "z_m"]])
        cwd = os.getcwd(); os.chdir(work)
        try:
            ConfigDataAnalysis(load_config_file=False, camera_position=xyz, num_layers=INVERSION["num_layers"],
                               domain_bounds=INVERSION["domain_bounds"], led_array_indices=" ".join(map(str, range(n_arr))),
                               num_ref_images=INVERSION["num_ref_images"], ref_img_indices=ref_str,
                               camera_channels=inv["camera_channels"],
                               num_cores=8, reference_property=inv["reference_property"],
                               solver=INVERSION["solver"], lambda_reg=INVERSION["lambda_reg"]).save()
        finally:
            os.chdir(cwd)
        sims.append((work, xyz, n_arr))
    if len(sims) == 1:                                    # Einzelkamera (F1U, F3U): kein Stapel
        print(f"[ok] config_analysis.ini in {sims[0][0].name} (Einzelkamera, kein Stapel)")
        return
    st = RUNS / run / f"stacked_{room}"
    st.mkdir(parents=True, exist_ok=True)
    c = configparser.ConfigParser()
    c["DEFAULT"] = {k: str(inv[k]) for k in ("solver", "lambda_reg", "num_layers", "domain_bounds",
                                                   "reference_property", "num_ref_images", "camera_channels",
                                                   "time_sync_tolerance")}
    c["DEFAULT"].update(num_cores="1", output_path=".", ref_img_indices=ref_str)
    for i, (work, xyz, _) in enumerate(sims):
        c[f"simulation_{i}"] = {"path": str(work), "camera_position": xyz}
    c["led_arrays"] = {str(j): " ".join(f"{i}:{j}" for i in range(len(sims))) for j in range(min(s[2] for s in sims))}
    with open(st / "config_stacked.ini", "w", encoding="utf-8") as fh:
        fh.write(f"# H2 {run} Raum {room}: gestapelte Inversion {' + '.join(cams)} (erzeugt von ledsa_h2_config.py)\n")
        c.write(fh)
    print(f"[ok] config_analysis.ini in {', '.join(str(s[0].name) for s in sims)}; {st / 'config_stacked.ini'}")


def retime(run, cam):
    """Uhrversatz einer bereits ausgelesenen Kamera auf CLOCK_OFFSET_S umstellen, ohne EXIF neu zu lesen.
    LEDSA 0.13.0: Time = EXIF-Zeit - exif_time_infront_real_time, Experiment_Time = Time - start_time
    (init_functions._calc_experiment_and_real_time, start_time = Zuendung in Echtzeit, bleibt). Neuer Versatz -> beide
    Spalten verschieben sich um delta = alter - neuer Versatz; gleichbedeutend mit config.ini neu + image_infos neu
    erzeugen. Betrifft image_infos.csv und analysis/image_infos_analysis.csv; danach -a (Kamera) und -as (Stapel) neu.
    (Im frueheren LEDSA-Stand stand start_time in Kamerazeit und wurde mit verschoben.)"""
    a = pd.read_csv(HERE / "setup" / "ledsa_camera_assignment.csv", comment="#")
    r = a[(a.run == run) & (a.cam == cam)].iloc[0]
    work = RUNS / run / f"{r.position_id}_{cam}"
    txt = (work / "config.ini").read_bytes().decode("utf-8")
    old = int(re.search(r"exif_time_infront_real_time = (-?\d+)", txt).group(1))
    new = CLOCK_OFFSET_S.get((run, cam), 0)
    delta = old - new
    if delta == 0:
        print(f"[--] {work.name}: Versatz schon {new} s")
        return
    txt = re.sub(r"(exif_time_infront_real_time = )-?\d+", lambda m: m.group(1) + str(new), txt)
    for f in (work / "image_infos.csv", work / "analysis" / "image_infos_analysis.csv"):
        raw = f.read_bytes().decode("utf-8")
        nl = "\r\n" if "\r\n" in raw else "\n"
        lines = raw.splitlines()
        out = [lines[0]]
        for ln in lines[1:]:
            i, name, t, et = ln.split(",")
            t = (pd.to_datetime(t, format="%H:%M:%S") + pd.Timedelta(seconds=delta)).strftime("%H:%M:%S")
            out.append(f"{i},{name},{t},{float(et) + delta}")
        f.write_bytes((nl.join(out) + nl).encode("utf-8"))
    (work / "config.ini").write_bytes(txt.encode("utf-8"))
    print(f"[ok] {work.name}: Versatz {old} -> {new} s, Experiment_Time "
          f"{delta:+d} s; jetzt -a (Kamera) und -as (Stapel, vorher time_alignment_*.txt loeschen) neu")


# Unlesbare Rohbilder (schon im Original im Bildarchiv beschaedigt, sha1 von Kopie und Original gleich): (Lauf, Kamera) -> Namen.
# b30_220_300_R2 J1: 2C6A1833.CR3 (Z+4 s), rawpy/LibRaw "data corrupted at 6002317" (2026-10-14). Dazu (2026-10-16)
# 1832/1835/1837/1839 (Z-1/+14/+24/+34 s): lesbar, aber Bitfehler (Pixel ~8196 bzw. 0 = halber Wertebereich, EXIF wie
# die Nachbarn); 1832 lag am t=0-Basispunkt der Profile -> sidebg-k dort 0,13-0,15 1/m, von der ganzen J1-Kurve
# abgezogen (J1 6-8 % unter B1 am Plateau). Suche ueber alle Kameras (Seitenband >= 8000 bzw. Einbruch auf 0): nur hier.
BAD_IMAGES = {("H2_b30_220_300_R2", "J1"): ["2C6A1832.CR3", "2C6A1833.CR3", "2C6A1835.CR3", "2C6A1837.CR3",
                                            "2C6A1839.CR3"]}


def drop_images(run, cam):
    """Unlesbare Bilder aus der Auslese nehmen, ohne etwas zu ersetzen: LEDSA (-a, -as) setzt fortlaufende img_id 1..N
    voraus und baut image_infos_analysis.csv bei -s3 neu. Daher nach -s3 (das am kaputten Bild abbricht):
    image_infos_analysis.csv ohne die Bilder schreiben und die img_id lueckenlos neu vergeben (zwischen den Nachbarn
    liegt dann ein laengerer Abstand), alle bisherigen Auslesedateien analysis/channel*/<id>_led_positions.csv loeschen
    (alte Nummerierung) und die Auslese ueber LEDSAs Neustartpfad (DataExtractor.setup_restart, wie -r) fuer die
    Kanaele 0-2 neu laufen lassen (Bilder aus LEDSA_IMG_CACHE oder dem Bildarchiv, wie in config.ini). Conda-Env ledsa + PYTHONPATH."""
    from ledsa.data_extraction.DataExtractor import DataExtractor
    a = pd.read_csv(HERE / "setup" / "ledsa_camera_assignment.csv", comment="#")
    r = a[(a.run == run) & (a.cam == cam)].iloc[0]
    work = RUNS / run / f"{r.position_id}_{cam}"
    bad = set(BAD_IMAGES[(run, cam)])
    f = work / "analysis" / "image_infos_analysis.csv"
    raw = f.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.splitlines()
    keep = [ln for ln in lines[1:] if ln.split(",")[1] not in bad]
    out = [lines[0]] + [",".join([str(k + 1)] + ln.split(",")[1:]) for k, ln in enumerate(keep)]
    f.write_bytes((nl.join(out) + nl).encode("utf-8"))
    # Bis 2026-11-20 wurde hier last_img_analysis_id der config.ini um die Zahl der entfernten Bilder gekuerzt (der
    # fruehere LEDSA-Stand zaehlte die Bilder daraus). LEDSA 0.13.0 zaehlt sie aus image_infos_analysis.csv (core/file_handling.py,
    # get_number_of_analysed_images); der Wert ist eine Dateinummer, die Kuerzung haette bei einem erneuten -s3/-re die
    # letzten Bilder ausgelassen (Pruefung 2026-11-20) -> entfernt, config.ini bleibt unveraendert.
    n_del = 0
    for ch in (0, 1, 2):
        # auch LEDSAs Zwischenspeicher all_parameters*.h5 (alte Bildzahl): -a liest ihn sonst statt der neuen Auslese
        # (2026-10-16: 665 Zeiten gegen 669 Bilder -> ValueError in ExtinctionCoefficients.save)
        for pat in ("*_led_positions.csv", "all_parameters*.h5"):
            for p in (work / "analysis" / f"channel{ch}").glob(pat):
                p.unlink()
                n_del += 1
    print(f"[ok] {work.name}: {len(lines) - 1 - len(keep)} Bild(er) {sorted(bad)} entfernt, {len(keep)} Bilder neu "
          f"nummeriert, {n_del} alte Auslesedateien geloescht; Neustart der Auslese (Kanaele 0-2)")
    cwd = os.getcwd()
    os.chdir(work)
    try:
        de = DataExtractor(build_experiment_infos=False, channels=[0, 1, 2], fit_leds=False)
        de.setup_restart()
        de.process_image_data()
    finally:
        os.chdir(cwd)
    print(f"[ok] {work.name}: Auslese {len(list((work / 'analysis' / 'channel1').glob('*_led_positions.csv')))} Bilder")


if __name__ == "__main__":
    {"config": build, "edges": set_edges, "analysis": analysis_configs, "retime": retime,
     "drop": drop_images}[sys.argv[1]](*sys.argv[2:])
