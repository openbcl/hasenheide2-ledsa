# Diagnose Fremdlicht (2026-11-26): je Kamera Bilder, in denen (fast) alle LEDs dunkel sind (> 95 % mit
# farbg/farbg0 < 0,02: LED aus, verdeckt oder dichter Rauch). Dort ist farbg = Rest-LED-Licht + (Umgebungslicht unter der
# Box - Bandlicht); ein Fernfeld-Sockel, der zu viel abzieht (Band heller als hinter den LEDs), zeigte sich als farbg < 0.
# Zusaetzlich Sockel-Stabilitaet vor der Zuendung (ped/ped0, p05/p95) und Sockelanteil an der Referenz.
# Aufruf: python dunkelbilder.py <ausgabeordner> -> dunkelbilder_kameras.csv, dunkelbilder_bilder.csv
import sys
from pathlib import Path

import numpy as np
import pandas as pd

L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
import ledsa_h2_saturation as S  # noqa: E402
from ledsa_h2_config import STACKS  # noqa: E402

out = Path(sys.argv[1])
cams = sorted({(run, cam) for (run, room), cs in STACKS.items() for cam in cs if (S.RUNS / run).exists()})
rows, dark = [], []
for run, cam in cams:
    s, work = S.ray_table(run, cam)
    sig = s.attrs["sigma"]
    s["tr"] = s.farbg / s.farbg0
    g = s.groupby("img_id").agg(t=("t_exp", "first"), frac_dark=("tr", lambda v: float((v < 0.02).mean())),
                                tr_med=("tr", "median"), farbg_med=("farbg", "median"), ped_med=("ped", "median"),
                                sum_med=("sum", "median"))
    ref = s.drop_duplicates("led_id")
    L0 = float(ref.farbg0.median())
    pre = s[s.t_exp < 0]
    pr = (pre.ped / pre.ped0).replace([np.inf, -np.inf], np.nan)
    dk = g[g.frac_dark > 0.95]
    for i, r in dk.iterrows():
        dark.append(dict(run=run, cam=cam, pos=work.name, img_id=i, **r.to_dict(), farbg_over_L0=r.farbg_med / L0,
                         farbg_over_sigma=r.farbg_med / sig if np.isfinite(sig) else np.nan))
    rows.append(dict(run=run, cam=cam, pos=work.name, n_img=len(g), n_dark=len(dk),
                     t_dark=f"{dk.t.min():.0f}..{dk.t.max():.0f}" if len(dk) else "",
                     ped0_share=float((ref.ped0 / ref.sum0).median()), L0=L0, sigma=sig,
                     ped_pre_p05=float(pr.quantile(0.05)) if len(pr) else np.nan,
                     ped_pre_p95=float(pr.quantile(0.95)) if len(pr) else np.nan,
                     farbg_dark_over_L0=float(dk.farbg_med.median() / L0) if len(dk) else np.nan))
    print(rows[-1], flush=True)
pd.DataFrame(rows).to_csv(out / "dunkelbilder_kameras.csv", index=False, float_format="%.5g")
pd.DataFrame(dark).to_csv(out / "dunkelbilder_bilder.csv", index=False, float_format="%.5g")
print("[ok]")
