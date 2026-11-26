# -*- coding: utf-8 -*-
r"""Pilot Zeitabgleich der LEDSA-Kameras: mittlere Bildhelligkeit (eingebettetes Vorschaubild) je Kamera um
Zuendung und Lueftung, Lauf 12.08. V4 (H2_b30_220_600_R1). Zuendung (Start_time 15:57) und Lueftung
(Start_ventilation 16:28:02 = "Fenster F3 auf") aus experiment_metadata.txt, wie in der Messpipeline.
Ein Sprung der Helligkeit (Flammenlicht bzw. Fensteroeffnung) gegen die Ereigniszeit zeigt den Uhrversatz der
Kamera (Kamera-Uhr laut EXIF DateTimeOriginal). inventory/sync_pilot.csv speichert die Kamerazeit absolut (t_abs);
der Bezug auf das Ereignis entsteht erst im Plot.

Diagnose, Figur im Paper-Stil (LaTeX, figsize_single). Aufruf:
  python 2_Analysis/LEDSA/ledsa_sync_pilot.py          # Figur aus inventory/sync_pilot.csv (offline)
  python 2_Analysis/LEDSA/ledsa_sync_pilot.py --scan   # Rohbilder aus dem Bildarchiv lesen (rawpy), CSV neu schreiben
"""
import argparse
import io
import os
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "Plotstyle"))
import h2_plotstyle as ps          # noqa: E402

OUT = HERE / "inventory"
from ledsa_paths import w_path                 # noqa: E402  (Rohbilder seit 2026-10-13 sortiert)
RUN = "H2_b30_220_600_R1"
_md = pd.read_csv(HERE.parents[1] / "1_Measurements" / "experiment_metadata.txt", sep=";", encoding="utf-8").set_index("ID").loc[RUN]
IGN = pd.to_datetime(f"{_md.Date} {_md.Start_time}").to_pydatetime()
VEN = pd.to_datetime(f"{_md.Date} {_md.Start_ventilation}").to_pydatetime()
CAMS = {"B1": "B1/260812_V4", "B2": "B2/V4", "B3": "B3/V4", "B4": "B4/V4", "J1": "J1/V4"}
INTERVAL_S = 5          # Aufnahme-Intervall der Serien


def scan():
    import rawpy
    from PIL import Image
    import rawexif
    rows = []
    for cam, sub in CAMS.items():
        d = w_path("26-08-12\\" + sub.replace("/", "\\"))
        files = sorted(x for x in os.listdir(d) if x.upper().endswith((".CR3", ".NEF")))
        x0 = rawexif.read(str(d / files[0]), 65536)
        t0 = datetime.strptime(x0["DateTimeOriginal"], "%Y:%m:%d %H:%M:%S")
        for ref, lo, hi in ((IGN, -90, 90), (VEN, -150, 240)):
            i_lo = max(0, int(((ref - t0).total_seconds() + lo) / INTERVAL_S))
            i_hi = min(len(files), int(((ref - t0).total_seconds() + hi) / INTERVAL_S) + 1)
            for f in files[i_lo:i_hi]:
                p = str(d / f)
                x = rawexif.read(p, 65536)
                t = datetime.strptime(x["DateTimeOriginal"], "%Y:%m:%d %H:%M:%S")
                try:
                    with rawpy.imread(p) as raw:
                        th = raw.extract_thumb()
                    im = Image.open(io.BytesIO(th.data)).convert("L") if th.format == rawpy.ThumbFormat.JPEG \
                        else Image.fromarray(th.data).convert("L")
                    a = np.asarray(im, float)
                    rows.append(dict(cam=cam, ev="ign" if ref is IGN else "vent", file=f,
                                     t_abs=t.isoformat(sep=" "), mean=a.mean(), p99=np.percentile(a, 99.5)))
                except Exception as e:      # defekte Datei: melden, weiter
                    print(cam, f, e)
        print(cam, "ok", flush=True)
    pd.DataFrame(rows).to_csv(OUT / "sync_pilot.csv", index=False, lineterminator="\n")


def plot():
    """Paper-Stil (LaTeX, figsize_single), keine Titel ausser den Ereignis-Paneltiteln.

    Bildunterschrift: Bildhelligkeit (eingebettetes Vorschaubild; oben Mittelwert, unten 99,5-Perzentil, je Kamera
    auf die ersten fuenf Bilder normiert) der LEDSA-Kameras um Zuendung (links) und Lueftung = "Fenster F3 auf"
    (rechts) im Lauf H2_b30_220_600_R1 (12.08., V4); Zeitachse = Kamera-Uhr (EXIF) minus Ereigniszeit aus den
    Metadaten. Ein Helligkeitssprung neben t = 0 zeigt den Uhrversatz der Kamera."""
    df = pd.read_csv(OUT / "sync_pilot.csv", parse_dates=["t_abs"])
    df["t_rel"] = [(t - (IGN if ev == "ign" else VEN)).total_seconds() for t, ev in zip(df.t_abs, df.ev)]
    with ps.paper_style(9):
        w = ps.figsize_single()[0]
        fig, ax = plt.subplots(2, 2, figsize=(w, w * 0.62), sharex="col")
        names = {"ign": "ignition", "vent": "ventilation"}
        for j, ev in enumerate(("ign", "vent")):
            for cam, g in df[df.ev == ev].groupby("cam"):
                for i, col in enumerate(("mean", "p99")):
                    ax[i, j].plot(g.t_rel, g[col] / g[col].iloc[:5].mean(), ".-", ms=2.5, lw=0.8, label=cam)
            for i, col in enumerate(("mean", "p99")):
                ax[i, j].axvline(0, color="k", ls=":", lw=0.6)
                ax[i, j].grid(alpha=0.25)
                if j == 0:
                    ax[i, j].set_ylabel("mean brightness (norm.)" if col == "mean"
                                        else "99.5th pct. brightness (norm.)")
                if i == 0:
                    ax[i, j].set_title(names[ev], fontsize=8)
                else:
                    ax[i, j].set_xlabel(r"$t - t_\mathrm{event}$ / s")
        ax[0, 0].legend(fontsize=6.5, ncol=1, loc="best")
        fig.tight_layout(h_pad=0.6, w_pad=0.8)
        fig.savefig(OUT / "sync_pilot.png")
        plt.close(fig)
    print(f"[ok] {OUT / 'sync_pilot.png'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", action="store_true", help="Rohbilder aus dem Bildarchiv lesen und sync_pilot.csv neu schreiben")
    if ap.parse_args().scan:
        scan()
    plot()
