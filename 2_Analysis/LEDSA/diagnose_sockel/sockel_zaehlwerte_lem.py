# Diagnose Sockel, 2026-11-25; siehe README.md hier.
# Sockel je LED in Zaehlwerten (Plateau), Stabilitaet, Bildlage; LEM-Form 1,5/1,9/2,3 m
import sys
from pathlib import Path
import numpy as np, pandas as pd
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
import ledsa_h2_saturation as S
pd.set_option("display.width", 250)

for run in ("H2_b30_220_300_R2", "H2_b30_220_300_R3"):
    s, work = S.ray_table(run, "B1")
    co = pd.read_csv(work / "analysis" / "led_search_areas_with_coordinates.csv", comment="#", header=None,
                     names=["led_id", "px", "py", "x", "y", "z", "w", "h"]).set_index("led_id")
    ids0 = set(np.loadtxt(work / "analysis" / f"led_array_indices_000.csv", dtype=int))
    p = s[(s.t_exp >= 1200) & (s.t_exp <= 1900) & s.led_id.isin(ids0)]
    n = p.img_id.nunique()
    g = p.groupby("led_id").agg(S=("sum", "median"), P=("ped", "median"), P_sd=("ped", "std"), S_sd=("sum", "std"),
                                P0=("ped0", "first"), S0=("sum0", "first")).join(co[["z", "px", "py"]])
    g["P_se"] = g.P_sd / np.sqrt(n)
    g["dB"] = -np.log((g.S - g.P) / (g.S0 - g.P0)) + np.log(g.S / g.S0)
    g = g.sort_values("z")
    sel = g[(g.z > 1.3) & (g.z < 2.45)]
    print(f"\n==== {run} B1 Array 0, Plateau {n} Bilder, sigma {s.attrs['sigma']:.1f} (Zaehlwerte je Box)")
    print(sel[["z", "px", "py", "S0", "P0", "S", "S_sd", "P", "P_sd", "P_se", "dB"]].round(3).iloc[::2].to_string())
    # vor der Zuendung: Sockel-Rauschen ohne Rauch
    q = s[(s.t_exp < 0) & s.led_id.isin(ids0)].groupby("led_id").ped.agg(["median", "std"])
    print(f"  vor Zuendung: Sockel-Streuung je Bild Median {q['std'].median():.1f}; im Plateau {g.P_sd.median():.1f}; "
          f"Box-Summe im Plateau Streuung {g.S_sd.median():.1f}")

m = pd.read_csv(L / "inventory" / "ledsa_method_sensitivity.csv", comment="#")
m = m[(m.variante == "c ohne Sockelabzug") & m.run.isin(["H2_b30_220_300_R2", "H2_b30_220_300_R3"]) & (m.room == "F2")]
print("\nLEDSA/LEM Plateau, farbg (std) und sum_col_val (ohne Sockel):")
print(m.pivot_table(index=["run", "source", "led_array"], columns="z_lem_m", values=["ratio_plateau_std", "ratio_plateau"]).round(3).to_string())
