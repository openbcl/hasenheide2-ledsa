# -*- coding: utf-8 -*-
r"""H2-LEDSA: Hoehenprofile k(z) und Zeitreihen an den LEM-Hoehen, Konventionen wie das LEDSA-Paper
(Skript plot_ledsa_profiles.py der Auswertung zum LEDSA-Paper, uebernommen):
  * LEDSA-Ergebnis je Schicht auf 1-s-Raster [-30, T] interpoliert, Basis bei t = 0 abgezogen,
    Widmann-Normierung auf 638 nm (Faktor (638/lambda)^-1.0088; gruen 521 nm -> 0,815), Sigma-Clipping (Fenster 51,
    0,5 sigma, min. 3 Werte) gegen Einzelbild-Ausreisser.
  * Profile als +-10-s-Mittel um die Zielzeit; LEM/SICK als naechster Messwert (ungemittelt).
Eingang: runs/<Lauf>/<Ordner>/analysis/extinction_coefficients/linear/[<Groesse>/]*.csv (gestapelt und einzeln),
Messdaten 1_Measurements/<Lauf>/1_Processed_data/<Lauf>_processed.csv. Ausgabe: runs/<Lauf>/plots_h2/ (Paper-Stil).
Je Referenzgroesse (REFS: sum_col_val ohne Sockelabzug, farbg_sum_col_val = Hauptgroesse mit Fernfeld-Sockel) eigene
Abbildungen (Suffix _farbg) + Vergleichstabelle ledsa_vs_lem_<Raum>.csv.
Aufruf: python ledsa_h2_profiles.py <Lauf> <Raum>
"""
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "2_Analysis" / "Plotstyle"))
import h2_plotstyle as ps                     # noqa: E402

RUNS = Path(os.environ.get("H2_LEDSA_RUNS", HERE / "runs"))
LAMBDA = {0: 628.0, 1: 521.0, 2: 468.0}       # wie Paper (LAMBDA_LEDSA_NM_PER_CHANNEL)
T_GRID = (-30, 2700)
GAP_S = 8.0                                   # max. Abstand Rasterpunkt -> naechstes Bild (Takt 5 s, eine Luecke erlaubt)
PRE_K_MAX = 0.1                               # Bilder mit t <= 0 und k > PRE_K_MAX gelten als verdeckt (load_ledsa)
POST_K_MAX = 1.0                              # erstes Bild nach der Zuendung: verdeckt, wenn k > POST_K_MAX (load_ledsa)
TIMES = (200, 400, 600, 800)                  # wie Paper (PROFILE_TIMES)
HALF = 10.0
# Seit LEDSA 0.13.0 (METHODS.md): Hauptgroesse farbg_sum_col_val (Fernfeld-Sockel) + sum_col_val (H1/Paper-
# Standard ohne Sockelabzug) zum Vergleich. Bis 2026-11: sum_col_val, bgsub_sum_col_val, sidebg_sum_col_val (frueherer
# LEDSA-Stand + eigener Seitenband-Sockel); collect liest sie weiter, wo die alten Ergebnisdateien liegen.
from ledsa_h2_config import REF_MAIN, SAT_SNR_MIN, SAT_THRESH, SAT_U_B, SAT_W_MAX, SAT_W_MAX_MAIN   # noqa: E402
REFS = ("sum_col_val", REF_MAIN)
INSTR = {"F2": [("Extinction LEM_2_F2_1.5 (1/m)", 1.5, "LEM"), ("Extinction LEM_3_F2_1.9 (1/m)", 1.9, "LEM"),
                ("Extinction LEM_4_F2_2.3 (1/m)", 2.3, "LEM"), ("Extinction SICK_F2_2.3 IR (1/m)_corr", 2.3, "SICK")]}
INSTR["F2K"] = INSTR["F2"]                    # Kasten-Stapel (F2LL/F2LU, LED 2.2) im selben Raum F2
# Einzelkamera-Raeume: F1 hat bis 12.08. 14:20 LEM_1 auf 2,3 m (danach F3 1,5 m), F3 LEM_5/6 auf 2,3/1,9 m; je Lauf gilt
# nur, was in den Messdaten vorhanden ist (instr())
INSTR["F1"] = [("Extinction LEM_1_F1_2.3 (1/m)", 2.3, "LEM")]
INSTR["F3"] = [("Extinction LEM_1_F3_1.5 (1/m)", 1.5, "LEM"), ("Extinction LEM_6_F3_1.9 (1/m)", 1.9, "LEM"),
               ("Extinction LEM_5_F3_2.3 (1/m)", 2.3, "LEM")]
HEIGHTS_DEFAULT = (1.5, 1.9, 2.3)


def instr(room, meas):
    """Geraete des Raums, die in den Messdaten des Laufs vorhanden sind."""
    return [i for i in INSTR.get(room, []) if i[0] in meas]


def widmann(ch):
    return (638.0 / LAMBDA[ch]) ** -1.0088


def sigma_clip(v, window=51, thr=0.5, minp=3):
    s = pd.Series(v)
    med = s.rolling(window, center=True, min_periods=minp).median().to_numpy()
    res = v - med
    sd = pd.Series(res).rolling(window, center=True, min_periods=minp).std().to_numpy()
    out = v.copy()
    bad = np.abs(res) > thr * sd
    out[bad] = med[bad]
    return out


# LEM-Filter fuer den Vergleich mit LEDSA (compare_table, ledsa_h2_fouling). Seit 2026-11-20 (Pruefung, Punkt a) dieselbe Kette wie
# LEDSA: Abschalt-Extremwerte |k| > firetest_pipeline.PLOT_MASK_K auf NaN, dann sigma_clip (51 s, 0,5 sigma) auf dem 1-s-
# Raster der Messdaten, danach in compare_table das 11-s-Mittel wie bei LEDSA. Bis dahin "median" =
# firetest_pipeline.mask_spikes (25-s-Median): die Spitze der LEM blieb hoeher als die gleich hohe LEDSA-Spitze nach dem
# Sigma-Clipping -> LEDSA/LEM an der Spitze 0-4,4 % zu niedrig. Als Gegenprobe weiter in compare_table (peak_lem_median).
LEM_FILTER = "sigma_clip"


def lem_filter(k, how=None):
    sys.path.insert(0, str(REPO / "1_Measurements" / "_Scripts"))
    import firetest_pipeline as fp
    if (how or LEM_FILTER) == "median":
        return fp.mask_spikes(k)
    a = np.asarray(k, dtype=float).copy()
    a[np.abs(a) > fp.PLOT_MASK_K] = np.nan
    return sigma_clip(a)


def load_ledsa(f, ch):
    hdr = [l for l in open(f, encoding="utf-8") if l.startswith("#")]
    centers = [float(x) for x in next(l for l in hdr if "Layer_center" in l).split(",")[1:]] if any(
        "Layer_center" in l for l in hdr) else None
    if centers is None:
        b = [float(x) for x in next(l for l in hdr if "Layer_bottom" in l).split(",")[1:]]
        t = [float(x) for x in next(l for l in hdr if "Layer_top" in l).split(",")[1:]]
        centers = [(x + y) / 2 for x, y in zip(b, t)]
    cols = hdr[-1].lstrip("# ").strip().split(",")
    d = pd.read_csv(f, comment="#", header=None, names=cols)
    # Verdeckte Bilder vor der Zuendung entfernen (seit 2026-10-21): vor der Zuendung ist k ~ 0 (Rauschen <= 0,006 1/m);
    # ein Bild mit t <= 0 und k > PRE_K_MAX in irgendeiner Schicht ist verdeckt (Person beim Zuenden vor dem Streifen,
    # z. B. F1U uvcb_160 bei -4 s: k bis 2,3 1/m, nhep_600_R1 -4 s: 9,8 1/m). Ueber die Interpolation auf das 1-s-Raster
    # floss es anteilig in den Nullwert bei t = 0 ein und machte die unteren F1-Schichten nach dem Erloeschen dauerhaft
    # negativ ("Nullzone"). Die Nullung bei t = 0 (Einzelwert, Paper) bleibt; nur das ungueltige Bild faellt heraus.
    # Seit 2026-10-28 ebenso das ERSTE Bild nach der Zuendung (geht ueber die Interpolation in den Wert bei t = 0 ein):
    # nhep_220_600_R2 F1U (B4) +1 s verdeckt, k bis 49 1/m -> Schichten 0-0,6 m den ganzen Lauf -31...-0,75 1/m. Eigene
    # Schwelle POST_K_MAX, weil dort schon Rauch sein kann: erstes Bild nach der Zuendung (1-9 s) in allen uebrigen
    # Ergebnissen <= 0,084 1/m (b30_300_R2 F1), verdeckt 33-49 1/m. Spaetere verdeckte Einzelbilder (F1U bis ~11 1/m bei
    # 11-18 s) faengt das Sigma-Clipping, sie gehen nicht in die Nullung ein.
    lay = [c for c in cols if c.startswith("layer")]
    t_all, kmax = d.iloc[:, 0].to_numpy(float), d[lay].max(axis=1).to_numpy(float)
    occl = (t_all <= 0) & (kmax > PRE_K_MAX)
    after = np.flatnonzero(t_all > 0)
    if after.size and kmax[after[0]] > POST_K_MAX:
        occl[after[0]] = True
    d = d[~occl]
    t_raw = d.iloc[:, 0].to_numpy(float)
    grid = np.arange(T_GRID[0], T_GRID[1] + 1, dtype=float)
    i0 = int(np.argmin(np.abs(grid)))
    # nicht ueber Aufnahmeluecken interpolieren (seit 2026-10-14: nhep_220_600_R1 B3 969 s ohne Bilder, der Stapel lief
    # sonst als Gerade durch das Plateau); Rasterpunkt NaN, wenn das naechste Bild > GAP_S entfernt ist
    j_near = np.clip(np.searchsorted(t_raw, grid), 1, len(t_raw) - 1)
    far = np.minimum(np.abs(t_raw[j_near] - grid), np.abs(t_raw[j_near - 1] - grid)) > GAP_S
    out = {}
    for j, z in enumerate(centers):
        v = np.interp(grid, t_raw, d[f"layer{j}"].to_numpy(float), left=np.nan, right=np.nan)
        v[far] = np.nan
        base = v[i0] if np.isfinite(v[i0]) else np.nanmean(v[:10])
        out[z] = sigma_clip((v - base) * widmann(ch))
    return grid, out


def window_mean(v, t, tt, half=HALF):
    m = (t >= tt - half) & (t <= tt + half)
    x = v[m]
    x = x[np.isfinite(x)]
    return np.nan if x.size == 0 else float(x.mean())


def result_files(work, ch, ref):
    """LEDSA-Ergebnisdateien je LED-Array eines Arbeitsordners (Kamera oder stacked_<Raum>) fuer eine Referenzgroesse:
    LEDSA >= 0.11 legt je Groesse einen Unterordner linear/<Groesse>/ an, der fruehere LEDSA-Stand schrieb direkt nach linear/."""
    fdir = work / "analysis" / "extinction_coefficients" / "linear"
    if (fdir / ref).is_dir():
        fdir = fdir / ref
    return sorted(fdir.glob(f"*channel_{ch}_{ref}_led_array_*.csv"))


def collect(base, room, ref, ch=None):
    """LEDSA-Ergebnisse {(Quelle, Array): ((grid, prof), Stil, Ordner)} fuer eine Referenzgroesse. Kamera-Ordner (untere,
    obere) und Kanal aus ledsa_h2_config.STACKS (z. B. F2: F2L_B1/F2U_J1, Kanal 1; F2K: F2LL_B3/F2LU_B2, Kanal 0)."""
    from ledsa_h2_config import stack_channel, stack_dirs
    sets = {}
    dirs = {p.name: p for p in base.iterdir() if p.is_dir()}
    names = [d.name for d in stack_dirs(base.name, room)]
    ch = stack_channel(base.name, room) if ch is None else ch
    if len(names) == 1:                                   # Einzelkamera-Raum (F1U, F3U)
        sources = (("single camera", names[0], dict(color="k", lw=1.2)),)
    else:
        sources = (("stacked", f"stacked_{room}", dict(color="k", lw=1.4)),
                   ("lower camera", names[0], dict(color="C0", lw=0.9, ls="--")),
                   ("upper camera", names[1], dict(color="C3", lw=0.9, ls=":")))
    for label, sub, style in sources:
        if sub is None or sub not in dirs:
            continue
        for f in result_files(base / sub, ch, ref):
            arr = int(re.search(r"led_array_(\d+)", f.name).group(1))
            grid, prof = load_ledsa(f, ch)
            apply_saturation(base, room, sub, arr, grid, prof, ref)
            if label == "single camera":
                apply_layer_validity(base / sub, arr, prof)
            sets[(label, arr)] = ((grid, prof), style, sub)
    return sets


def covered_layers(A):
    """Schichten zwischen der tiefsten und der hoechsten LED-Schicht einer Kamera (Pfadmatrix A, Strahlen x Schichten):
    je Strahl die beruehrte Schicht, die am weitesten von der Kameraschicht (von allen Strahlen beruehrt) entfernt liegt,
    ist die Schicht seiner LED. Ausserhalb endet kein Strahl. -> (bool je Schicht, Kameraschicht)"""
    nz = np.asarray(A) > 1e-9
    common = np.flatnonzero(nz.all(axis=0))
    cam = int(np.round(common.mean())) if common.size else int(np.argmax(nz.sum(axis=0)))
    ends = [idx[np.argmax(np.abs(idx - cam))] for idx in (np.flatnonzero(r) for r in nz) if idx.size]
    cov = np.zeros(nz.shape[1], bool)
    cov[min(ends):max(ends) + 1] = True
    return cov, cam


def invalid_layers(A):
    """Schichten einer Einzelkamera ohne Strahlinformation (seit 2026-10-29, Begruendung: METHODS.md §6.4):
    unterste Schicht 0-0,1 m (Spread 4-640 m, dort endet kaum/keine LED) und Schichten unterhalb der untersten
    ausgewerteten LED (kein Strahl endet dort, der Wert kaeme nur aus der Glaettung; F1U mit B4 bis 0,25-0,46 m).
    Schichten mit grossem Spread, aber Strahlinformation bleiben (reduzierte Aufloesung, als Unsicherheit ausgewiesen)."""
    cov, _ = covered_layers(A)
    bad = ~cov
    bad[0] = True
    return bad


def apply_layer_validity(work, arr, prof):
    """Einzelkamera (F1U, F3U): Schichten ohne verwertbare Strahlinformation (invalid_layers) auf NaN."""
    f = work / f"led_array_{arr}_distances_per_layer.txt"
    if not f.exists():
        return
    bad = invalid_layers(np.loadtxt(f))
    for j, z in enumerate(sorted(prof)):
        if bad[j]:
            prof[z] = np.full_like(prof[z], np.nan)


# wie ledsa_h2_saturation: Hauptgroesse SNR_MIN / W_MAX_MAIN, Rohauslese THRESH / W_MAX
# aus ledsa_h2_config (eine Quelle mit ledsa_h2_saturation, seit 2026-11-20); als Modulnamen, damit
# ledsa_h2_method_sens sie je Variante umsetzen kann
SAT_SNR, SAT_WMAX_MAIN, SAT_WMAX = SAT_SNR_MIN, SAT_W_MAX_MAIN, SAT_W_MAX
SAT_UB = SAT_U_B          # U_B der Kameras ohne optisches Schwarz (B4); Sensitivitaet 0,1 / 0,3 (Zeilen u_b in der Datei)


def apply_saturation(base, room, sub, arr, grid, prof, ref="sum_col_val"):
    """Ungueltige (t, Schicht) auf NaN setzen, wenn runs/<Lauf>/plots_h2/saturation_<Raum>.csv.gz existiert
    (ledsa_h2_saturation.py flag); Zuordnung zum 1-s-Raster ueber das naechste Bild (Abstand <= 3 s). Quelle: gestapelt
    bzw. Kamera aus dem Ordnernamen (F2L_B1 -> B1). Schichtreihenfolge = LEDSA layer0..n (unten -> oben, wie die Header).
    Kriterium je Referenzgroesse (Spalte bezug): REF_MAIN -> SNR-Kriterium (Schwelle SAT_SNR, Anteil > SAT_WMAX_MAIN;
    ohne optisches Schwarz U_B). sum_col_val -> Saettigung der Rohauslese (Schwelle SAT_THRESH, Anteil > SAT_WMAX) ODER
    das SNR-Kriterium der Hauptgroesse: seit LEDSA 0.13.0 wird die Rohauslese-Pruefung mit dem Fernfeld-Sockel gebildet und
    erkennt die Unterlesung im dichten Rauch nicht mehr (b30-Spitzen 0,66-0,77 standen als gueltig in den Tabellen,
    Pruefung 2026-11-20); dieselben Strahlen sind fuer sum_col_val ebenso unbrauchbar."""
    f = base / "plots_h2" / f"saturation_{room}.csv.gz"
    if not f.exists():
        return
    d = pd.read_csv(f)
    src = sub if sub.startswith("stacked") else sub.split("_")[1]
    d = d[(d.quelle == src) & (d.led_array == arr)]
    # Zeilen mit u_b (Raeume mit B4): nur die gewaehlte U_B-Variante (seit 2026-11-20 gibt es 0,1 / 0,2 / 0,3)
    ub_ok = d.u_b.isna() | np.isclose(d.u_b, SAT_UB) if "u_b" in d else True
    main = (d[(d.bezug == REF_MAIN) & np.isclose(d.schwelle, SAT_SNR) & ub_ok], SAT_WMAX_MAIN)
    if ref == REF_MAIN:
        crits = [main]
    elif ref == "sidebg_sum_col_val":         # alter Stand (frueherer LEDSA-Stand, bis 2026-11): U_B 0,2, Schwelle 0,1, Anteil 0,5
        crits = [(d[(d.bezug == ref) & np.isclose(d.u_b, 0.2) & np.isclose(d.schwelle, SAT_THRESH)], SAT_WMAX)]
    else:
        crits = [(d[(d.bezug == "sum_col_val") & np.isclose(d.schwelle, SAT_THRESH)], SAT_WMAX), main]
    for dc, w_max in crits:
        if dc.empty:
            continue
        for j, z in enumerate(sorted(prof)):
            g = dc[dc.layer == j].sort_values("t_s")
            if g.empty:
                continue
            t, w = g.t_s.to_numpy(float), g.anteil.to_numpy(float)
            i = np.clip(np.searchsorted(t, grid), 1, len(t) - 1)
            i = np.where(np.abs(t[i - 1] - grid) < np.abs(t[i] - grid), i - 1, i)
            # Zuordnung bis GAP_S (wie die Interpolation in load_ledsa; bis 2026-11-20 3 s -> Rasterpunkte 3-8 s neben
            # einer Bildluecke blieben ungemaskt; damals 0 Faelle)
            bad = (np.abs(t[i] - grid) <= GAP_S) & (w[i] > w_max)
            prof[z] = np.where(bad, np.nan, prof[z])


def load_meas(run):
    """Messdaten des Laufs; LEM-Ausfaelle laut h2_meta.QC_INVALID_FROM (single source) ab der ersten ungueltigen Zeit
    auf NaN (nhep_220_600_R1 LEM_2 ab 1354 s lag sonst im Plateau-Fenster, plateau_window)."""
    sys.path.insert(0, str(REPO / "1_Measurements" / "_Scripts"))
    import h2_meta
    meas = pd.read_csv(REPO / "1_Measurements" / run / "1_Processed_data" / f"{run}_processed.csv", comment="#",
                       encoding="utf-8-sig")
    t = meas["Time (s)"].to_numpy(float)
    for (r, col), t0 in h2_meta.QC_INVALID_FROM.items():
        if r == run and col in meas:
            meas.loc[t >= t0, col] = np.nan
    return meas, t


PLATEAU = (1200.0, 1900.0)      # s; Ende je Lauf hoechstens die Lueftung (plateau_window)


def t_vent(run):
    """Lueftung ("Fenster F3 auf") in s nach der Zuendung: Start_ventilation (hh:mm:ss) minus Start_time (hh:mm) aus dem
    Kopf der processed-CSV (wie h2_events.vent_s in ledsa_h2_fouling.t_vent_of)."""
    f = REPO / "1_Measurements" / run / "1_Processed_data" / f"{run}_processed.csv"
    hdr = {}
    with open(f, encoding="utf-8-sig") as fh:
        for line in fh:
            if not line.startswith("#"):
                break
            m = re.match(r"#\s*([^:]+):\s*(.*)", line.strip())
            if m:
                hdr[m.group(1).strip()] = m.group(2).strip()
    sec = lambda s: sum(float(x) * w for x, w in zip(s.split(":"), (3600, 60, 1)))  # noqa: E731
    return sec(hdr["Start_ventilation"]) - sec(hdr["Start_time"])


def plateau_window(run):
    """Plateau = durchmischter Raum nach dem Brand, vor der Lueftung: 1200 s bis min(1900 s, Lueftung). Seit
    2026-11-26; vorher fest 1200-1900 s, das in 11 von 12 Laeufen in die Lueftung reichte (nhep_220_300_R1/R2 ab 1527/1506 s,
    die uebrigen ab 1818-1891 s; nur uvcb_160_075_R1 mit 2008 s nicht)."""
    return PLATEAU[0], min(PLATEAU[1], t_vent(run))


def compare_table(run, room, refs=REFS, write=True):
    """LEDSA/LEM an den LEM-Hoehen je Referenzgroesse, Quelle und Array: Spitze (11-s-Mittel, 60-900 s) und Plateau
    (Mittel ueber plateau_window: 1200 s bis min(1900 s, Lueftung)). LEM mit lem_filter (seit 2026-11-20 wie LEDSA Sigma-Clipping; Gegenprobe
    25-s-Median in peak_lem_median / ratio_peak_lemmedian); LEDSA naechste Schicht zur LEM-Hoehe.
    Beide nur ueber Zeiten mit gueltiger LEM (QC-Maske), Plateau nur bei >= 100 s (plateau_valid_s). Mit
    Saettigungsmaske (apply_saturation): Spitze nur, wenn LEDSA um die LEM-Spitze (+-10 s) gueltig ist; Plateau nur bei
    >= 100 s gueltiger LEDSA-Werte, sonst NaN.
    -> runs/<Lauf>/plots_h2/ledsa_vs_lem_<Raum>.csv (write=False: nur zurueckgeben, fuer ledsa_h2_method_sens)"""
    meas, tm = load_meas(run)
    p0, p1 = plateau_window(run)
    sm = lambda v: pd.Series(v).rolling(11, center=True, min_periods=6).mean().to_numpy()
    rows = []
    for ref in refs:
        for (label, arr), ((grid, prof), _, sub) in collect(RUNS / run, room, ref).items():
            pk, pl = (grid >= 60) & (grid <= 900), (grid >= p0) & (grid <= p1)
            for col, h, typ in [i for i in instr(room, meas) if i[2] == "LEM"]:
                zc = min(prof, key=lambda zz: abs(zz - h))
                v = sm(prof[zc])
                lem = np.interp(grid, tm, sm(lem_filter(meas[col].to_numpy(float))))
                lem_md = np.interp(grid, tm, sm(lem_filter(meas[col].to_numpy(float), "median")))
                # beide Groessen nur dort, wo die LEM gueltig ist (QC_INVALID_FROM -> NaN), sonst ungleiche Fenster
                ok = np.isfinite(lem)
                # Spitze nur vergleichbar, wenn LEDSA um die LEM-Spitze (+-10 s) gueltig ist (Saettigungsmaske)
                i_pk = np.flatnonzero(pk & ok)[np.nanargmax(lem[pk & ok])]
                # LEDSA an der LEM-Spitze +-10 s vollstaendig gueltig (wie ledsa_h2_fouling; bis 2026-11-20 .any(),
                # damals in allen 27 Raeumen gleiches Ergebnis)
                pk_ok = np.isfinite(v[(grid >= grid[i_pk] - 10) & (grid <= grid[i_pk] + 10)]).all()
                rows.append(dict(reference_property=ref, source=sub, led_array=arr, z_lem_m=h, z_layer_m=round(zc, 3),
                                 peak_ledsa=np.nanmax(v[pk & ok]) if pk_ok else np.nan, peak_lem=np.nanmax(lem[pk & ok]),
                                 peak_lem_median=np.nanmax(lem_md[pk & ok]),
                                 # Plateau: LEDSA und LEM ueber dieselben Zeiten (beide gueltig); bis 2026-10-15 lief das
                                 # LEM-Mittel ueber alle gueltigen LEM-Zeiten, auch wo LEDSA maskiert war oder die Serie
                                 # schon geendet hatte (nhep_300_R1 F3: 1,17-1,19 statt ~0,97)
                                 plateau_ledsa=np.nanmean(v[pl & ok & np.isfinite(v)]) if (pl & ok & np.isfinite(v)).sum() >= 100 else np.nan,
                                 plateau_lem=np.nanmean(lem[pl & ok & np.isfinite(v)]) if (pl & ok & np.isfinite(v)).sum() >= 100 else np.nan,
                                 plateau_valid_s=int((pl & ok & np.isfinite(v)).sum())))
    d = pd.DataFrame(rows)
    if d.empty:                     # z. B. F1 ab 12.08. 14:20: keine LEM im Raum -> keine Vergleichstabelle
        print(f"[--] {run} {room}: keine LEM im Raum -> keine Vergleichstabelle")
        return d
    d["ratio_peak"] = d.peak_ledsa / d.peak_lem
    d["ratio_plateau"] = d.plateau_ledsa / d.plateau_lem
    d["ratio_peak_lemmedian"] = d.peak_ledsa / d.peak_lem_median
    if not write:
        return d
    f = RUNS / run / "plots_h2" / f"ledsa_vs_lem_{room}.csv"
    d.to_csv(f, index=False, float_format="%.4f")
    print(f"[ok] {f}")
    return d


def main(run, room, ref=REFS[0]):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    base = RUNS / run
    out = base / "plots_h2"
    out.mkdir(exist_ok=True)
    sfx = "" if ref == REFS[0] else "_" + ref.split("_")[0]                  # Sensitivitaet: _bgsub
    sets = collect(base, room, ref)
    meas, tm = load_meas(run)
    with ps.paper_style(9):
        w = ps.figsize_single()[0]
        fig, axs = plt.subplots(1, len(TIMES), figsize=(w, w * 0.42), sharey=True)
        for ax, tt in zip(axs, TIMES):
            for (label, arr), ((grid, prof), style, _) in sets.items():
                z = np.array(sorted(prof)); k = np.array([window_mean(prof[zz], grid, tt) for zz in z])
                ax.plot(k, z, alpha=1.0 if arr == 0 else 0.55, **style)
            for col, h, typ in INSTR.get(room, []):
                if col in meas:
                    i = int(np.argmin(np.abs(tm - tt)))
                    ax.plot(meas[col].iloc[i], h, "D" if typ == "LEM" else "s", ms=4, mfc="w" if typ == "SICK" else "k",
                            mec="k", zorder=5)
            ax.set_title(rf"$t$ = {tt}\,s")
            ax.set_xlabel(r"$k$ / m$^{-1}$")
            ax.set_xlim(left=0)
            ax.grid(True, alpha=0.2)
        axs[0].set_ylabel(r"$z$ / m")
        axs[0].set_ylim(0, 2.55)
        from matplotlib.lines import Line2D
        labels = list(dict.fromkeys(lab for lab, _ in sets))                # Quellen in Reihenfolge, je einmal
        style_of = {lab: st for (lab, _), (_, st, _) in sets.items()}
        src_handles = [Line2D([], [], label=f"LEDSA {lab}", **style_of[lab]) for lab in labels]
        handles = src_handles + ([Line2D([], [], ls="none", marker="D", mfc="k", mec="k", ms=4, label="LEM")]
                                 if any(t == "LEM" for _, _, t in instr(room, meas)) else [])
        if any(t == "SICK" for _, _, t in instr(room, meas)):
            handles.append(Line2D([], [], ls="none", marker="s", mfc="w", mec="k", ms=4, label="SICK"))
        fig.tight_layout(rect=(0, 0.12, 1, 1))
        fig.legend(handles=handles, loc="lower center", ncol=len(handles), frameon=False, fontsize=7)
        for ext in ("png", "pdf"):
            fig.savefig(out / f"ledsa_profiles_{room}{sfx}.{ext}")
        plt.close(fig)
        # Zeitreihen an den LEM-Hoehen
        fig, axs = plt.subplots(1, 3, figsize=(w, w * 0.36), sharey=True)
        sys.path.insert(0, str(REPO / "1_Measurements" / "_Scripts"))
        import firetest_pipeline as fp                      # Entstoerung wie Matrix/Overlays (nur Plot)
        top = 0.0
        lems = {h: col for col, h, typ in instr(room, meas) if typ == "LEM"}
        for ax, h in zip(axs, HEIGHTS_DEFAULT):          # Panels immer 1,5 / 1,9 / 2,3 m, LEM dort, wo vorhanden
            if h in lems:
                lem = fp.mask_spikes(meas[lems[h]].to_numpy(float))
                ax.plot(tm, lem, color="0.6", lw=0.8, label="LEM")
                top = max(top, np.nanpercentile(lem[(tm > 0) & (tm < T_GRID[1])], 99.5))
            for (label, arr), ((grid, prof), style, _) in sets.items():
                zc = min(prof, key=lambda zz: abs(zz - h))
                ax.plot(grid, prof[zc], alpha=1.0 if arr == 0 else 0.55, **style)
                if not lems and np.isfinite(prof[zc]).any():          # ohne LEM im Raum: Skala aus LEDSA
                    top = max(top, np.nanpercentile(prof[zc], 99.5))
            ax.set_title(rf"$z$ = {h}\,m")
            ax.set_xlabel(r"$t$ / s"); ax.set_xlim(-30, T_GRID[1]); ax.grid(True, alpha=0.2)
        axs[0].set_ylim(-0.05, 1.4 * top)
        axs[0].set_ylabel(r"$k$ / m$^{-1}$")
        fig.tight_layout(rect=(0, 0.13, 1, 1))
        ts_handles = ([Line2D([], [], color="0.6", lw=0.8, label="LEM")] if lems else []) + src_handles
        fig.legend(handles=ts_handles, loc="lower center", ncol=len(ts_handles), frameon=False, fontsize=7)
        for ext in ("png", "pdf"):
            fig.savefig(out / f"ledsa_timeseries_{room}{sfx}.{ext}")
        plt.close(fig)
    print(f"[ok] {out}")


if __name__ == "__main__":
    for r in REFS:                                  # Abbildungen je vorhandener Referenzgroesse, dann Vergleichstabelle
        if collect(RUNS / sys.argv[1], sys.argv[2], r):
            main(sys.argv[1], sys.argv[2], r)
    compare_table(sys.argv[1], sys.argv[2])
