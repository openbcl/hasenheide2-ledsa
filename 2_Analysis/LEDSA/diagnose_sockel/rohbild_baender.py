# Diagnose Sockel, 2026-11-25; siehe README.md hier.
# Fernfeld-Baender wie LEDSA (Zeile = Spalte 1 der Suchbereiche; Leiste entlang der Zeilen, Baender in den Spalten
# +-150..300 px, ohne Pixel < 150 px von einem LED-Zentrum), Pegel je Seite im Gruenkanal (Rohzaehlwerte - Schwarz),
# Ausschnitte. Aufruf: python rohbild_baender.py <img_dir> <outdir> <img> ...
import sys
from pathlib import Path
import numpy as np, rawpy
from scipy.spatial import cKDTree
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sa = np.loadtxt(L / "runs" / "H2_b30_220_300_R2" / "F2L_B1" / "analysis" / "led_search_areas.csv", delimiter=",", comments="#")
D, out = Path(sys.argv[1]), Path(sys.argv[2])
centers = sa[:, 1:3]
tree = cKDTree(centers)
R, IN, OUT = 8, 150, 300
LEDS = [61, 45, 41, 37, 33, 25, 15, 117]

def band_pix(led):
    r0, c0 = int(sa[led, 1]), int(sa[led, 2])
    t = np.arange(-R, R); s = np.arange(IN, OUT)
    res = []
    for sg in (-1, 1):
        rr, cc = np.meshgrid(r0 + t, c0 + sg * s, indexing="ij")
        rr, cc = rr.ravel(), cc.ravel()
        dist, _ = tree.query(np.column_stack((rr, cc)))
        k = dist >= IN
        res.append((rr[k], cc[k]))
    return res

for name in sys.argv[3:]:
    with rawpy.imread(str(D / name)) as raw:
        im = raw.raw_image_visible.astype(float)
        col = raw.raw_colors_visible
    im -= 511
    gm = (col == 1) | (col == 3)
    txt = []
    for led in LEDS:
        lv = []
        for rr, cc in band_pix(led):
            g = gm[rr, cc]
            lv.append((im[rr, cc][g].mean(), g.sum()))
        txt.append(f"{led}: L {lv[0][0]:6.2f} ({lv[0][1]}) R {lv[1][0]:6.2f} ({lv[1][1]})")
    print(name, " | ".join(txt), flush=True)
    r41, c41 = int(sa[41, 1]), int(sa[41, 2])
    r0, r1, q0, q1 = r41 - 400, r41 + 400, c41 - 450, c41 + 450
    crop = im[r0:r1, q0:q1]
    g = np.where(gm[r0:r1, q0:q1], crop, np.nan)
    B = 2
    gd = np.nanmean(g.reshape(crop.shape[0] // B, B, crop.shape[1] // B, B), axis=(1, 3))
    hi = np.nanpercentile(gd, 99.0)
    fig, ax = plt.subplots(figsize=(6, 5.4))
    ax.imshow(np.clip(gd / hi, 0, 1) ** 0.4, cmap="gray", extent=(q0, q1, r1, r0))
    for led in LEDS[:-1]:
        for (rr, cc), colr in zip(band_pix(led), ("r", "y")):
            if len(rr):
                ax.plot(cc, rr, ",", color=colr, alpha=0.15)
        ax.text(q0 + 5, sa[led, 1], str(led), color="c", fontsize=6, va="center")
    ax.plot(centers[:, 1], centers[:, 0], "c.", ms=1)
    ax.set_xlim(q0, q1); ax.set_ylim(r1, r0)
    ax.set_title(f"{name}: 99%-Wert {hi:.0f}", fontsize=8)
    fig.savefig(out / f"crop_{name[:-4]}.png", dpi=140, bbox_inches="tight")
    plt.close(fig)
