# -*- coding: utf-8 -*-
r"""Sensitivitaet der gestapelten LEDSA-Inversion gegenueber dem Regularisierungsgewicht lambda_reg.

LEDSA (frueherer LEDSA-Stand) loest min ||A k - b||^2 + lambda ||D k||^2, k >= 0, mit D = zweite Differenz (Kruemmungsstrafe; konstante
und lineare Profile bleiben unverzerrt). Standard H1/Paper/H2: lambda = 0,5. Das LEDSA-Paper zeigt am FDS-Zwilling
Unempfindlichkeit ueber sechs Groessenordnungen; hier die Pruefung an den H2-Messdaten.

Ablauf je Lauf/Raum: stacked_<Raum>/analysis/extinction_coefficients wird gesichert, fuer jedes lambda in LAMBDAS die
config_stacked.ini mit diesem lambda geschrieben und -as gerechnet, die Ergebnis-CSV nach
runs/<Lauf>/lambda_sweep/lam_<lambda>/ kopiert; danach Sicherung und config_stacked.ini (lambda 0,5) wiederhergestellt
(byte-gleich geprueft). Nur Referenzgroesse sum_col_val (Standard). Die Einzelkameras werden nicht variiert.
Auswertung: `ledsa_h2_lambda_sweep.py report <Lauf> <Raum>` -> plots_h2/lambda_sweep_<Raum>.csv (Spitze/Plateau je
LEM-Hoehe und lambda, wie ledsa_h2_profiles.compare_table).
Aufruf: run (Conda-Env ledsa, PYTHONPATH = frueherer LEDSA-Stand, PYTHONUTF8=1): python ledsa_h2_lambda_sweep.py run <Lauf> <Raum>
        report (hh2-venv): python ledsa_h2_lambda_sweep.py report <Lauf> <Raum>
"""
import filecmp
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
RUNS = HERE / "runs"
LAMBDAS = (0.005, 0.05, 0.5, 5.0, 50.0)


def run(run_id, room):
    st = RUNS / run_id / f"stacked_{room}"
    ec = st / "analysis" / "extinction_coefficients"
    cfg = st / "config_stacked.ini"
    bak = RUNS / run_id / "lambda_sweep" / "_backup"
    if bak.exists():
        sys.exit(f"[--] Sicherung {bak} existiert schon (abgebrochener Lauf?) -> erst pruefen")
    shutil.copytree(ec, bak / "extinction_coefficients")
    shutil.copy2(cfg, bak / "config_stacked.ini")
    for f in st.glob("time_alignment_led_array_*.txt"):
        shutil.copy2(f, bak / f.name)
    shutil.copy2(st / "as_log.txt", bak / "as_log.txt")
    txt0 = cfg.read_bytes().decode("utf-8")
    try:
        for lam in LAMBDAS:
            cfg.write_bytes(re.sub(r"lambda_reg = \S+", f"lambda_reg = {lam}", txt0).encode("utf-8"))
            with open(RUNS / run_id / "lambda_sweep" / f"as_log_lam_{lam}.txt", "w", encoding="utf-8") as log:
                subprocess.run([sys.executable, "-m", "ledsa", "-as"], cwd=st, stdout=log, stderr=subprocess.STDOUT,
                               check=True)
            out = RUNS / run_id / "lambda_sweep" / f"lam_{lam}"
            out.mkdir(parents=True, exist_ok=True)
            for f in (ec / "linear").glob("*channel_1_sum_col_val_led_array_*.csv"):
                shutil.copy2(f, out / f.name)
            print(f"[ok] {run_id} {room} lambda {lam}", flush=True)
    finally:
        shutil.rmtree(ec)
        shutil.copytree(bak / "extinction_coefficients", ec)
        shutil.copy2(bak / "config_stacked.ini", cfg)
        for f in bak.glob("time_alignment_led_array_*.txt"):
            shutil.copy2(f, st / f.name)
        shutil.copy2(bak / "as_log.txt", st / "as_log.txt")
        same = all(filecmp.cmp(a, ec / a.relative_to(bak / "extinction_coefficients"), shallow=False)
                   for a in (bak / "extinction_coefficients").rglob("*") if a.is_file())
        print(f"[{'ok' if same else '!!'}] Originale wiederhergestellt (byte-gleich: {same})")
        if same:
            shutil.rmtree(bak)


def report(run_id, room):
    import numpy as np
    import pandas as pd
    sys.path.insert(0, str(HERE))
    from ledsa_h2_profiles import INSTR, load_ledsa, load_meas
    sys.path.insert(0, str(HERE.parents[1] / "1_Measurements" / "_Scripts"))
    import firetest_pipeline as fp
    meas, tm = load_meas(run_id)
    sm = lambda v: pd.Series(v).rolling(11, center=True, min_periods=6).mean().to_numpy()
    rows = []
    for lam in LAMBDAS:
        for f in sorted((RUNS / run_id / "lambda_sweep" / f"lam_{lam}").glob("*.csv")):
            arr = int(f.stem.rsplit("_", 1)[1])
            grid, prof = load_ledsa(f, 1)
            pk, pl = (grid >= 60) & (grid <= 900), (grid >= 1200) & (grid <= 1900)
            for col, h, typ in INSTR[room][:3]:
                zc = min(prof, key=lambda zz: abs(zz - h))
                v = sm(prof[zc])
                lem = np.interp(grid, tm, sm(fp.mask_spikes(meas[col].to_numpy(float))))
                ok = np.isfinite(lem)
                rows.append(dict(lambda_reg=lam, led_array=arr, z_lem_m=h, peak_ledsa=np.nanmax(v[pk & ok]),
                                 plateau_ledsa=np.nanmean(v[pl & ok]) if (pl & ok).sum() >= 100 else np.nan,
                                 ratio_peak=np.nanmax(v[pk & ok]) / np.nanmax(lem[pk & ok]),
                                 ratio_plateau=(np.nanmean(v[pl & ok]) / np.nanmean(lem[pl & ok]))
                                 if (pl & ok).sum() >= 100 else np.nan))
    d = pd.DataFrame(rows)
    ref = d[d.lambda_reg == 0.5].set_index(["led_array", "z_lem_m"])
    d = d.join(ref[["peak_ledsa", "plateau_ledsa"]], on=["led_array", "z_lem_m"], rsuffix="_lam05")
    d["peak_rel"] = d.peak_ledsa / d.peak_ledsa_lam05
    d["plateau_rel"] = d.plateau_ledsa / d.plateau_ledsa_lam05
    f = RUNS / run_id / "plots_h2" / f"lambda_sweep_{room}.csv"
    d.to_csv(f, index=False, float_format="%.4f")
    print(d[["lambda_reg", "led_array", "z_lem_m", "ratio_peak", "ratio_plateau", "peak_rel", "plateau_rel"]]
          .round(3).to_string(index=False))
    print(f"[ok] {f}")


if __name__ == "__main__":
    {"run": run, "report": report}[sys.argv[1]](*sys.argv[2:])
