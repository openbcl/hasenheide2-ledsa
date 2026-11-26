# -*- coding: utf-8 -*-
r"""Rot gegen Gruen im selben Raum: Kasten-Stapel F2K (LED 2.2, Rotkanal) gegen F2-Paar (LED 2.1, Gruenkanal).

Anlass (2026-10-14): beide werden mit der Widmann-Normierung k_638 = k_lambda (lambda/638)^1,0088 auf 638 nm gebracht
(ledsa_h2_profiles.widmann; lambda = 628 nm rot / 521 nm gruen wie im Paper, fuer die H2-LEDs nicht belegt). Stimmen
Exponent und Wellenlaengen, ist k_rot/k_gruen = 1. Sonst gilt fuer k ~ lambda^-a: Verhaeltnis = (628/521)^(1,0088 - a),
also a_scheinbar = 1,0088 - ln(Verhaeltnis) / ln(628/521) (bedingt auf die angesetzten Wellenlaengen).
Stoerungen: verschiedene Sehstrahlen (LED 2.1 bei x = 4,52 m, LED 2.2 bei x = 3,21 m; die Schicht mittelt ueber
verschiedene Wege), Belag auf dem Glaskasten der Kasten-Kameras (baut sich im Lauf auf, wirkt additiv; Kaesten nach
jedem Versuch geputzt, Angabe 2026-10-14) und auf der Optik des F2-Paars. Deshalb je Phase getrennt und zusaetzlich eine
Geradenanpassung k_rot = m k_gruen + c nach der Spitze (m = multiplikativ = Spektrum/Normierung, c = additiv = Belag),
auf 10-s-Mitteln, nur k_gruen > K_MIN. Additiv und multiplikativ sind nur trennbar, solange c in der Zeit konstant
ist; waechst der Belag noch, verschiebt das m und c.
Quellen: ledsa_h2_profiles.collect (gestapelt, Saettigungsmaske je Referenzgroesse), Referenzgroesse REF; Schicht =
naechste zur LEM-Hoehe (1,5 / 1,9 / 2,3 m), je Quelle (25 Schichten 0-2,53 m; Einzelkameras mit leicht verschobenen
Schichtmitten). Hat der Kasten-Stapel am Plateau eine Aufnahmeluecke, gilt die untere Kasten-Kamera (stacked()).
Phasen: Anstieg 60 s bis LEM-Spitze (2,3 m) - 20 s; Plateau 1200 s bis min(1900 s, Lueftung); Abklingen Lueftung + 200...800 s.
-> inventory/ledsa_colour_F2.csv; mit --plot Figur inventory/ledsa_colour_F2.png/pdf.
Aufruf (hh2-venv): python ledsa_h2_colour.py <Lauf> [<Lauf> ...] [--plot]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "1_Measurements" / "_Scripts")]
import firetest_pipeline as fp                                 # noqa: E402
import ledsa_h2_profiles as P                                  # noqa: E402
from ledsa_h2_fouling import t_vent_of                         # noqa: E402

P.T_GRID = (-30, 3600)
REF = "farbg_sum_col_val"        # ledsa_h2_config.REF_MAIN (bis 2026-11 sidebg_sum_col_val)
HEIGHTS = (1.5, 1.9, 2.3)
K_MIN = 0.1
ALPHA, LAM_R, LAM_G = 1.0088, P.LAMBDA[0], P.LAMBDA[1]


def stacked(run, room):
    """Gestapeltes Profil, Mittel ueber die Arrays: grid, {z: k}, Quelle. Hat der Stapel am Plateau (plateau_window) an
    2,3 m weniger als 100 gueltige s (Aufnahmeluecke einer Kamera, z. B. nhep_220_600_R1 B3 1051-2020 s), wird die
    untere Kamera genommen."""
    allsets = P.collect(P.RUNS / run, room, REF)
    for lab in ("stacked", "lower camera"):
        sets = {arr: gp for (l, arr), (gp, _, _) in allsets.items() if l == lab}
        if not sets:
            continue
        grid = next(iter(sets.values()))[0]
        zs = sorted(next(iter(sets.values()))[1])
        prof = {z: np.nanmean([s[1][z] for s in sets.values()], axis=0) for z in zs}
        z23 = min(zs, key=lambda q: abs(q - 2.3))
        p0, p1 = P.plateau_window(run)
        if np.isfinite(prof[z23][(grid >= p0) & (grid <= p1)]).sum() >= 100:
            return grid, prof, next(sub for (l, _), (_, _, sub) in allsets.items() if l == lab)
    raise SystemExit(f"[--] {run} {room}: weder Stapel noch untere Kamera am Plateau gueltig")


def fit(x, y):
    ok = np.isfinite(x) & np.isfinite(y)
    if ok.sum() < 10:
        return np.nan, np.nan, int(ok.sum())
    m, c = np.polyfit(x[ok], y[ok], 1)
    return float(m), float(c), int(ok.sum())


def analyse(run):
    meas, tm = P.load_meas(run)
    tv = t_vent_of(run)
    g, kg, src_g = stacked(run, "F2")
    g2, kr, src_r = stacked(run, "F2K")
    assert np.array_equal(g, g2)
    lem = np.interp(g, tm, fp.mask_spikes(meas["Extinction LEM_4_F2_2.3 (1/m)"].to_numpy(float)))
    pk = (g >= 60) & (g <= 900)
    t_pk = g[pk][np.nanargmax(lem[pk])]
    phases = {"rise": (60, t_pk - 20), "plateau": P.plateau_window(run), "decay": (tv + 200, tv + 800)}
    rows, series = [], {}
    for h in HEIGHTS:
        z = min(kg, key=lambda q: abs(q - h))
        a, b = kg[z], kr[min(kr, key=lambda q: abs(q - h))]   # Einzelkamera: Schichtmitten leicht verschieden
        ok = np.isfinite(a) & np.isfinite(b) & (a > K_MIN)
        series[h] = (g, np.where(ok, b / a, np.nan), tv)
        row = dict(run=run, source_green=src_g, source_red=src_r, z_lem_m=h, z_layer_m=round(z, 3), t_peak_lem_s=t_pk,
                   t_vent_s=round(tv))
        for name, (t0, t1) in phases.items():
            m = ok & (g >= t0) & (g <= t1)
            r = np.nanmedian(b[m] / a[m]) if m.sum() >= 30 else np.nan
            row[f"ratio_{name}"] = r
            row[f"n_{name}"] = int(m.sum())
            row[f"a_apparent_{name}"] = ALPHA - np.log(r) / np.log(LAM_R / LAM_G) if np.isfinite(r) else np.nan
        # Geradenanpassung nach der Spitze auf 10-s-Mitteln
        post = (g >= t_pk + 200)
        bins = np.floor(g / 10)
        dfp = pd.DataFrame(dict(b=bins[post], x=a[post], y=b[post])).groupby("b").mean()
        dfp = dfp[dfp.x > K_MIN]
        mm, cc, n = fit(dfp.x.to_numpy(), dfp.y.to_numpy())
        row.update(fit_slope=mm, fit_intercept_1pm=cc, fit_n_10s=n,
                   a_apparent_fit=ALPHA - np.log(mm) / np.log(LAM_R / LAM_G) if mm > 0 else np.nan)
        rows.append(row)
    return pd.DataFrame(rows), (series, src_r)


def plot(all_series):
    """Bildunterschrift: Verhaeltnis k_rot/k_gruen (Kasten-Stapel LED 2.2 rot gegen F2-Paar LED 2.1 gruen, beide
    sockelkorrigiert und auf 638 nm normiert, 11-s-Mittel) an den LEM-Hoehen 1,5 / 1,9 / 2,3 m; nur k_gruen > 0,1 1/m
    und gueltige Schichten. Gestrichelt senkrecht: Lueftung (Fenster F3 auf). Bei richtiger Normierung und gleichem
    Rauch auf beiden Sehstrahlen liegt das Verhaeltnis bei 1; ein Belag auf dem Glaskasten hebt es mit fallendem k."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sys.path.insert(0, str(REPO / "2_Analysis" / "Plotstyle"))
    import h2_plotstyle as ps
    from matplotlib.lines import Line2D
    ls = {1.5: ":", 1.9: "--", 2.3: "-"}
    with ps.paper_style(9):
        w = ps.figsize_single()[0]
        n = len(all_series)
        fig, axs = plt.subplots(1, n, figsize=(w, w * 0.42), sharey=True, squeeze=False)
        for j, (run, (ser, src_r)) in enumerate(all_series.items()):
            ax = axs[0, j]
            col = ps.series_style(run)[0]
            for h, (g, r, tv) in ser.items():
                ax.plot(g, pd.Series(r).rolling(11, center=True, min_periods=6).mean(), color=col, ls=ls[h], lw=0.9)
            ax.axhline(1.0, color="0.5", lw=0.6)
            ax.axvline(tv, color="0.4", ls="--", lw=0.7)
            ax.set_xlim(0, 3100)
            ax.set_xlabel(r"$t$ / s")
            ax.grid(True, alpha=0.2)
            fuel, rest = ps.series_style(run)[3].split(" ", 1)
            lab = f"{fuel}\n{rest} R{run[-1]}" + ("" if src_r.startswith("stacked") else "\nred: lower box camera")
            ax.text(0.04, 0.95, ps.tex(lab), transform=ax.transAxes, fontsize=6, va="top",
                    linespacing=1.1)
        axs[0, 0].set_ylabel(r"$k_\mathrm{red} / k_\mathrm{green}$")
        axs[0, 0].set_ylim(0.6, 1.6)
        fig.tight_layout(rect=(0, 0.1, 1, 1))
        fig.legend(handles=[Line2D([], [], color="k", ls=ls[h], lw=0.9, label=ps.tex(f"z = {h} m")) for h in HEIGHTS],
                   loc="lower center", ncol=3, frameon=False, fontsize=7)
        for ext in ("png", "pdf"):
            fig.savefig(HERE / "inventory" / f"ledsa_colour_F2.{ext}")
        plt.close(fig)
    print(f"[ok] {HERE / 'inventory' / 'ledsa_colour_F2.png'}")


if __name__ == "__main__":
    runs = [a for a in sys.argv[1:] if a != "--plot"]
    res = {r: analyse(r) for r in runs}
    d = pd.concat([v[0] for v in res.values()], ignore_index=True)
    out = HERE / "inventory" / "ledsa_colour_F2.csv"
    d.to_csv(out, index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    cols = ["run", "z_lem_m", "ratio_rise", "ratio_plateau", "ratio_decay", "a_apparent_rise", "a_apparent_plateau",
            "fit_slope", "fit_intercept_1pm", "fit_n_10s", "a_apparent_fit"]
    print(d[cols].round(3).to_string(index=False))
    print(f"[ok] {out}")
    if "--plot" in sys.argv:
        plot({r: v[1] for r, v in res.items()})
