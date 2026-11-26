# -*- coding: utf-8 -*-
r"""Leserauschen der LED-Box-Summe je Lauf und Kamera (fuer die Gueltigkeitsmaske, METHODS.md, Gültigkeitsmaske).

LEDSA 0.12.0 schrieb je LED und Bild noise_sum_col_value = Rauschen der Box-Summe aus dem optischen Schwarz (linker,
abgedeckter Sensorrand, ausgelesen mit dem Bild): Standardabweichung der Pixel je Bayer-Farbe x Skalierung auf den
Weissbereich (image_reading._optical_black_statistics, _pixel_read_noise), quadratisch ueber die Kanalpixel der Box
summiert. 0.13.0 hat die Spalte entfernt. Im 0.12.0-Test (02./11.11.) war sie je LED ueber den Lauf praktisch konstant
(Variationskoeffizient 0,7-1,3 %, Referenz und Rauch gleich; B1 ~25, J1 ~27 Zaehlwerte) -> hier einmal je Lauf und
Kamera aus den Referenzbildern bestimmt, mit derselben Formel:
    sigma_sum = sqrt( sum_c n_c (sigma_c s_c)^2 ),  s_c = Weiss / (Weiss - Schwarz_c),
n_c = Pixel der Bayer-Farbe c in der 2R x 2R-Box (Gruen: zwei Farben mit je R^2, Rot/Blau R^2).
Kameras ohne optisches Schwarz (linker Rand < 8 px, wie LEDSA MIN_OPTICAL_BLACK_WIDTH; Nikon B4) -> NaN; dort gilt
das U_B-Kriterium (METHODS.md §6.2).
Bilder: ref_img_indices aus config_analysis.ini (sonst die ersten 10 Analysebilder), aus dem Bildarchiv (ledsa_paths) bzw.
LEDSA_IMG_CACHE. Ausgabe: Zeile je (Lauf, Kamera) in inventory/ledsa_read_noise.csv (vorhandene Zeilen ersetzt).
Aufruf (Conda-Env ledsa, rawpy): python ledsa_h2_noise.py <Lauf> <Kamera> [<Kamera> ...]
"""
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rawpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ledsa_h2_config import cam_channel          # noqa: E402
from ledsa_h2_saturation import radius, workdir   # noqa: E402
from ledsa_paths import w_path                    # noqa: E402

OUT = HERE / "inventory" / "ledsa_read_noise.csv"
MIN_OPTICAL_BLACK_WIDTH = 8                       # wie LEDSA 0.12.0/0.13.0 image_reading
N_FALLBACK = 10


def optical_black(path):
    """Je Bayer-Farbe (Index wie raw_colors) Standardabweichung des optischen Schwarz und Skalierung; None ohne Rand."""
    with rawpy.imread(str(path)) as raw:
        sz = raw.sizes
        if sz.left_margin < MIN_OPTICAL_BLACK_WIDTH:
            return None
        rows = np.s_[sz.top_margin:sz.top_margin + sz.height]
        m = raw.raw_image[rows, :sz.left_margin].astype(np.float64)
        col = raw.raw_colors[rows, :sz.left_margin]
        n_col = int(raw.raw_colors_visible.max()) + 1
        mean = np.array([m[col == c].mean() for c in range(n_col)])
        std = np.array([m[col == c].std() for c in range(n_col)])
        white = float(raw.white_level)
    return std, white / (white - mean)


def channel_colors(ch):
    """Bayer-Farben des LEDSA-Kanals (raw_colors: 0 R, 1 G, 2 B, 3 G2; Kanal 1 = beide Gruen)."""
    return (1, 3) if ch == 1 else (ch,)


def noise(run, cam):
    ra, work = workdir(run, cam)
    R, ch = radius(work), cam_channel(run, cam)
    info = pd.read_csv(work / "analysis" / "image_infos_analysis.csv")
    info.columns = ["img_id", "name", "time", "t_exp"]
    ca = work / "config_analysis.ini"
    m = re.search(r"ref_img_indices = ([\d ]+)\s*$", ca.read_text(encoding="utf-8"), re.M) if ca.exists() else None
    ids = [int(v) for v in m.group(1).split()] if m else info.img_id.head(N_FALLBACK).tolist()
    cache = os.environ.get("LEDSA_IMG_CACHE")
    base = Path(cache) / run / Path(ra.folder_w).name if cache else None
    vals = []
    for name in info.set_index("img_id").loc[ids, "name"]:
        p = base / name if base is not None else w_path(f"{ra.folder.replace('/', chr(92))}\\{name}")
        r = optical_black(p)
        if r is None:
            break
        std, scale = r
        vals.append(np.sqrt(sum(R * R * (std[c] * scale[c]) ** 2 for c in channel_colors(ch))))
    v = np.array(vals)
    row = dict(run=run, cam=cam, channel=ch, radius_px=R, n_img=len(v),
               sigma_sum=float(v.mean()) if len(v) else np.nan,
               cv=float(v.std() / v.mean()) if len(v) > 1 else np.nan,
               optical_black=len(v) > 0)
    print(f"  {run} {cam}: Kanal {ch}, R {R}, {len(v)} Bilder, sigma_sum "
          + (f"{row['sigma_sum']:.2f} (Variationskoeffizient {row['cv']:.3f})" if len(v) else "- (kein optisches Schwarz)"))
    return row


def main(run, *cams):
    rows = [noise(run, c) for c in cams]
    new = pd.DataFrame(rows)
    old = pd.read_csv(OUT, comment="#") if OUT.exists() else pd.DataFrame(columns=new.columns)
    keep = old[~old.set_index(["run", "cam"]).index.isin(new.set_index(["run", "cam"]).index)]
    d = pd.concat([keep, new], ignore_index=True).sort_values(["run", "cam"])
    with open(OUT, "w", encoding="utf-8", newline="") as fh:
        fh.write("# ledsa_h2_noise.py: Leserauschen der Box-Summe (optisches Schwarz, Formel LEDSA 0.12.0), Mittel ueber die "
                 "Referenzbilder; NaN = kein optisches Schwarz\n")
        d.to_csv(fh, index=False, float_format="%.4g")
    print(f"[ok] {OUT}")


if __name__ == "__main__":
    main(*sys.argv[1:])
