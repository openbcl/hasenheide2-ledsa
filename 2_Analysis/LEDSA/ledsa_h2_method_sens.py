# -*- coding: utf-8 -*-
r"""Methoden-Gegenproben zum Vergleich LEDSA/LEM (Pruefung 2026-11-20, Punkte a, b, c, e; die Methode bleibt
unveraendert, die Varianten werden nur beziffert und dokumentiert).

  ratios  Je (Lauf, Raum, Quelle, Array, LEM-Hoehe) ratio_peak / ratio_plateau aus ledsa_h2_profiles.compare_table
          (Hauptgroesse farbg_sum_col_val) fuer den Standard und je Variante, Abweichung in %:
            a  LEM 25-s-Median     LEM-Filter bis 2026-11-20 (Standard jetzt Sigma-Clipping wie LEDSA)
            b  SNR 3,6 / SNR 5     strengere Maske (3,6 = 3 x 1,2: Rauschen im Rauch 1,1-1,3 x sigma_Kamera)
            e  U_B 0,1 / U_B 0,3   Kameras ohne optisches Schwarz (B4), Standard 0,2; nur Raeume mit B4
            c  ohne Sockelabzug    sum_col_val statt farbg_sum_col_val bei sonst gleicher Maske (Hauptkriterium) und
                                   gleichen Zeiten: aeussere Grenze fuer einen zu grossen Fernfeld-Sockel (liegt
                                   Nachbarstreifen-Licht im Fernfeldband, ist der Sockel zu gross und das wahre k liegt
                                   zwischen beiden Groessen)
          -> inventory/ledsa_method_sensitivity.csv (+ Zusammenfassung je Variante und Raum auf der Konsole)
  pedestal  Fernfeld-Sockel-Anteil in den Referenzbildern je Lauf/Kamera (Median ueber die LEDs von ped0/sum0, aus den
          Schritt-3-Dateien wie ledsa_h2_saturation.ray_table) -> inventory/ledsa_pedestal_share.csv
Aufruf (hh2-venv): python ledsa_h2_method_sens.py ratios | pedestal
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ledsa_h2_profiles as P                       # noqa: E402
from ledsa_h2_config import REF_MAIN, STACKS        # noqa: E402

OUT = HERE / "inventory"
KASTEN = ("F2LL", "F2LU")


def _with(**kw):
    """Modulvariablen von ledsa_h2_profiles fuer eine Variante setzen; gibt die alten Werte zurueck."""
    old = {k: getattr(P, k) for k in kw}
    for k, v in kw.items():
        setattr(P, k, v)
    return old


def _table(run, room, **kw):
    old = _with(**kw)
    try:
        return P.compare_table(run, room, refs=(REF_MAIN,), write=False)
    finally:
        _with(**old)


def _no_pedestal(run, room):
    """Variante c: k aus sum_col_val, aber nur mit der Maske des Hauptkriteriums (apply_saturation mit ref=REF_MAIN statt
    Rohkriterium + Hauptkriterium), damit nur die Groesse wechselt und dieselben Zeiten verglichen werden."""
    keep = P.apply_saturation
    P.apply_saturation = lambda base, rm, sub, arr, grid, prof, ref=None: keep(base, rm, sub, arr, grid, prof, REF_MAIN)
    try:
        return P.compare_table(run, room, refs=("sum_col_val",), write=False)
    finally:
        P.apply_saturation = keep


def ratios():
    keys = ["source", "led_array", "z_lem_m"]
    rows = []
    for run, room in STACKS:
        if not (P.RUNS / run).exists():
            continue
        std = _table(run, room)
        if std.empty:
            continue
        sat = pd.read_csv(P.RUNS / run / "plots_h2" / f"saturation_{room}.csv.gz", usecols=["u_b"])
        has_ub = sat.u_b.notna().any()
        var = {"a LEM 25-s-Median": std.assign(ratio_peak=std.ratio_peak_lemmedian),
               "b SNR 3,6": _table(run, room, SAT_SNR=3.6), "b SNR 5": _table(run, room, SAT_SNR=5.0)}
        if has_ub:
            var["e U_B 0,1"] = _table(run, room, SAT_UB=0.1)
            var["e U_B 0,3"] = _table(run, room, SAT_UB=0.3)
        var["c ohne Sockelabzug"] = _no_pedestal(run, room)
        for name, d in var.items():
            m = std.merge(d, on=keys, suffixes=("_std", ""))
            for _, r in m.iterrows():
                rows.append(dict(run=run, room=room, source=r.source, led_array=r.led_array, z_lem_m=r.z_lem_m,
                                 kasten=r.source.split("_")[0] in KASTEN or room == "F2K", variante=name,
                                 ratio_peak_std=r.ratio_peak_std, ratio_peak=r.ratio_peak,
                                 ratio_plateau_std=r.ratio_plateau_std, ratio_plateau=r.ratio_plateau,
                                 d_peak_pct=100 * (r.ratio_peak / r.ratio_peak_std - 1),
                                 d_plateau_pct=100 * (r.ratio_plateau / r.ratio_plateau_std - 1),
                                 plateau_valid_s_std=r.plateau_valid_s_std, plateau_valid_s=r.plateau_valid_s))
        print(f"{run} {room}: {len(var)} Varianten", flush=True)
    d = pd.DataFrame(rows)
    f = OUT / "ledsa_method_sensitivity.csv"
    with open(f, "w", encoding="utf-8", newline="") as fh:
        fh.write("# ledsa_h2_method_sens.py ratios: LEDSA/LEM (farbg_sum_col_val) Standard gegen Variante, Abweichung in %; "
                 "a = alter LEM-Filter, b = strengere Maske, c = ohne Sockelabzug (aeussere Grenze Fernfeld-Sockel), "
                 "e = U_B B4\n")
        d.to_csv(fh, index=False, float_format="%.4f")
    main_src = d[d.led_array == 0]
    agg = main_src.groupby(["variante", "room"]).agg(
        n=("d_plateau_pct", "size"),
        peak_med=("d_peak_pct", "median"), peak_min=("d_peak_pct", "min"), peak_max=("d_peak_pct", "max"),
        plat_med=("d_plateau_pct", "median"), plat_min=("d_plateau_pct", "min"), plat_max=("d_plateau_pct", "max"))
    pd.set_option("display.width", 200)
    print(agg.round(2).to_string())
    print(f"[ok] {f}")


def pedestal():
    import ledsa_h2_saturation as S
    rows = []
    cams = sorted({(run, cam) for (run, room), cs in STACKS.items() for cam in cs if (P.RUNS / run).exists()})
    for run, cam in cams:
        s, work = S.ray_table(run, cam)
        ref = s.drop_duplicates("led_id")
        share = (ref.ped0 / ref.sum0).to_numpy(float)
        rows.append(dict(run=run, cam=cam, position=work.name.rsplit("_", 1)[0], n_led=len(share),
                         ped_share_median=np.nanmedian(share), ped_share_p90=np.nanpercentile(share, 90)))
        print(f"{run} {work.name}: Sockel/Box Median {100 * rows[-1]['ped_share_median']:.2f} %", flush=True)
    d = pd.DataFrame(rows)
    f = OUT / "ledsa_pedestal_share.csv"
    with open(f, "w", encoding="utf-8", newline="") as fh:
        fh.write("# ledsa_h2_method_sens.py pedestal: Fernfeld-Sockel / Box-Summe in den Referenzbildern (Mittel der "
                 "ref_img_indices je LED), Median und 90-%-Perzentil ueber die LEDs; LEDSA-Faustregel < 1 %\n")
        d.to_csv(fh, index=False, float_format="%.5f")
    print(f"[ok] {f}")


if __name__ == "__main__":
    {"ratios": ratios, "pedestal": pedestal}[sys.argv[1]]()
