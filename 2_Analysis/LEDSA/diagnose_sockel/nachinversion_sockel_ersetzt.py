# Diagnose Sockel, 2026-11-25; siehe README.md hier.
# Nachinversion (LEDSA-Loeser: NNLS + Kruemmungsstrafe, lambda 0,5) im Plateau fuer
#   farbg (Kontrolle gegen LEDSA-Datei), sum_col_val, farbg mit ersetztem Sockel der auffaelligen LEDs
#   (Sockel je Bild linear entlang der Leiste aus den ruhigen Nachbarn; auffaellig = Streuung des Sockels im
#   Plateau > 3 x Median der Leiste)
import sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy.optimize import nnls
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
import ledsa_h2_saturation as S
pd.set_option("display.width", 250)
LAM = 0.5

def solve(A, T):
    n_l = A.shape[1]
    ok = np.isfinite(T) & (T > 0)
    b = -np.log(np.clip(T, 1e-10, 1.0))
    Lm = np.zeros((n_l - 2, n_l))
    for i in range(n_l - 2):
        Lm[i, i:i + 3] = (1, -2, 1)
    Aa = np.vstack((A * ok[:, None], np.sqrt(LAM) * Lm))
    ba = np.hstack((np.where(ok, b, 0.0), np.zeros(n_l - 2)))
    return nnls(Aa, ba, maxiter=5000)[0]

def kfile(work, ref, arr):
    f = work / "analysis" / "extinction_coefficients" / "linear" / ref / \
        f"extinction_coefficients_linear_channel_1_{ref}_led_array_{arr}.csv"
    hdr = [l for l in open(f, encoding="utf-8") if l.startswith("#")]
    zc = np.array([float(x) for x in next(l for l in hdr if "Layer_center" in l).split(",")[1:]])
    d = pd.read_csv(f, comment="#", header=None)
    return d.iloc[:, 0].to_numpy(), d.iloc[:, 1:].to_numpy(float), zc

rows = []
for run in ("H2_b30_220_300_R2", "H2_b30_220_300_R3"):
    s, work = S.ray_table(run, "B1")
    co = pd.read_csv(work / "analysis" / "led_search_areas_with_coordinates.csv", comment="#", header=None,
                     names=["led_id", "px", "py", "x", "y", "z", "w", "h"]).set_index("led_id")
    p = s[(s.t_exp >= 1200) & (s.t_exp <= 1900)]
    for arr in (0, 1):
        ids = np.loadtxt(work / "analysis" / f"led_array_indices_{arr:03d}.csv", dtype=int)[::-1]
        A = np.loadtxt(work / f"led_array_{arr}_distances_per_layer.txt")
        P = p.pivot(index="t_exp", columns="led_id", values="ped").reindex(columns=ids)
        Sm = p.pivot(index="t_exp", columns="led_id", values="sum").reindex(columns=ids)
        ref = s.drop_duplicates("led_id").set_index("led_id").reindex(ids)
        sd = P.std()
        bad = sd > 3 * sd.median()
        z = co.loc[ids, "z"].to_numpy()
        # Sockel der auffaelligen LEDs je Bild aus den ruhigen entlang z interpolieren
        Pc = P.copy()
        good = ~bad.to_numpy()
        order = np.argsort(z[good])
        for ti in range(len(P)):
            Pc.iloc[ti, ~good] = np.interp(z[~good], z[good][order], P.iloc[ti].to_numpy()[good][order])
        # Referenz: Sockel der auffaelligen LEDs in den Referenzbildern ebenso ersetzen
        P0c = ref.ped0.to_numpy().copy()
        P0c[~good] = np.interp(z[~good], z[good][order], ref.ped0.to_numpy()[good][order])
        Tf = (Sm - P) / (ref.sum0 - ref.ped0).to_numpy()
        Ts = Sm / ref.sum0.to_numpy()
        Tc = (Sm - Pc) / (ref.sum0.to_numpy() - P0c)
        kf = np.array([solve(A, r) for r in Tf.to_numpy()])
        ks = np.array([solve(A, r) for r in Ts.to_numpy()])
        kc = np.array([solve(A, r) for r in Tc.to_numpy()])
        t, kL, zc = kfile(work, "farbg_sum_col_val", arr)
        kL = kL[(t >= 1200) & (t <= 1900)]
        print(f"\n==== {run} B1 Array {arr}: auffaellige LEDs {list(np.array(ids)[~good])} (z {z[~good].min():.2f}-{z[~good].max():.2f} m), "
              f"Sockel-Streuung {sd[bad].min():.0f}-{sd[bad].max():.0f} gegen Median {sd.median():.1f}")
        out = pd.DataFrame(dict(z=zc, LEDSA_farbg=np.median(kL, 0), nach_farbg=np.median(kf, 0), nach_sum=np.median(ks, 0),
                                nach_farbg_korr=np.median(kc, 0)))
        print(out.round(3).to_string(index=False))
        for zl in (1.5, 1.9, 2.3):
            j = int(np.argmin(np.abs(zc - zl)))
            rows.append(dict(run=run, arr=arr, z=zl, farbg=out.nach_farbg[j], sum=out.nach_sum[j], farbg_korr=out.nach_farbg_korr[j]))
r = pd.DataFrame(rows)
r["sum/farbg"] = r["sum"] / r.farbg
r["korr/farbg"] = r.farbg_korr / r.farbg
r["korr/sum"] = r.farbg_korr / r["sum"]
print("\nSchicht naechst der LEM-Hoehe (Plateau-Median):")
print(r.round(3).to_string(index=False))
