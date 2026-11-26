# -*- coding: utf-8 -*-
r"""Uhrversatz je LEDSA-Kamera aus den Daten: Kreuzkorrelation der Einzelkamera-k(t) gegen die LEM.

Anlass: keine Sync-Aufnahme in H2; Chronik (10.08., uvcb_160_075_R1, "Erkenntnisse"): "Uhrzeit LEDSA teilweise
Abweichungen" ohne Kamera/Betrag; B1 am 10.08./V1 ~ -1 h laut Inventar (CLOCK_OFFSET_S in ledsa_h2_config.py).
Verfahren: je Einzelkamera (runs/<Lauf>/<Raum>{L,U}_<Kamera>, Inversion nur dieser Kamera) und LEM-Hoehe die
naechste LEDSA-Schicht (Kanal 1, wie ledsa_h2_profiles.load_ledsa: 1-s-Raster, Basis t = 0, Widmann, Sigma-Clipping)
gegen die entstoerte LEM (firetest_pipeline.mask_spikes) im Fenster WIN; Pearson-Korrelation fuer Verschiebungen
tau in +-MAX_LAG s, Maximum per Parabel. tau > 0: LEDSA-Kurve liegt um tau spaeter als die LEM -> die Kamerauhr
geht um tau VOR, d. h. der bisher angesetzte Versatz ist um +tau zu korrigieren (CLOCK_OFFSET_S += tau).
Grenzen: LEDSA = Mittel ueber den Sehstrahl, LEM = Punkt einige Meter entfernt; Ankunftszeiten koennen sich um
einige Sekunden physikalisch unterscheiden. Das Verfahren deckt grobe Fehler auf (> ~10 s); Werte unter ~5 s
sind bei der +-10-s-Mittelung der LEDSA-Konvention ohne Belang.
Aufruf (hh2-venv): python ledsa_h2_clock.py <Lauf> <Raum>  -> runs/<Lauf>/plots_h2/clock_offset_<Raum>.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(REPO / "1_Measurements" / "_Scripts"))
import firetest_pipeline as fp                                      # noqa: E402
from ledsa_h2_profiles import INSTR, RUNS, load_ledsa, load_meas, result_files   # noqa: E402

WIN = (-30.0, 900.0)        # Flanke + erstes Abklingen [s]
MAX_LAG = 120               # Suchbereich [s]


def best_lag(t, a, b):
    """tau [s], r(tau) maximal fuer a(t + tau) ~ b(t) (a = LEDSA, b = LEM), auf dem 1-s-Raster t."""
    m = (t >= WIN[0]) & (t <= WIN[1])
    lags = np.arange(-MAX_LAG, MAX_LAG + 1)
    r = np.full(lags.size, np.nan)
    for i, L in enumerate(lags):
        aa = np.interp(t[m] + L, t, a, left=np.nan, right=np.nan)
        ok = np.isfinite(aa) & np.isfinite(b[m])
        if ok.sum() > 0.8 * m.sum():
            r[i] = np.corrcoef(aa[ok], b[m][ok])[0, 1]
    if np.all(np.isnan(r)):
        return np.nan, np.nan, np.nan
    j = int(np.nanargmax(r))
    f = 0.0
    if 0 < j < lags.size - 1 and np.all(np.isfinite(r[j - 1:j + 2])):
        d = r[j - 1] - 2 * r[j] + r[j + 1]
        f = 0.0 if d == 0 else 0.5 * (r[j - 1] - r[j + 1]) / d
    r0 = r[MAX_LAG]
    return float(lags[j] + f), float(r[j]), float(r0)


def main(run, room):
    base = RUNS / run
    meas, tm = load_meas(run)
    grid = np.arange(-30, 3601, dtype=float)
    rows = []
    from ledsa_h2_config import stack_channel, stack_dirs           # Kameras/Kanal laut STACKS (F2, F2K, ...)
    ch = stack_channel(run, room)
    for sub in stack_dirs(run, room):
        cam = sub.name.split("_")[1]
        for f in result_files(sub, ch, "sum_col_val"):
            arr = int(f.stem.rsplit("_", 1)[1])
            g, prof = load_ledsa(f, ch)
            for col, h, typ in INSTR[room]:
                if typ != "LEM" or col not in meas:
                    continue
                zc = min(prof, key=lambda z: abs(z - h))
                a = np.interp(grid, g, prof[zc], left=np.nan, right=np.nan)
                lem = np.interp(grid, tm, fp.mask_spikes(meas[col].to_numpy(float)), left=np.nan, right=np.nan)
                tau, r, r0 = best_lag(grid, a, lem)
                rows.append(dict(run=run, cam=cam, folder=sub.name, led_array=arr, z_lem_m=h, z_layer_m=round(zc, 3),
                                 tau_s=round(tau, 1), r_max=round(r, 4), r_at_0=round(r0, 4)))
    d = pd.DataFrame(rows)
    if d.empty:                     # z. B. F1 ab 12.08. 14:20 (LEM_1 nach F3 umgesetzt): keine LEM im Raum
        print(f"[--] {run} {room}: keine LEM im Raum -> keine Uhrpruefung")
        return
    out = base / "plots_h2" / f"clock_offset_{room}.csv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as fh:
        fh.write(f"# Uhrversatz-Kreuzkorrelation Einzelkamera-LEDSA vs. LEM (ledsa_h2_clock.py), Fenster {WIN} s; "
                 f"tau > 0: Kamerauhr geht vor, Versatz um +tau korrigieren\n")
        d.to_csv(fh, index=False)
    print(d.to_string(index=False))
    for cam, g in d.groupby("cam"):
        print(f"{cam}: tau Median {g.tau_s.median():+.1f} s (Spanne {g.tau_s.min():+.1f} ... {g.tau_s.max():+.1f}), "
              f"r_max Median {g.r_max.median():.3f}")
    print(f"[ok] {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
