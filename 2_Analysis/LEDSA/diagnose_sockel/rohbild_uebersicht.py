# Diagnose Sockel, 2026-11-25; siehe README.md hier.
import sys, numpy as np, rawpy
from pathlib import Path
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sa = np.loadtxt(L / "runs" / "H2_b30_220_300_R2" / "F2L_B1" / "analysis" / "led_search_areas.csv", delimiter=",", comments="#")
with rawpy.imread(sys.argv[1]) as raw:
    im = raw.raw_image_visible.astype(float) - 511
    col = raw.raw_colors_visible
g = np.where((col == 1) | (col == 3), im, np.nan)
B = 8
h, w = im.shape[0] // B, im.shape[1] // B
d = np.nanmean(g[:h * B, :w * B].reshape(h, B, w, B), axis=(1, 3))
v = np.clip(d / np.nanpercentile(d, 99.9), 0, 1) ** 0.35
fig, ax = plt.subplots(figsize=(9, 6))
ax.imshow(v, cmap="gray", extent=(0, w * B, h * B, 0))
ax.plot(sa[:, 1], sa[:, 2], "r.", ms=1, label="(x=Sp.1, y=Sp.2)")
ax.plot(sa[:, 2], sa[:, 1], "c.", ms=1, label="(x=Sp.2, y=Sp.1)")
ax.legend(fontsize=6)
fig.savefig(sys.argv[2], dpi=130, bbox_inches="tight")
