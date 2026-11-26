# Diagnose Sockel, 2026-11-25; siehe README.md hier.
# Invertierte Profile farbg vs sum_col_val im Plateau (roh aus LEDSA, ohne Maske), Pfad-Konsistenz A@k vs b
import sys
from pathlib import Path
import numpy as np, pandas as pd
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
import ledsa_h2_saturation as S
pd.set_option("display.width", 250)

def kfile(work, ref, arr):
    f = work / "analysis" / "extinction_coefficients" / "linear" / ref / \
        f"extinction_coefficients_linear_channel_1_{ref}_led_array_{arr}.csv"
    hdr = [l for l in open(f, encoding="utf-8") if l.startswith("#")]
    zc = np.array([float(x) for x in next(l for l in hdr if "Layer_center" in l).split(",")[1:]])
    d = pd.read_csv(f, comment="#", header=None)
    return d.iloc[:, 0].to_numpy(), d.iloc[:, 1:].to_numpy(float), zc

for run in ("H2_b30_220_300_R2", "H2_b30_220_300_R3", "H2_uvcb_220_300_R2"):
    s, work = S.ray_table(run, "B1")
    for arr in (0,):
        t, kF, zc = kfile(work, "farbg_sum_col_val", arr)
        t2, kS, _ = kfile(work, "sum_col_val", arr)
        assert np.allclose(t, t2)
        pl = (t >= 1200) & (t <= 1900)
        mF, mS = np.median(kF[pl], 0), np.median(kS[pl], 0)
        sdF = np.std(kF[pl], 0) / np.sqrt(pl.sum())     # Standardfehler des Mittels (unkorreliert angenommen)
        print(f"\n==== {run} B1 Array {arr}: {pl.sum()} Bilder im Plateau")
        out = pd.DataFrame(dict(z=zc, kF=mF, kS=mS, d_pct=100 * (mS / mF - 1), sd_img_F_pct=100 * np.std(kF[pl], 0) / mF,
                                kF_minus_kS=mF - mS))
        print(out.iloc[8:].round(4).to_string(index=False))
        # Pfad-Konsistenz: A (Strahlen x Schichten) @ k gegen gemessenes b je Strahl (Median im Plateau)
        ids = np.loadtxt(work / "analysis" / f"led_array_indices_{arr:03d}.csv", dtype=int)[::-1]
        A = np.loadtxt(work / f"led_array_{arr}_distances_per_layer.txt")
        p = s[(s.t_exp >= 1200) & (s.t_exp <= 1900)]
        b = p.assign(bS=-np.log(p["sum"] / p.sum0), bF=-np.log((p.farbg / p.farbg0).where(p.farbg > 0))) \
             .groupby("led_id")[["bS", "bF"]].median().reindex(ids)
        rF, rS = A @ mF - b.bF.to_numpy(), A @ mS - b.bS.to_numpy()
        print(f"  Residuum A@k - b (Median |.|): farbg {np.nanmedian(np.abs(rF)):.3f}, sum {np.nanmedian(np.abs(rS)):.3f}; "
              f"b Median farbg {b.bF.median():.3f}, sum {b.bS.median():.3f}; Pfadsumme sum(A@k) farbg/sum "
              f"{np.nansum(A @ mF) / np.nansum(A @ mS):.4f}, gemessen {b.bF.sum() / b.bS.sum():.4f}")
