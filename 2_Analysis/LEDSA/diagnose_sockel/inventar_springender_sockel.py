# Diagnose Sockel, 2026-11-25; siehe README.md hier.
# Inventar aller Kameras: LEDs mit stark schwankendem Fernfeld-Sockel (Streuung je Bild > 3 x Median der
# Leiste, 0-1900 s) und ihr moeglicher Einfluss: Sockel-Streuung relativ zum LED-Signal im dichtesten Abschnitt
import sys
from pathlib import Path
import numpy as np, pandas as pd
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
import ledsa_h2_saturation as S
from ledsa_h2_config import STACKS
pd.set_option("display.width", 250)
rows = []
cams = sorted({(run, cam) for (run, room), cs in STACKS.items() for cam in cs if (L / "runs" / run).exists()})
for run, cam in cams:
    s, work = S.ray_table(run, cam)
    co = pd.read_csv(work / "analysis" / "led_search_areas_with_coordinates.csv", comment="#", header=None,
                     names=["led_id", "px", "py", "x", "y", "z", "w", "h"]).set_index("led_id")
    p = s[(s.t_exp > 0) & (s.t_exp <= 1900)]
    # Sprung von Bild zu Bild (unempfindlich gegen den langsamen Verlauf des Sockels im Brand)
    sd = p.sort_values("t_exp").groupby("led_id").ped.apply(lambda v: np.std(np.diff(v.to_numpy())) / np.sqrt(2))
    # dichtester Abschnitt: 60-s-Fenster mit kleinstem Median S/S0
    p = p.assign(Tr=p["sum"] / p.sum0, tb=(p.t_exp // 60))
    tbm = p.groupby("tb")["Tr"].median().idxmin()
    Smin = p[p.tb == tbm].groupby("led_id")["sum"].median()
    for arr in (0, 1):
        f = work / "analysis" / f"led_array_indices_{arr:03d}.csv"
        if not f.exists():
            continue
        ids = np.loadtxt(f, dtype=int)
        d = sd.reindex(ids)
        bad = d[d > 3 * d.median()]
        rel = (bad / Smin.reindex(bad.index)).max() if len(bad) else np.nan
        zz = co.loc[bad.index, "z"] if len(bad) else pd.Series(dtype=float)
        rows.append(dict(run=run, cam=cam, pos=work.name.rsplit("_", 1)[0], arr=arr, n_led=len(ids), n_bad=len(bad),
                         z_bad=(f"{zz.min():.2f}-{zz.max():.2f}" if len(bad) else ""), sd_median=d.median(),
                         sd_bad_max=bad.max() if len(bad) else np.nan, t_dichtest=int(tbm * 60),
                         T_dichtest=p[p.tb == tbm]["Tr"].median(), sd_bad_rel_S=rel))
    print(f"{run} {work.name}: {sum(r['n_bad'] for r in rows[-2:])} auffaellig", flush=True)
d = pd.DataFrame(rows)
d.to_csv(Path(sys.argv[1]) / "ped_noisy_inventory.csv", index=False, float_format="%.4g")
print(d.round(4).to_string(index=False))
