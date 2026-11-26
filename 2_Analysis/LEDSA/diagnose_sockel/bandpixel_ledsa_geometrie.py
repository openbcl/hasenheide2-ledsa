# Diagnose Sockel, 2026-11-25; siehe README.md hier.
# Pixelzahl der Fernfeld-Baender je LED und Seite mit LEDSAs build_farfield_geometry, gegen die Sockel-Streuung
# (Sprung von Bild zu Bild, 0-1900 s) aus den Schritt-3-Dateien. Laeuft im hh2-venv mit dem LEDSA-Export im Pfad.
import os, sys
from pathlib import Path
import numpy as np, pandas as pd
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
sys.path.insert(0, os.environ.get("LEDSA_EXPORT", "<LEDSA_0.13.0>"))   # LEDSA v0.13.0 (tools/env.sh)
from ledsa.data_extraction.farfield_background import build_farfield_geometry
import ledsa_h2_saturation as S
pd.set_option("display.width", 250)

def geometry(work, shape=(4000, 6000), radius=8, dist=(150, 300)):
    sa = np.loadtxt(work / "analysis" / "led_search_areas.csv", delimiter=",", comments="#").astype(int)
    arrays = [np.loadtxt(work / "analysis" / f"led_array_indices_{a:03d}.csv", dtype=int) for a in (0, 1)
              if (work / "analysis" / f"led_array_indices_{a:03d}.csv").exists()]
    geo = build_farfield_geometry(sa, arrays, shape, radius, dist)
    n = np.array([[len(p[0][0]), len(p[1][0])] if p is not None else [0, 0] for p in geo.pixels])
    return pd.DataFrame({"n_side0": n[:, 0], "n_side1": n[:, 1]}, index=sa[:, 0]), arrays

for run, cam in [("H2_b30_220_300_R2", "B1"), ("H2_b30_220_300_R3", "B1"), ("H2_nhep_220_600_R2", "B1"),
                 ("H2_uvcb_220_300_R2", "B1"), ("H2_nhep_220_600_R1", "J1")]:
    s, work = S.ray_table(run, cam)
    cfg = (work / "config.ini").read_text(encoding="utf-8")
    import re
    rad = int(re.search(r"search_area_radius = (\d+)", cfg).group(1))
    p = s[(s.t_exp > 0) & (s.t_exp <= 1900)].sort_values("t_exp")
    jit = p.groupby("led_id").ped.apply(lambda v: np.std(np.diff(v.to_numpy())) / np.sqrt(2))
    # Bildgroesse aus der ersten Schritt-1-Datei ist nicht abgelegt -> beide Kameratypen pruefen ueber die Lage
    g, arrays = geometry(work, radius=rad)
    g["n_min"] = g[["n_side0", "n_side1"]].min(axis=1)
    g["jitter"] = jit.reindex(g.index)
    for a, ids in enumerate(arrays):
        d = g.loc[ids]
        thin = d[(d.n_min > 0) & (d.n_min < 400)]
        med = d.jitter.median()
        print(f"{run} {cam} Array {a}: LEDs mit duenner Seite (1-399 Pixel, beide Farben): {len(thin)}; "
              f"Streuung Median {med:.1f}, dort Median {thin.jitter.median():.1f}; LEDs mit Streuung > 3 x Median: "
              f"{(d.jitter > 3 * med).sum()}, davon mit duenner Seite in +-7 LEDs: ", end="")
        pos = {i: k for k, i in enumerate(ids)}
        thin_pos = np.array([pos[i] for i in thin.index])
        hi = d.index[d.jitter > 3 * med]
        near = sum(1 for i in hi if len(thin_pos) and np.min(np.abs(thin_pos - pos[i])) <= 9)
        print(near)
        if run == "H2_b30_220_300_R2" and a == 0:
            print(d.iloc[20:50][["n_side0", "n_side1", "jitter"]].T.to_string())
