# -*- coding: utf-8 -*-
r"""Pruefung: (1) liegt der LEDSA-bgsub-Ring (2 px Rand der 16-px-Box) im LED-Lichthof? (2) wie gross ist ein additiver
Sockel neben dem Streifen (25-60 px quer, gleiche Zeilen) relativ zur Box-Summe, und was macht er mit T und k?
Box/Ring exakt wie LEDSA step_3 (data[r-R:r+R, c-R:c+R], Median der Pixel > 0 im 2-px-Rand). Jede 10. LED des geraden
Streifens; Bilder direkt aus dem Bildarchiv (ledsa_paths). k hier = mittleres k laengs des ganzen Strahls (keine Inversion), nur
zur Groessenordnung. Seitenstreifen-Sockel seit 2026-10-14 (abends) als Mittel ueber die Gruenpixel (Bayer-Maske)
inklusive der bei 0 geklemmten, wie ledsa_h2_saturation.side_bg (vorher Median der Pixel > 0, zu hoch); der Ring
bleibt wie LEDSA (Median der Pixel > 0), weil er LEDSAs bgsub beschreibt.
Aufruf (Conda-Env ledsa, PYTHONPATH = frueherer LEDSA-Stand), Referenzbild zuerst, z. B. (2026-10-14):
  python ledsa_h2_pedestal_check.py H2_uvcb_220_300_R2 F2L_B1 26-08-11\B1\260811_V2 8 DSC_0010.CR3,DSC_0090.CR3,DSC_0330.CR3
  python ledsa_h2_pedestal_check.py H2_uvcb_220_300_R2 F2U_J1 26-08-11\J1\V2 8 2C6A9927.CR3,2C6A0002.CR3,2C6A0242.CR3"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ledsa.core.image_reading import _read_img_array_from_raw_file
from ledsa_paths import w_path

run, cam, key, R = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4])
imgs = sys.argv[5].split(",")            # Referenz zuerst
work = Path(__file__).resolve().parent / "runs" / run / cam
co = pd.read_csv(work / "analysis" / "led_search_areas_with_coordinates.csv", comment="#", header=None)
co = co.iloc[:, [0, 1, 2, 3, 4, 5]]; co.columns = ["id", "row", "col", "x", "y", "z"]
arr = pd.read_csv(work / "analysis" / "led_array_indices_000.csv", header=None)[0]
co = co.set_index("id").loc[arr].reset_index()
co = co.iloc[::10]                                          # jede 10. LED des geraden Streifens
fd = work / "led_array_0_distances_per_layer.txt"           # erst nach -a vorhanden
if fd.exists():   # Zeilen = Indexdatei rueckwaerts (LEDSA); co ist in Dateireihenfolge -> umdrehen (bis 2026-10-14
    #               ohne Umdrehen: L vertauscht, k_meas/k_seite absolut um bis ~6 % falsch, Verhaeltnisse unberuehrt)
    dist = np.loadtxt(fd).sum(1)[::-1][::10]
else:                                                       # Summe ueber die Schichten = Abstand Kamera-LED
    pos = pd.read_csv(work.parents[2] / "setup" / "ledsa_camera_positions.csv", comment="#").set_index("position_id")
    cpos = pos.loc[cam.split("_")[0], ["x_m", "y_m", "z_m"]].to_numpy(float)
    dist = np.linalg.norm(co[["x", "y", "z"]].to_numpy(float) - cpos, axis=1)

res = {}
for name in imgs:
    a, fa = _read_img_array_from_raw_file(str(w_path(f"{key}\\{name}")), 1)
    g = (fa == 1) | (fa == 3)                                # Gruenpixel
    a = np.where(g, a, 0).astype(float)                      # wie read_channel_data_from_img (Kanal 1)
    rows = []
    for (_, q), L in zip(co.iterrows(), dist):
        r, c = int(q.row), int(q.col)
        box = a[r - R:r + R, c - R:c + R]
        m = np.ones(box.shape, bool); m[2:-2, 2:-2] = False
        ring = box[m]; ring = ring[ring > 0]
        n_g = int((box > 0).sum()) if name == imgs[0] else None
        sl = [np.s_[r - R:r + R, c + 25:c + 60], np.s_[r - R:r + R, c - 60:c - 25]]
        side = np.concatenate([a[s][g[s]] for s in sl])
        rows.append(dict(z=q.z, L=L, S=box.sum(), ring=np.median(ring), side=side.mean(), n_green=box.size // 2))
    res[name] = pd.DataFrame(rows)
r0 = res[imgs[0]]
print(f"{run} {cam}: Box {2*R} px, Gruenpixel je Box {r0.n_green.iloc[0]}")
print("Referenz: Ring-Median / Neben-Streifen-Median (= Lichthof-Anteil am Ring)")
print((r0.ring / r0.side).describe()[["min", "50%", "max"]].round(1).to_dict(), "Ring", r0.ring.median().round(0), "Seite", r0.side.median().round(1))
for name in imgs[1:]:
    d = res[name]
    T_meas = d.S / r0.S
    T_corr = (d.S - d.n_green * d.side) / (r0.S - r0.n_green * r0.side)
    T_ring = (d.S - d.n_green * d.ring).clip(lower=1) / (r0.S - r0.n_green * r0.ring)
    out = pd.DataFrame(dict(z=d.z.round(2), T_meas=T_meas.round(4), sockel_anteil=(d.n_green * d.side / d.S).round(3),
                            k_meas=(-np.log(T_meas) / d.L).round(3), k_seite=(-np.log(T_corr.clip(lower=1e-6)) / d.L).round(3)))
    out["k_seite/k_meas"] = (out.k_seite / out.k_meas).round(2)
    print(f"\n{name}: (k = mittleres k laengs des ganzen Strahls, nur zur Groessenordnung)")
    print(out.to_string(index=False))
