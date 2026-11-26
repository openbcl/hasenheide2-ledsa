# -*- coding: utf-8 -*-
r"""Bewegungskorrektur fuer LEDSA-Schritt 3: LEDs bildweise verfolgen und mit LEDSAs eigener Auslese neu extrahieren.

Anlass (2026-10-13): B1 (Canon R50, RF-S 18-45 IS) driftet in H2_uvcb_160_075_R1 ueber den Lauf um ~160 px quer und
~18 px laengs (Stativkopf/Bildstabilisator); LEDSA setzt feste Suchbereiche voraus (Radius 8 px), die LEDs wandern
heraus. B4 steht stabil (+-3 px) und braucht das nicht.

Verfahren je Bild (vom Referenzbild aus vorwaerts und rueckwaerts):
  1. Kanal-1-Bild (LEDSA read_channel_data_from_img) mit 5x5-Mittel glaetten (Bayer-Luecken schliessen).
  2. Globale Verschiebung gegenueber den Positionen des Vorbilds: quer +-SHIFT_MAX, laengs nur +-SHIFT_ALONG px
     (LED-Raster periodisch -> sonst Spruenge um eine LED), Kriterium = Summe der
     geglaetteten Werte an allen LED-Positionen.
  3. Jede LED auf das Maximum im Umkreis +-REFINE px nachruecken, wenn sie sich vom Hintergrund abhebt (Spitze >
     PEAK_FACTOR x Median der Umgebung); sonst nur globale Verschiebung. Das Nachruecken auf echte LEDs verhindert ein
     Aufsummieren von Fehlern ueber die Serie.
  4. LEDSA generate_analysis_data(...) mit den bildweisen Positionen (gleiche Radius/Box/Fernfeld-Sockel-Definition wie
     -s3_fast; LEDSA cacht die Fernfeld-Geometrie nach den LED-Lagen, baut sie also je Bild neu) und
     create_fit_result_file -> analysis/channel<k>/<id>_led_positions.csv (LEDSA-Format).
Die unkorrigierte Auslese wird vorher nach analysis/channel<k>_feste_positionen verschoben. Positionen je Bild:
analysis/tracked_positions.csv.gz. Danach -a / -as unveraendert. LEDSA 0.13.0: Bilddrehung aus config.ini (img_rotation,
H2 = 0), jedes Bild einmal gelesen (ImageChannels) fuer Verfolgung und alle Kanaele.

Aufruf (im Arbeitsordner, PYTHONPATH = LEDSA): python ledsa_h2_track.py [Kanal ...]   (Standard: 1)
"""
import os
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.ndimage import uniform_filter

from ledsa.core.ConfigData import ConfigData
from ledsa.core.image_reading import ImageChannels
from ledsa.data_extraction.step_3_functions import generate_analysis_data, create_fit_result_file

SHIFT_MAX = 26          # quer zum Streifen [px] (keine Periodizitaet)
SHIFT_ALONG = 6         # laengs zum Streifen [px], < halber LED-Abstand (B1 ~18-20 px)
ALONG_AXIS = 0          # Bildachse laengs zum Streifen: 0 = Zeile (Streifen senkrecht im Bild, B1), 1 = Spalte
REFINE = 3
PEAK_FACTOR = 4.0
PAD = 40


def strip_end(a, rc, half_col=6, reach=90):
    """Unteres Streifenende (letzte helle Bildzeile) in der Spalte der untersten LED, Suche +-reach Zeilen um rc."""
    r, c = int(round(rc[0])), int(round(rc[1]))
    r0 = max(r - reach, 0)
    win = a[r0:r + reach, max(c - half_col, 0):c + half_col + 1]
    if win.size == 0:
        return np.nan
    prof = uniform_filter(win, size=3).max(axis=1)
    thr = 0.25 * np.percentile(prof, 95)
    on = np.nonzero(prof > thr)[0]
    return float(on.max() + r0) if len(on) and np.percentile(prof, 95) > 500 else np.nan


def main(channels):
    conf = ConfigData()
    img_dir = Path(conf["DEFAULT"]["img_directory"])
    name = conf["DEFAULT"]["img_name_string"]
    ref_id = int(conf["find_search_areas"]["ref_img_id"])
    rot = conf.get("DEFAULT", "img_rotation")

    def read(fid):
        """Bild einmal lesen; Kanal 1 (geglaettet verfolgt) und das Objekt fuer LEDSAs Auslese aller Kanaele."""
        ic = ImageChannels(str(img_dir / name.format(fid)), rotation=rot)
        return ic.channel_data_and_mask(1)[0].astype(np.float32), ic
    sa = np.loadtxt(os.path.join("analysis", "led_search_areas.csv"), delimiter=",", dtype=int)
    lines = [np.loadtxt(os.path.join("analysis", f), dtype=int, ndmin=1).tolist()
             for f in sorted(os.listdir("analysis")) if f.startswith("led_array_indices_")]
    leds = np.array(sorted({i for l in lines for i in l}))
    info = pd.read_csv(os.path.join("analysis", "image_infos_analysis.csv"))
    ids = info.iloc[:, 0].astype(int).tolist()
    names = info.iloc[:, 1].tolist()
    id_of = {int(n.split("_")[-1].split(".")[0]): i for i, n in zip(ids, names)}   # Dateinummer -> LEDSA-Bild-ID
    file_ids = sorted(id_of)
    k0 = file_ids.index(ref_id)
    order = file_ids[k0:] + file_ids[:k0][::-1]

    pos0 = sa[leds][:, 1:3].astype(float)
    positions, log = {}, []
    for c in channels:
        src, bak = Path("analysis") / f"channel{c}", Path("analysis") / f"channel{c}_feste_positionen"
        if src.exists() and not bak.exists():
            shutil.move(str(src), str(bak))
        src.mkdir(exist_ok=True)
    assert ALONG_AXIS == 0, "Laengsanker nur fuer senkrechte Streifen (Bildzeile) umgesetzt"
    strip_idx = [np.searchsorted(leds, l) for l in lines]
    bottom_idx = [ii[np.argmax(pos0[ii, 0])] for ii in strip_idx]             # unterste LED je Streifen
    pitch = [float(np.median(np.abs(np.diff(np.sort(pos0[ii, 0]))))) for ii in strip_idx]
    ref_img = read(ref_id)[0]
    end_off = [strip_end(ref_img, pos0[jb]) - pos0[jb, 0] for jb in bottom_idx]
    print("Laengsanker: LED-Abstand", [round(p, 1) for p in pitch], "px, Ende - unterste LED im Referenzbild",
          [round(v, 1) for v in end_off], "px", flush=True)
    prev = {ref_id: pos0}
    for n, fid in enumerate(order):
        start = pos0 if fid == ref_id else (prev[order[n - 1]] if fid > ref_id else prev[order[n - 1]])
        if fid < ref_id and n > 0 and order[n - 1] > ref_id:      # Rueckwaertsteil beginnt wieder am Referenzbild
            start = pos0
        a, ic = read(fid)
        r0, r1 = int(start[:, 0].min()) - PAD, int(start[:, 0].max()) + PAD
        c0, c1 = int(start[:, 1].min()) - PAD, int(start[:, 1].max()) + PAD
        r0, c0 = max(r0, 0), max(c0, 0)
        sm = uniform_filter(a[r0:r1, c0:c1], size=5)
        rr, cc = start[:, 0].round().astype(int) - r0, start[:, 1].round().astype(int) - c0
        def score(dy, dx):
            y, x = np.clip(rr + dy, 0, sm.shape[0] - 1), np.clip(cc + dx, 0, sm.shape[1] - 1)
            return float(sm[y, x].sum())
        # Laengs zum Streifen wiederholen sich die LEDs (~18-20 px): dort nur +-SHIFT_ALONG (< halber LED-Abstand),
        # sonst springt die Verfolgung um eine LED (Aliasing); quer +-SHIFT_MAX grob (Schritt 2), dann fein (+-2)
        al = range(-SHIFT_ALONG, SHIFT_ALONG + 1)
        cr = range(-SHIFT_MAX, SHIFT_MAX + 1, 2)
        grid = [(a, c) for a in al for c in cr] if ALONG_AXIS == 0 else [(c, a) for a in al for c in cr]
        best = max(grid, key=lambda s: score(*s))
        fine = [(best[0] + (0 if ALONG_AXIS == 0 else d), best[1] + (d if ALONG_AXIS == 0 else 0)) for d in range(-2, 3)]
        best = max(fine, key=lambda s: score(*s))
        pred = start + np.array(best, float)
        # Laengsanker: unteres Streifenende (nicht periodisch, in Bodennaehe sichtbar) -> Kette des Streifens so
        # verschieben, dass der Abstand unterste LED - Streifenende wie im Referenzbild ist (verhindert Sprung um eine LED)
        # Korrektur nur, wenn alle Streifen uebereinstimmen (Kamera bewegt sich starr; schuetzt vor Fehlmessung eines
        # einzelnen Endes, z. B. bei Verdeckung) und hoechstens 1,5 LED-Abstaende betraegt
        corrs = []
        for k, jb in enumerate(bottom_idx):
            e = strip_end(a, pred[jb])
            corrs.append((e - end_off[k]) - pred[jb, 0] if np.isfinite(e) and np.isfinite(end_off[k]) else np.nan)
        corrs = np.array(corrs)
        anchor = np.nan
        if np.isfinite(corrs).all() and np.ptp(corrs) < 6 and abs(corrs.mean()) <= 1.5 * min(pitch):
            anchor = float(corrs.mean())
            pred[:, 0] += anchor
        new = pred.copy()
        ok = np.zeros(len(leds), bool)
        for j in range(len(leds)):
            y, x = int(round(pred[j, 0])) - r0, int(round(pred[j, 1])) - c0
            w = sm[max(y - REFINE, 0):y + REFINE + 1, max(x - REFINE, 0):x + REFINE + 1]
            if w.size == 0:
                continue
            env = sm[max(y - 3 * REFINE, 0):y + 3 * REFINE + 1, max(x - 3 * REFINE, 0):x + 3 * REFINE + 1]
            if w.max() > PEAK_FACTOR * max(np.median(env), 1.0):
                dy, dx = np.unravel_index(np.argmax(w), w.shape)
                new[j] = (max(y - REFINE, 0) + dy + r0, max(x - REFINE, 0) + dx + c0)
                ok[j] = True
        # nicht gefundene LEDs (Rauch, Verdeckung) folgen der mittleren Nachrueckung ihres Streifens, damit sie nicht
        # hinter der ueber das Nachruecken aufgenommenen Drift zurueckbleiben
        for line in lines:
            jj = np.searchsorted(leds, line)
            if ok[jj].any() and (~ok[jj]).any():
                new[jj[~ok[jj]]] = pred[jj[~ok[jj]]] + np.median(new[jj[ok[jj]]] - pred[jj[ok[jj]]], axis=0)
        refined = int(ok.sum())
        prev[fid] = new
        positions[fid] = new
        sa_f = sa.copy()
        sa_f[leds, 1:3] = np.round(new).astype(int)
        for c in channels:
            data = generate_analysis_data(name.format(fid), c, sa_f, lines, conf, fit_leds=False, img_channels=ic)
            create_fit_result_file(data, id_of[fid], c)
        shift = new.mean(0) - pos0.mean(0)
        log.append((fid, id_of[fid], best[0], best[1], anchor, shift[0], shift[1], refined / len(leds)))
        if n % 50 == 0:
            print(f"{n:4d}/{len(order)} Bild {fid}: Schritt ({best[0]:+d},{best[1]:+d}) px, gesamt ({shift[0]:+.1f},"
                  f"{shift[1]:+.1f}) px, nachgerueckt {refined}/{len(leds)}", flush=True)
    rows = [(fid, int(leds[j]), *positions[fid][j]) for fid in sorted(positions) for j in range(len(leds))]
    pd.DataFrame(rows, columns=["file_id", "led_id", "row", "col"]).to_csv(os.path.join("analysis", "tracked_positions.csv.gz"),
                                                                        index=False, float_format="%.0f")
    pd.DataFrame(log, columns=["file_id", "img_id", "step_dy", "step_dx", "anchor_row", "shift_row", "shift_col", "frac_refined"]) \
        .sort_values("file_id").to_csv(os.path.join("analysis", "tracking_log.csv"), index=False, float_format="%.3f")
    print("[ok] analysis/tracked_positions.csv.gz, analysis/tracking_log.csv, Kanaele", channels)


if __name__ == "__main__":
    main([int(c) for c in sys.argv[1:]] or [1])
