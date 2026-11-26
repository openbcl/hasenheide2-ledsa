# Diagnose 2026-11-25 (LEDSA im dichten Rauch, Fernfeld-Baender); README.md hier. Aufruf: python snrklassen.py <ausgabeordner>
# Punkt 2: LEDSA/LEM (Einzelkamera-Profile) gegen das Rest-Signal des Strahls zur LED auf LEM-Hoehe in Einheiten des
# Kamerarauschens (farbg / sigma_Kamera) und gegen T = farbg/farbg0; nach der LEM-Spitze bis zur Lueftung.
import sys
from pathlib import Path
import numpy as np, pandas as pd
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
import ledsa_h2_fouling as F
import ledsa_h2_profiles as P
import ledsa_h2_saturation as S
from ledsa_h2_config import STACKS, REF_MAIN
SB = [-1e9, 1, 2, 3, 5, 7, 10, 15, 20, 30, 50, 100, 1e9]   # unter 3 sigma: nur wo die Schicht trotzdem gilt
res = pd.read_csv(F.RES)
sm = lambda v: pd.Series(v).rolling(11, center=True, min_periods=6).mean().to_numpy()
rows = []
for (run, room), cams in sorted(STACKS.items()):
    if not (P.RUNS / run).exists() or (len(sys.argv) > 2 and sys.argv[2] not in run):   # optional Filter, z. B. b30
        continue
    meas, tm = P.load_meas(run)
    t_vent = F.t_vent_of(run)
    rr = res[(res.run == run) & ~res.flag_artifact.astype(bool) & ~res.flag_no_plateau.astype(bool)]
    sets = P.collect(P.RUNS / run, room, REF_MAIN)
    cache = {}
    for (label, arr), ((grid, prof), _, sub) in sets.items():
        if sub.startswith("stacked"):
            continue
        cam = sub.split("_")[1]
        if cam not in cache:
            s, work = S.ray_table(run, cam)
            cache[cam] = (s, work)
        s, work = cache[cam]
        sig = s.attrs.get("sigma", np.nan)
        if not np.isfinite(sig):
            continue
        co = pd.read_csv(work / "analysis" / "led_search_areas_with_coordinates.csv", comment="#", header=None,
                         names=["led", "px", "py", "x", "y", "z", "w", "h"]).set_index("led")
        ids = np.loadtxt(work / "analysis" / f"led_array_indices_{arr:03d}.csv", dtype=int)
        for col, h, typ in [i for i in P.instr(room, meas) if i[2] == "LEM"]:
            dev = col.replace("Extinction ", "").replace(" (1/m)", "")
            r = rr[rr.device == dev]
            R_lo = max(float(r.resid_prewipe_1pm.iloc[0]), 0.0) if len(r) else np.nan
            # LEDs dieses Arrays im Umkreis +-0,1 m um die LEM-Hoehe: Median-SNR je Bild
            near = [i for i in ids if abs(co.z[i] - h) <= 0.1]
            q = s[s.led_id.isin(near)].groupby("t_exp").agg(f=("farbg", "median"), f0=("farbg0", "median"))
            snr = np.interp(grid, q.index.to_numpy(float), (q.f / sig).to_numpy(float), left=np.nan, right=np.nan)
            lem = np.interp(grid, tm, sm(P.lem_filter(meas[col].to_numpy(float))))
            zc = min(prof, key=lambda zz: abs(zz - h))
            v = sm(prof[zc])
            win = (grid >= 30) & (grid <= t_vent) & np.isfinite(lem)
            tpk = grid[win][np.nanargmax(lem[win])]
            after = win & (grid > tpk) & np.isfinite(snr)
            kind = "kasten" if sub.split("_")[0] in ("F2LL", "F2LU") else ("single" if label == "single camera" else "pair_cam")
            for lo, hi in zip(SB[:-1], SB[1:]):
                m_all = after & (snr >= lo) & (snr < hi)
                m = m_all & np.isfinite(v)
                if m.sum() < 20:
                    continue
                rows.append(dict(run=run, fuel=run.split("_")[1], source=sub, kind=kind, arr=arr, z=h, snr_lo=lo,
                                 n=int(m.sum()), n_lem=int(m_all.sum()), k_lem=float(np.median(lem[m])),
                                 ratio_raw=v[m].sum() / lem[m].sum(), ratio_Rlo=v[m].sum() / (lem[m] - R_lo).sum()))
d = pd.DataFrame(rows)
d.to_csv(Path(sys.argv[1]) / "snrklassen.csv", index=False, float_format="%.4f")
pd.set_option("display.width", 250)
t = d.groupby(["kind", "snr_lo"]).agg(Rlo=("ratio_Rlo", "median"), raw=("ratio_raw", "median"),
                                       k_med=("k_lem", "median"), N=("ratio_raw", "count"), n=("n", "sum"))
print(t.round(3).unstack("kind").to_string())
t = d[d.fuel == "b30"].groupby(["kind", "snr_lo"]).agg(Rlo=("ratio_Rlo", "median"), k_med=("k_lem", "median"),
                                                      N=("ratio_raw", "count"))
print("--- nur b30"); print(t.round(3).unstack("kind").to_string())
