# Diagnose Sockel, 2026-11-25; siehe README.md hier.
# Zeitverlauf des Sockels (Zaehlwerte je Box) fuer die auffaelligen LEDs gegen Nachbarn, b30_220_300_R2/R3 B1
import sys
from pathlib import Path
import numpy as np, pandas as pd
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
import ledsa_h2_saturation as S
pd.set_option("display.width", 250)
bins = [-300, 0, 60, 120, 200, 300, 450, 600, 900, 1200, 1500, 1900, 2100, 2400]
for run, leds in (("H2_b30_220_300_R2", [61, 45, 41, 37, 33, 25, 15]), ("H2_b30_220_300_R3", [61, 41, 37, 33, 25, 15])):
    s, work = S.ray_table(run, "B1")
    s = s[s.led_id.isin(leds)].copy()
    s["tb"] = pd.cut(s.t_exp, bins)
    print(f"\n==== {run} B1: Sockel P je Box, Median | Streuung je Zeitfenster (S0 ~ 7e4)")
    med = s.pivot_table(index="tb", columns="led_id", values="ped", aggfunc="median", observed=True)
    sd = s.pivot_table(index="tb", columns="led_id", values="ped", aggfunc="std", observed=True)
    Sm = s.pivot_table(index="tb", columns="led_id", values="sum", aggfunc="median", observed=True)
    out = med.round(0).astype("Int64").astype(str) + " | " + sd.round(0).astype("Int64").astype(str)
    out["S(LED %d)" % leds[2]] = Sm[leds[2]].round(0)
    print(out.to_string())
