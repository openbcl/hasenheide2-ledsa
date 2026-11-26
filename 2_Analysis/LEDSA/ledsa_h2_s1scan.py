# -*- coding: utf-8 -*-
r"""LED-Suche (-s1) fuer eine H2-Kamera vorab einstellen: Schwellen-Perzentil und Streifenfenster aus dem Referenzbild.

Anlass (2026-10-13): mit dem LEDSA-Standard (pixel_value_percentile 99,875) fand -s1 bei B1/J1 uvcb_220_300_R2 1098 bzw.
1159 Fundstellen statt 294 (Lichthof, Geisterspalte neben dem schraegen Streifen, LED 2.2 blau im Gruenkanal); bisher
von Hand bestimmt (ledsa_h2_config.PIXEL_PERCENTILE / STRIP_WINDOWS). Dieses Skript macht dasselbe reproduzierbar:
  1. Referenzbild wie ledsa_h2_config.build (erste Datei + 9 in Aufnahmereihenfolge, LEDSA_IMG_CACHE oder Bildarchiv),
     Kanal FIND_CHANNEL, LEDSA read_channel_data_from_img + find_search_areas (identisch zu -s1) je Perzentil in PCTS.
  2. Fundstellen zu Streifen gruppieren: Quer-Koordinate (Spalte bei senkrechten, Zeile bei waagerechten Streifen;
     Achse = groessere Gesamtausdehnung der groessten Gruppe) sortiert, neue Gruppe bei Luecke > GAP_PX.
  3. Je Perzentil: Gruppen mit >= MIN_LEDS Fundstellen, Anzahl, Laengsausdehnung, Median-LED-Abstand.
     Vorschlag = kleinstes Perzentil, bei dem genau die Soll-Streifen (TARGET, LED 2.1: 150 gerade + 144 schraeg)
     vorliegen und keine weiteren Fundstellen ausserhalb (sonst: kleinstes mit passenden Streifen).
Ausgabe: Tabelle auf der Konsole, Vorschlag fuer PIXEL_PERCENTILE und STRIP_WINDOWS (Fenster = Gruppe +- PAD px,
Richtung "row" bei senkrechten Streifen; bei waagerechten muss die Richtung oben/unten aus dem Bild bestimmt werden
-> "PRUEFEN"), Kontrollbild runs/<Lauf>/<PosID>_<Kamera>/s1scan.png. Die Zuordnung gerade/schraeg folgt der Anzahl
(150 = gerade, unten 0,045 m; 144 = schraeg, unten 0,145 m; setup/ledsa_led_strips.csv); das Kontrollbild ansehen.
Kanal je Kamera (ledsa_h2_config.cam_channel). Kasten-Kameras (Rotkanal, roter LED-2.2-Streifen 150 LEDs): der
Vorschlag greift nicht (auch LED 2.1 spricht ins Rot ueber); Gruppe per Quer-Koordinate und Kontrollbild waehlen.
Aufruf (Conda-Env ledsa, PYTHONPATH = frueherer LEDSA-Stand): python ledsa_h2_s1scan.py <Lauf> <Kamera>
"""
import contextlib
import io
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ledsa_h2_config import RUNS, SEARCH_RADIUS_PX, cam_channel   # noqa: E402
from ledsa_paths import ROOT                                         # noqa: E402

PCTS = (99.875, 99.93, 99.95, 99.96, 99.97, 99.98, 99.985, 99.99)
GAP_PX = 40          # Luecke quer zum Streifen, ab der eine neue Gruppe beginnt [px]
MIN_LEDS = 50        # Mindestzahl Fundstellen fuer einen Streifen
TARGET = (150, 144)  # LED 2.1 gerade / schraeg
PAD = 30             # Fensterrand um die Gruppe [px] (50 liess die Fenster bei B1 R2 um 5 px ueberlappen)


def ref_image(run, cam):
    a = pd.read_csv(HERE / "setup" / "ledsa_camera_assignment.csv", comment="#")
    r = a[(a.run == run) & (a.cam == cam)].iloc[0]
    fl = pd.read_csv(HERE / "inventory" / "files.csv.gz")
    fl = fl[fl.folder == r.folder.replace("/", "\\")].sort_values("mtime")       # nie nach Namen (Zaehlerueberlauf)
    from ledsa_h2_config import REF_IMG_INDEX
    name = fl.name.iloc[REF_IMG_INDEX.get((run, cam), 9)]             # wie ledsa_h2_config.build
    cache = os.environ.get("LEDSA_IMG_CACHE")
    d = Path(cache) / run / Path(r.folder_w).name if cache else ROOT / Path(r.folder_w)
    return r, d / name


def groups(s, axis):
    """Fundstellen (id, row, col) nach Quer-Koordinate gruppieren; axis = Spalte (2) oder Zeile (1) als Quer-Achse."""
    q = s[np.argsort(s[:, axis])]
    cut = np.nonzero(np.diff(q[:, axis]) > GAP_PX)[0] + 1
    return [g for g in np.split(q, cut) if len(g) >= MIN_LEDS]


def describe(g, axis):
    along = 1 if axis == 2 else 2
    g = g[np.argsort(g[:, along])]
    pitch = np.median(np.hypot(np.diff(g[:, 1]), np.diff(g[:, 2])))
    return dict(n=len(g), across=(int(g[:, axis].min()), int(g[:, axis].max())),
                along=(int(g[:, along].min()), int(g[:, along].max())), pitch=float(pitch))


def main(run, cam):
    from ledsa.core.image_reading import read_channel_data_from_img
    from ledsa.data_extraction.step_1_functions import find_search_areas
    r, path = ref_image(run, cam)
    rad = SEARCH_RADIUS_PX.get(cam, 10)
    img = read_channel_data_from_img(str(path), cam_channel(run, cam))
    print(f"{run} {cam} ({r.position_id}): Referenzbild {path.name}, {img.shape}, max {img.max()}, Suchradius {rad} px")
    res = {}
    for p in PCTS:
        with contextlib.redirect_stdout(io.StringIO()):
            s, thr = find_search_areas(img, rad, p)
        res[p] = (s, thr)
    # Querachse aus dem strengsten Perzentil: groesste Gruppe ist laenger als breit
    s_hi = res[PCTS[-1]][0]
    axis = 2 if np.ptp(s_hi[:, 1]) >= np.ptp(s_hi[:, 2]) else 1
    print(f"Streifen {'senkrecht (Quer = Spalte)' if axis == 2 else 'waagerecht (Quer = Zeile)'}")
    best = None
    for p in PCTS:
        s, thr = res[p]
        gs = [describe(g, axis) for g in groups(s, axis)]
        n_in = sum(g["n"] for g in gs)
        ok = sorted(g["n"] for g in gs if g["n"] in TARGET) == sorted(TARGET)
        clean = ok and len(gs) == 2 and n_in == len(s)
        print(f"  p {p:7.3f}: Schwelle {thr:7.0f}, {len(s):5d} Fundstellen, Streifen "
              + ", ".join(f"{g['n']} (quer {g['across'][0]}-{g['across'][1]}, laengs {g['along'][0]}-{g['along'][1]}, "
                          f"Abstand {g['pitch']:.1f})" for g in gs) + ("  <- passt" if ok else "") + (", sauber" if clean else ""))
        if ok:
            # Rang: genau zwei Streifengruppen, dann wenigste Fremdpunkte, dann kleinstes Perzentil (2026-10-14: vorher
            # "kleinstes passendes, nur durch ein sauberes ersetzt" -> bei sonnigem Fenster ohne sauberes Perzentil blieb
            # 99,875 mit 1300 Fundstellen, nhep_220_300_R1)
            rank = (len(gs) != 2, len(s) - sum(g["n"] for g in gs if g["n"] in TARGET), p)
            if best is None or rank < best[3]:
                best = (p, [g for g in gs if g["n"] in TARGET], clean, rank)
    if best is None:
        print("[--] kein Perzentil liefert genau die Soll-Streifen; Kontrollbild ansehen und von Hand einstellen")
    else:
        p, gs, clean, rank = best
        print(f"\nVorschlag: PIXEL_PERCENTILE[({run!r}, {cam!r})] = {p}"
              + ("" if clean else f"  ({rank[1]} Fremdpunkte ausserhalb der Streifen, von den Fenstern ausgeschlossen)"))
        print(f"STRIP_WINDOWS[({run!r}, {cam!r})] = [")
        for g in sorted(gs, key=lambda g: -g["n"]):
            key = ("LED2.1", "gruen", "gerade" if g["n"] == 150 else "schraeg")
            if axis == 2:
                win = (g["along"][0] - PAD, g["along"][1] + PAD, g["across"][0] - PAD, g["across"][1] + PAD, "row")
            else:
                win = (g["across"][0] - PAD, g["across"][1] + PAD, g["along"][0] - PAD, g["along"][1] + PAD, "PRUEFEN")
            print(f"    ({key}, {', '.join(repr(v) for v in win)}),")
        print("]")
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    p_show = best[0] if best else PCTS[-1]
    s = res[p_show][0]
    fig, ax = plt.subplots(figsize=(10, 7))
    lo = np.percentile(img[img > 0], 50)
    ax.imshow(np.log1p(np.clip(img.astype(float) - lo, 0, None)), cmap="gray")
    ax.plot(s[:, 2], s[:, 1], "r.", ms=1.5)
    ax.text(0.01, 0.99, f"{run} {cam} {r.position_id}: p {p_show}, {len(s)} LEDs", transform=ax.transAxes, va="top",
            color="y")
    work = RUNS / run / f"{r.position_id}_{cam}"
    work.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(work / "s1scan.png", dpi=110)
    print(f"[ok] {work / 's1scan.png'}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
