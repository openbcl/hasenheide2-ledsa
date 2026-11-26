# Diagnose 2026-11-25 (LEDSA im dichten Rauch, Fernfeld-Baender); README.md hier. Aufruf: python tauklassen.py <ausgabeordner>
# Punkt 2: LEDSA/LEM gegen die optische Dicke tau = k_LEM x Weglaenge (Kamera -> LED auf LEM-Hoehe), nach der
# LEM-Spitze bis zur Lueftung; Hauptgroesse und sum. Stapel: Weglaenge = Mittel der beiden Kameras.
import re, sys
from pathlib import Path
import numpy as np, pandas as pd
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
import ledsa_h2_fouling as F
import ledsa_h2_profiles as P
from ledsa_h2_config import STACKS, REF_MAIN, stack_dirs
TB = [0, 1, 2, 3, 4, 5, 5.5, 6, 6.5, 7, 8, 10]
res = pd.read_csv(F.RES)
sm = lambda v: pd.Series(v).rolling(11, center=True, min_periods=6).mean().to_numpy()


def path_len(work, h):
    cfg = (work / "config_analysis.ini").read_text(encoding="utf-8")
    cam = np.array([float(x) for x in re.search(r"camera_position = ([-\d. ]+)", cfg).group(1).split()[:3]])
    co = pd.read_csv(work / "analysis" / "led_search_areas_with_coordinates.csv", comment="#", header=None,
                     names=["led", "px", "py", "x", "y", "z", "w", "hh"])
    r = co.iloc[(co.z - h).abs().argmin()]
    return float(np.linalg.norm(np.array([r.x, r.y, r.z]) - cam))


rows = []
for (run, room), cams in sorted(STACKS.items()):
    if not (P.RUNS / run).exists():
        continue
    meas, tm = P.load_meas(run)
    t_vent = F.t_vent_of(run)
    rr = res[(res.run == run) & ~res.flag_artifact.astype(bool) & ~res.flag_no_plateau.astype(bool)]
    cam_dirs = stack_dirs(run, room)
    for ref in (REF_MAIN,):
        for (label, arr), ((grid, prof), _, sub) in P.collect(P.RUNS / run, room, ref).items():
            for col, h, typ in [i for i in P.instr(room, meas) if i[2] == "LEM"]:
                dev = col.replace("Extinction ", "").replace(" (1/m)", "")
                r = rr[rr.device == dev]
                R_lo = max(float(r.resid_prewipe_1pm.iloc[0]), 0.0) if len(r) else np.nan
                Lp = (np.mean([path_len(c, h) for c in cam_dirs]) if sub.startswith("stacked")
                      else path_len(P.RUNS / run / sub, h))
                lem = np.interp(grid, tm, sm(P.lem_filter(meas[col].to_numpy(float))))
                zc = min(prof, key=lambda zz: abs(zz - h))
                v = sm(prof[zc])
                win = (grid >= 30) & (grid <= t_vent) & np.isfinite(lem)
                tpk = grid[win][np.nanargmax(lem[win])]
                kind = ("stack" if sub.startswith("stacked") else
                        "kasten" if sub.split("_")[0] in ("F2LL", "F2LU") else
                        "single" if label == "single camera" else "pair_cam")
                after = win & (grid > tpk)
                tau_lem = lem * Lp
                lem_c = lem - (R_lo if np.isfinite(R_lo) else 0.0)
                tau = 0.5 * (v + lem_c) * Lp                   # Bland-Altman: Mittel aus LEDSA und LEM - R_lo
                n_all = int(after.sum())
                for lo, hi in zip(TB[:-1], TB[1:]):
                    m_all = after & (tau_lem >= lo) & (tau_lem < hi)
                    mb = after & np.isfinite(v) & (tau >= lo) & (tau < hi)
                    m = m_all & np.isfinite(v)
                    if mb.sum() >= 20:
                        rows.append(dict(run=run, fuel=run.split("_")[1], room=room, source=sub, kind=kind, arr=arr, ref="BA",
                                         z=h, L=round(Lp, 2), tau_lo=lo, n_lem=int(mb.sum()), n=int(mb.sum()),
                                         ratio_raw=v[mb].sum() / lem[mb].sum(), ratio_Rlo=v[mb].sum() / lem_c[mb].sum()))
                    if m_all.sum() < 20:
                        continue
                    rows.append(dict(run=run, fuel=run.split("_")[1], room=room, source=sub, kind=kind, arr=arr,
                                     ref=ref, z=h, L=round(Lp, 2), tau_lo=lo, n_lem=int(m_all.sum()), n=int(m.sum()),
                                     ratio_raw=v[m].sum() / lem[m].sum() if m.sum() >= 20 else np.nan,
                                     ratio_Rlo=v[m].sum() / (lem[m] - R_lo).sum() if m.sum() >= 20 else np.nan))
d = pd.DataFrame(rows)
d.to_csv(Path(sys.argv[1]) / "tauklassen.csv", index=False, float_format="%.4f")
pd.set_option("display.width", 250)
for ref in (REF_MAIN, "BA"):
    x = d[d.ref == ref]
    print("===", ref, "Weglaengen je Art:", x.groupby("kind").L.agg(["min", "max"]).round(2).to_dict("index"))
    t = x.groupby(["kind", "tau_lo"]).agg(raw=("ratio_raw", "median"), Rlo=("ratio_Rlo", "median"),
                                          gueltig=("n", "sum"), lem=("n_lem", "sum"), N=("ratio_raw", "count"))
    t["gesperrt"] = 1 - t.gueltig / t.lem
    print(t.round(3).unstack("kind").to_string())
