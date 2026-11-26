# Diagnose 2026-11-25 (LEDSA im dichten Rauch, Fernfeld-Baender); README.md hier. Aufruf: python kklassen.py <ausgabeordner>
# Punkt 1/2: LEDSA/LEM in k-Klassen der LEM (0.13.0-Stand), je Lauf, Raum, Quelle, Array, LEM-Hoehe, Groesse
# (farbg / sum) und Phase (Anstieg bis LEM-Spitze / danach bis Lueftung). LEM roh und LEM - R_lo bzw. - f_lo (Fouling,
# wie ledsa_h2_fouling). Verhaeltnis je Klasse = Summe LEDSA / Summe LEM ueber gueltige 1-s-Werte (beide gueltig).
import sys
from pathlib import Path
import numpy as np, pandas as pd
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
import ledsa_h2_fouling as F
import ledsa_h2_profiles as P
from ledsa_h2_config import STACKS, REF_MAIN
BINS = [0.1, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0]
res = pd.read_csv(F.RES)
rows = []
sm = lambda v: pd.Series(v).rolling(11, center=True, min_periods=6).mean().to_numpy()
for (run, room), cams in sorted(STACKS.items()):
    if not (P.RUNS / run).exists():
        continue
    meas, tm = P.load_meas(run)
    t_vent = F.t_vent_of(run)
    rr = res[(res.run == run) & ~res.flag_artifact.astype(bool) & ~res.flag_no_plateau.astype(bool)]
    for ref in (REF_MAIN, "sum_col_val"):
        for (label, arr), ((grid, prof), _, sub) in P.collect(P.RUNS / run, room, ref).items():
            for col, h, typ in [i for i in P.instr(room, meas) if i[2] == "LEM"]:
                dev = col.replace("Extinction ", "").replace(" (1/m)", "")
                r = rr[rr.device == dev]
                R_lo = max(float(r.resid_prewipe_1pm.iloc[0]), 0.0) if len(r) else np.nan
                k_raw = meas[col].to_numpy(float)
                lem = np.interp(grid, tm, sm(P.lem_filter(k_raw)))
                f_lo = np.interp(grid, tm, F.fouling_curve(tm, k_raw, t_vent, R_lo)) if np.isfinite(R_lo) else np.full_like(grid, np.nan)
                zc = min(prof, key=lambda zz: abs(zz - h))
                v = sm(prof[zc])
                win = (grid >= 30) & (grid <= t_vent)
                ok = win & np.isfinite(lem) & np.isfinite(v)
                tpk = grid[win & np.isfinite(lem)][np.nanargmax(lem[win & np.isfinite(lem)])]
                kind = ("stack" if sub.startswith("stacked") else
                        "kasten" if sub.split("_")[0] in ("F2LL", "F2LU") else
                        "single" if label == "single camera" else "pair_cam")
                for phase, pm in (("rise", grid <= tpk), ("after", grid > tpk)):
                    for lo, hi in zip(BINS[:-1], BINS[1:]):
                        m = ok & pm & (lem >= lo) & (lem < hi)
                        if m.sum() < 20:
                            continue
                        rows.append(dict(run=run, fuel=run.split("_")[1], room=room, source=sub, kind=kind, arr=arr,
                                         ref=ref, z=h, phase=phase, k_lo=lo, n=int(m.sum()),
                                         ratio_raw=v[m].sum() / lem[m].sum(),
                                         ratio_flo=v[m].sum() / (lem[m] - f_lo[m]).sum(),
                                         ratio_Rlo=v[m].sum() / (lem[m] - R_lo).sum(), R_lo=R_lo,
                                         t_med=float(np.median(grid[m]))))
d = pd.DataFrame(rows)
d.to_csv(Path(sys.argv[1]) / "kklassen.csv", index=False, float_format="%.4f")
print(len(d), "Zeilen")
