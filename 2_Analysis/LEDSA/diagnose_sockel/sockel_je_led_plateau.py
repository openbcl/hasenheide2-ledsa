# Diagnose Sockel, 2026-11-25; siehe README.md hier.
# Sockel je Strahl im Plateau, b30_220_300_R2/R3 F2L B1 (zum Vergleich uvcb_220_300_R2 B1)
import sys
from pathlib import Path
import numpy as np, pandas as pd
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
import ledsa_h2_saturation as S
pd.set_option("display.width", 220)

def per_led(run, cam, t0=1200, t1=1900):
    s, work = S.ray_table(run, cam)
    co = pd.read_csv(work / "analysis" / "led_search_areas_with_coordinates.csv", comment="#", header=None,
                     names=["led_id", "px", "py", "x", "y", "z", "w", "h"])
    arr = {}
    for a in (0, 1):
        for i in np.loadtxt(work / "analysis" / f"led_array_indices_{a:03d}.csv", dtype=int):
            arr[i] = a
    p = s[(s.t_exp >= t0) & (s.t_exp <= t1)].copy()
    g = p.groupby("led_id").agg(S=("sum", "median"), P=("ped", "median"), F=("farbg", "median"),
                                S0=("sum0", "first"), P0=("ped0", "first"), F0=("farbg0", "first"))
    g = g.join(co.set_index("led_id")[["z", "px", "py"]])
    g["arr"] = g.index.map(arr)
    g["TS"], g["TP"], g["TF"] = g.S / g.S0, g.P / g.P0, g.F / g.F0
    g["bS"], g["bF"] = -np.log(g.TS), -np.log(g.TF.where(g.TF > 0))
    g["p0"], g["p"] = g.P0 / g.S0, g.P / g.S
    g["snr"] = g.F / s.attrs["sigma"]
    return g.sort_values("z"), s.attrs["sigma"]

for run in ("H2_b30_220_300_R2", "H2_b30_220_300_R3", "H2_uvcb_220_300_R2"):
    g, sig = per_led(run, "B1")
    print(f"\n==== {run} B1  sigma {sig:.1f}")
    g["zbin"] = (g.z // 0.25) * 0.25
    agg = g[g.arr == 0].groupby("zbin").agg(n=("S", "size"), S0=("S0", "median"), P0=("P0", "median"),
        p0=("p0", "median"), TS=("TS", "median"), TP=("TP", "median"), TF=("TF", "median"), p=("p", "median"),
        bS=("bS", "median"), bF=("bF", "median"), snr=("snr", "median"))
    print(agg.round(4).to_string())
