# Diagnose Sockel, 2026-11-25; siehe README.md hier.
# Test einer Strahl-Maske: Strahl ungueltig, wenn Sockel-Sprung der LED > 3 x Median der Leiste und farbg < PED_SNR x Sprung.
# Anteil ungueltiger Weglaenge je Schicht im Plateau (Median ueber Bilder) -> welche Schichten sperrt die Maske (> 0,5)?
import sys
from pathlib import Path
import numpy as np, pandas as pd
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
import ledsa_h2_saturation as S
for PED_SNR in (10,):
    for run in ("H2_b30_220_300_R2", "H2_b30_220_300_R3", "H2_uvcb_220_300_R2", "H2_nhep_220_600_R2"):
        s, work = S.ray_table(run, "B1")
        q = s[(s.t_exp > 0) & (s.t_exp <= 1900)].sort_values("t_exp")
        jit = q.groupby("led_id").ped.apply(lambda v: np.std(np.diff(v.to_numpy())) / np.sqrt(2))
        hdr = [l for l in open(next((work / "analysis" / "extinction_coefficients" / "linear" / "farbg_sum_col_val").glob("*array_0.csv")), encoding="utf-8") if l.startswith("#")]
        zc = np.array([float(x) for x in next(l for l in hdr if "Layer_center" in l).split(",")[1:]])
        for arr in (0, 1):
            ids = np.loadtxt(work / "analysis" / f"led_array_indices_{arr:03d}.csv", dtype=int)[::-1]
            A = np.loadtxt(work / f"led_array_{arr}_distances_per_layer.txt")
            j = jit.reindex(ids)
            anom = (j > 3 * j.median()).to_numpy()
            for win, (t0, t1) in (("Plateau", (1200, 1900)), ("dichtester Abschnitt", (None, None))):
                if t1 is None:
                    q2 = q.assign(Tr=q["sum"] / q.sum0, tb=q.t_exp // 60)
                    tb = q2.groupby("tb")["Tr"].median().idxmin()
                    p = q2[q2.tb == tb]
                else:
                    p = q[(q.t_exp >= t0) & (q.t_exp <= t1)]
                F = p.pivot(index="t_exp", columns="led_id", values="farbg").reindex(columns=ids).to_numpy()
                bad = anom[None, :] & (F < PED_SNR * j.to_numpy()[None, :])
                frac = np.median((bad.astype(float) @ A) / (np.ones_like(F) @ A), axis=0)
                blk = zc[frac > 0.5]
                print(f"{run} B1 Array {arr} {win}: ungueltige Strahlen Median {np.median(bad.sum(1)):.0f}; Schichten > 0,5: "
                      f"{', '.join(f'{z:.2f}' for z in blk) or '-'}; max Anteil {frac.max():.2f} bei {zc[frac.argmax()]:.2f} m")
