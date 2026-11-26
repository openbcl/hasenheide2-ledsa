# -*- coding: utf-8 -*-
r"""LEDSA gegen LEM mit Abzug des LEM-Optik-Foulings: erklaert der Belag die LEDSA/LEM-Luecke am Plateau?

Anlass (2026-10-14): gestapelt liegt LEDSA in F2 bei 2,3 m 8-18 % unter der LEM (uvcb_160, uvcb_220_R2, nhep_600);
lambda erklaert das nicht (ledsa_h2_lambda_sweep.py), der additive Bildsockel nur an der Spitze
(ledsa_h2_pedestal_check.py). Die Fouling-Reste der LEM (Diagnostics/fouling_residuals.csv) haben dieselbe Groesse wie
die Plateau-Luecke; Fouling laesst die LEM zu HOCH lesen.

Fouling-Verlauf wie die Auswertung zum Hasenheide-1-Paper (1:1):
  f(t) = R * int_0^t k dt / int_0^t_vent k dt   (Brandfenster [0, t_vent], 11-Punkt-Mittel, t > t_vent: f = R),
  t_vent = "Fenster F3 auf" (h2_events.vent_s), H2-QC-Masken, ohne flag_artifact/flag_no_plateau.
  Zwei Grenzen: R = fouling_resid_1pm (Paper-Fenster, Obergrenze) und R = resid_prewipe_1pm (letzte 60 s vor dem
  Putzen, untere Abschaetzung). Caveats wie im Paper: linear ohne Saettigung, Exposition leicht selbstbezueglich.
Befund 2026-10-14 (geprueft an den vollen Records bis 6000 s, Details METHODS.md): in uvcb_220_R2 bei 2,3 m ist
LEM - LEDSA ab ~1000 s ein konstanter additiver Versatz in Groesse von R, auch nach der Lueftung bei fallendem k
(0,10 am Plateau, 0,081 bei 3030 s, R_prewipe 0,086), ebenso SICK - LEDSA (0,10-0,12 / 0,104, R_SICK 0,124); nhep_600
2,3 m passt (0,04 vs R 0,039); NICHT konstant bei 1,9 m in uvcb_220_R2 (0,07 -> 0,035) und in uvcb_160 (0,026 -> 0,008,
SICK dort schon roh = LEDSA). Das Expositionsmodell laesst den Belag am Plateau weiter wachsen und ueberkorrigiert dort;
die Daten passen zu einem fruehen Aufbau, beweisen ihn aber nicht. Fouling an der Spitze ist nicht trennbar.
Deshalb zusaetzlich Variante "const": LEM - R ab t = 0 (Grenzen R_lo/R_hi).
Vergleich wie ledsa_h2_profiles.compare_table (Quellen und Saettigungsmaske ueber ledsa_h2_profiles.collect, Kanal je
Stapel; Spitze = max des 11-s-Mittels in 60-900 s, nur wenn LEDSA um die LEM-Spitze gueltig ist; Plateau = Mittel
1200 s bis min(1900 s, Lueftung) (seit 2026-11-26; vorher fest 1200-1900 s); Abklingen = Lueftung + DEC; nur gueltige LEM- und LEDSA-Zeiten, je Fenster >= N_MIN s), je LEM roh /
LEM - f_lo / LEM - f_hi / LEM - R_lo / LEM - R_hi, dazu die mittlere Differenz LEM - LEDSA an Plateau und Abklingen.
Seit 2026-10-14 (abends): Referenzgroesse waehlbar (--ref, z. B. farbg_sum_col_val; bis 2026-11 sidebg_sum_col_val), Kasten-Stapel F2K, Abklingfenster.
Ausgabe runs/<Lauf>/plots_h2/ledsa_vs_lem_fouling_<Raum>[_farbg].csv; mit --plot Figur
inventory/ledsa_fouling_ratio_<Raum>[_farbg].png/pdf (alle uebergebenen Laeufe, Verhaeltnis ueber die Zeit an 2,3 m).
Aufruf (hh2-venv): python ledsa_h2_fouling.py <Raum> <Lauf> [<Lauf> ...] [--ref <Groesse>] [--plot]
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path[:0] = [str(HERE), str(REPO / "1_Measurements" / "_Scripts")]
import h2_events                                               # noqa: E402
from ledsa_h2_profiles import INSTR, RUNS, load_ledsa, load_meas   # noqa: E402

import ledsa_h2_profiles as _P                                  # noqa: E402
_P.T_GRID = (-30, 3600)       # Nachlauf nach der Lueftung (Abklingfenster DEC); Kennzahl-Fenster unveraendert

RES = REPO / "2_Analysis" / "Diagnostics" / "fouling_residuals.csv"
PK, PL = (60, 900), (1200, 1900)
DEC = (200, 800)              # Abklingphase relativ zur Lueftung [s] (nach dem ersten Abfall, vor Serienende)
N_MIN = 100                   # Mindestzahl gueltiger 1-s-Werte je Fenster
SUFFIX = {"sum_col_val": "", "bgsub_sum_col_val": "_bgsub", "sidebg_sum_col_val": "_sidebg", "farbg_sum_col_val": "_farbg"}


def t_vent_of(run):
    f = next((REPO / "1_Measurements" / run / "1_Processed_data").glob("*_processed.csv"))
    return float(h2_events.vent_s(f))


def fouling_curve(t, k, t_vent, R):
    """f(t) = R * Exposition bis t / Exposition im Brandfenster (wie extinction_budget.fouling_at_peak)."""
    ks = pd.Series(k).rolling(11, center=True, min_periods=1).mean().to_numpy()
    fire = np.isfinite(ks) & (t >= 0) & (t <= t_vent)
    kk = np.where(fire, ks, 0.0)
    cum = np.concatenate([[0.0], np.cumsum(0.5 * (kk[1:] + kk[:-1]) * np.diff(t))])
    frac = np.clip(cum / cum[-1] if cum[-1] > 0 else np.zeros_like(cum), 0, 1)
    frac[t > t_vent] = 1.0
    return R * frac


def analyse(run, room, ref="sum_col_val"):
    """Je Quelle (gestapelt, untere, obere Kamera; Saettigungsmaske wie ledsa_h2_profiles.collect) und LEM-Hoehe.
    Zusaetzlich Abklingphase DEC nach der Lueftung: Verhaeltnis und mittlere Differenz LEM - LEDSA (ein Belag bleibt
    als konstanter Versatz stehen, ein Skalierungsfehler nimmt mit k ab)."""
    res = pd.read_csv(RES)
    res = res[(res.run == run) & ~res.flag_artifact.astype(bool) & ~res.flag_no_plateau.astype(bool)]
    meas, tm = load_meas(run)
    t_vent = t_vent_of(run)
    sm = lambda v: pd.Series(v).rolling(11, center=True, min_periods=6).mean().to_numpy()
    rows, series = [], {}
    for (label, arr), ((grid, prof), _, sub) in _P.collect(RUNS / run, room, ref).items():
        for col, h, typ in [i for i in _P.instr(room, meas) if i[2] == "LEM"]:
            dev = col.replace("Extinction ", "").replace(" (1/m)", "")
            r = res[res.device == dev]
            if r.empty:
                continue                       # z. B. nhep_220_600_R1 LEM_2: flag_artifact
            r = r.iloc[0]
            # negative Reste (Plateau unter dem sauberen Zustand, Rauschen) nicht abziehen: auf 0 begrenzt (seit 2026-11-20,
            # Pruefung: uvcb_160 F3 2,3 m R_lo -0,0019, uvcb_220_R2 F3 -0,0036 machten "LEM - R_lo" kleiner als roh)
            R_hi, R_lo = max(float(r.fouling_resid_1pm), 0.0), max(float(r.resid_prewipe_1pm), 0.0)
            k_raw = meas[col].to_numpy(float)
            # LEM-Filter wie LEDSA (ledsa_h2_profiles.lem_filter, seit 2026-11-20; vorher 25-s-Median mask_spikes)
            lem = np.interp(grid, tm, sm(_P.lem_filter(k_raw)))
            f_hi = np.interp(grid, tm, fouling_curve(tm, k_raw, t_vent, R_hi))
            f_lo = np.interp(grid, tm, fouling_curve(tm, k_raw, t_vent, R_lo))
            zc = min(prof, key=lambda zz: abs(zz - h))
            v = sm(prof[zc])
            ok = np.isfinite(lem) & np.isfinite(v)
            # Plateau bis hoechstens zur Lueftung (wie ledsa_h2_profiles.plateau_window, seit 2026-11-26)
            pk, pl = ok & (grid >= PK[0]) & (grid <= PK[1]), ok & (grid >= PL[0]) & (grid <= min(PL[1], t_vent))
            dc = ok & (grid >= t_vent + DEC[0]) & (grid <= t_vent + DEC[1])
            pk_l = np.isfinite(lem) & (grid >= PK[0]) & (grid <= PK[1])
            i = np.flatnonzero(pk_l)[np.nanargmax(lem[pk_l])]       # LEM-Spitze (Zeitpunkt fuer f)
            pk_ok = bool(np.isfinite(v[max(i - 10, 0):i + 11]).all())   # Spitze nur, wenn LEDSA dort gueltig
            n_ok = lambda m: m.sum() >= N_MIN
            row = dict(run=run, source=sub, led_array=arr, z_lem_m=h, t_vent_s=round(t_vent), R_hi=R_hi,
                       R_lo=R_lo, t_peak_lem_s=grid[i], f_hi_peak=f_hi[i], f_lo_peak=f_lo[i],
                       f_hi_plateau=np.nanmean(f_hi[pl]) if n_ok(pl) else np.nan,
                       f_lo_plateau=np.nanmean(f_lo[pl]) if n_ok(pl) else np.nan,
                       plateau_valid_s=int(pl.sum()), decay_valid_s=int(dc.sum()),
                       k_lem_decay=np.nanmean(lem[dc]) if n_ok(dc) else np.nan,
                       diff_plateau_raw=np.nanmean(lem[pl] - v[pl]) if n_ok(pl) else np.nan,
                       diff_decay_raw=np.nanmean(lem[dc] - v[dc]) if n_ok(dc) else np.nan)
            for lab, lref in (("raw", lem), ("lo", lem - f_lo), ("hi", lem - f_hi),
                              ("const_lo", lem - R_lo), ("const_hi", lem - R_hi)):
                row[f"ratio_peak_{lab}"] = np.nanmax(v[pk]) / np.nanmax(lref[pk]) if pk_ok else np.nan
                row[f"ratio_plateau_{lab}"] = np.nanmean(v[pl]) / np.nanmean(lref[pl]) if n_ok(pl) else np.nan
                row[f"ratio_decay_{lab}"] = np.nanmean(v[dc]) / np.nanmean(lref[dc]) if n_ok(dc) else np.nan
            rows.append(row)
            series[(label, arr, h)] = (grid, v, lem, R_lo, R_hi, t_vent, int(pl.sum()))
    d = pd.DataFrame(rows)
    out = RUNS / run / "plots_h2" / f"ledsa_vs_lem_fouling_{room}{SUFFIX.get(ref, '_' + ref)}.csv"
    if d.empty:
        print(f"== {run}: keine Fouling-Reste fuer {room} (flag_no_plateau/flag_artifact) -> uebersprungen")
        return series
    d.to_csv(out, index=False, float_format="%.4f")
    cols = ["source", "led_array", "z_lem_m", "ratio_peak_raw", "ratio_plateau_raw", "ratio_plateau_const_lo",
            "ratio_plateau_const_hi", "ratio_decay_raw", "ratio_decay_const_lo", "ratio_decay_const_hi",
            "diff_plateau_raw", "diff_decay_raw", "R_lo", "R_hi"]
    print(f"== {run} {room} {ref} (t_vent {t_vent:.0f} s)")
    print(d[cols].round(3).to_string(index=False))
    print(f"[ok] {out}")
    return series


def pick(ser):
    """Quelle fuer die Figur: gestapelt (Array 0), sonst untere Kamera, wenn der Stapel am Plateau < N_MIN gueltig ist
    (b30_220_300_R2 F2K: obere Kamera endet bei Z+553 s)."""
    for key in (("stacked", 0, 2.3), ("lower camera", 0, 2.3), ("single camera", 0, 2.3)):
        if key in ser and ser[key][6] >= N_MIN:
            return key[0], ser[key]
    return None, None


def plot(all_series, room, ref="sum_col_val"):
    """Bildunterschrift: LEDSA (gestapelt, Array 0, 11-s-Mittel; wo der Stapel am Plateau nicht gueltig ist, die untere
    Kamera, Vermerk im Feld) gegen LEM an 2,3 m in Raum F2 (F2K: Kasten-Kameras, LED 2.2 rot). Oben: Verhaeltnis
    k_LEDSA/k_LEM, roh (Linie) und mit konstant abgezogenem LEM-Fouling (Band: Rest vor dem Putzen bis Rest im
    Paper-Fenster, fouling_residuals.csv); nur LEM > 0,1 1/m. Unten: absolute Differenz k_LEM - k_LEDSA mit demselben
    Band (gruen) -- ein Belag bleibt nach der Lueftung als konstanter Versatz stehen, ein Skalierungsfehler wuerde mit
    k abnehmen. Gestrichelt: Lueftung (Fenster F3 auf)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sys.path.insert(0, str(REPO / "2_Analysis" / "Plotstyle"))
    import h2_plotstyle as ps
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    sel = {run: pick(ser) for run, ser in all_series.items()}
    sel = {run: s for run, s in sel.items() if s[0] is not None}
    with ps.paper_style(9):
        w = ps.figsize_single()[0]
        n = len(sel)
        fig, axs = plt.subplots(2, n, figsize=(w, w * 0.72), sharex=True, sharey="row", squeeze=False)
        for j, (run, (src, s)) in enumerate(sel.items()):
            grid, v, lem, R_lo, R_hi, t_vent, _ = s
            col = ps.series_style(run)[0]
            m = lem > 0.1
            ax = axs[0, j]
            ax.fill_between(grid, np.where(m, v / (lem - R_lo), np.nan), np.where(m, v / (lem - R_hi), np.nan),
                            color=col, alpha=0.35, lw=0)
            ax.plot(grid, np.where(m, v / lem, np.nan), color="k", lw=0.8)
            ax.axhline(1.0, color="0.5", lw=0.6)
            fuel, rest = ps.series_style(run)[3].split(" ", 1)          # zweizeilig, Felder sind schmal
            lab = f"{fuel}\n{rest} R{run[-1]}" + ("\nlower camera" if src == "lower camera" else "")
            ax.text(0.04, 0.03, ps.tex(lab), transform=ax.transAxes, fontsize=6, va="bottom", linespacing=1.1,
                    bbox=dict(facecolor="white", edgecolor="none", alpha=0.8, pad=0.8))   # Platz: ylim ab 0,45
            ax = axs[1, j]
            ax.axhspan(R_lo, R_hi, color="C2", alpha=0.3, lw=0)
            ax.plot(grid, lem - v, color="k", lw=0.8)
            ax.axhline(0.0, color="0.5", lw=0.6)
            ax.set_xlabel(r"$t$ / s")
            for a in axs[:, j]:
                a.axvline(t_vent, color="0.4", ls="--", lw=0.7)
                a.grid(True, alpha=0.2)
                a.set_xlim(0, 3100)
        axs[0, 0].set_ylabel(r"$k_\mathrm{LEDSA} / k_\mathrm{LEM}$")
        axs[1, 0].set_ylabel(r"$k_\mathrm{LEM} - k_\mathrm{LEDSA}$ / m$^{-1}$")
        axs[0, 0].set_ylim(0.45, 1.3)        # 0,45-0,6: Platz fuer die Laufbeschriftung (2026-11-20, vorher 0,6)
        axs[1, 0].set_ylim(-0.05, 0.25)
        fig.tight_layout(rect=(0, 0.1, 1, 1))
        # Band-Schluessel in den Brennstofffarben der Felder (vorher grau), Lueftungsmarker in der Legende (2026-11-20)
        cols = list(dict.fromkeys(ps.series_style(r)[0] for r in sel))
        hl = [(Line2D([], [], color="k", lw=0.8), "LEM as measured"),
              (ps.stacked_key([Patch(color=c, alpha=0.35, lw=0) for c in cols]), "LEM minus constant fouling offset"),
              (Patch(color="C2", alpha=0.4), "fouling residual (lower to upper estimate)"),
              (Line2D([], [], color="0.4", ls="--", lw=0.7), "ventilation (window F3 opened)")]
        fig.legend([h_ for h_, _ in hl], [ps.tex(l_) for _, l_ in hl], handler_map=ps.STACKED_MAP,
                   loc="lower center", ncol=2, frameon=False, fontsize=7)
        name = f"ledsa_fouling_ratio_{room}{SUFFIX.get(ref, '_' + ref)}"
        for ext in ("png", "pdf"):
            fig.savefig(HERE / "inventory" / f"{name}.{ext}")
        plt.close(fig)
    print(f"[ok] {HERE / 'inventory' / (name + '.png')}")


if __name__ == "__main__":
    argv = sys.argv[1:]
    ref = "sum_col_val"
    if "--ref" in argv:
        i = argv.index("--ref")
        ref = argv[i + 1]
        del argv[i:i + 2]
    args = [a for a in argv if a != "--plot"]
    room, runs = args[0], args[1:]
    S = {r: analyse(r, room, ref) for r in runs}
    if "--plot" in argv:
        plot(S, room, ref)
