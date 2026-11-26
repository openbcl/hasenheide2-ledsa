# -*- coding: utf-8 -*-
r"""Gueltigkeit der LEDSA-Strahlen in dichtem Rauch und Markierung der betroffenen (t, z).

Anlass (2026-10-14): in dichtem Rauch kommt entlang der 4,5-5 m langen LED-2.1-Strahlen kaum noch LED-Licht an
(b30_220_300_R3 F2: T 1e-5 bis 5e-3); die LED-Box enthaelt dann ueberwiegend Sockel (Streulicht, Rauchleuchten) bzw.
Rauschen, und LEDSA liefert eine Untergrenze statt k. Seit LEDSA 0.13.0 (METHODS.md) liefert LEDSA den Sockel
selbst (Fernfeld-Sockel farbg_pedestal, Groesse farbg_sum_col_val = Box-Summe - Sockel); die eigene Seitenband-Messung
(frueherer LEDSA-Stand) entfaellt.

flag <Lauf> <Raum> [SNR]: je Kamera des Stapels aus analysis/channel<k>/<img>_led_positions.csv (LEDSA 0.13.0:
  id, line, sum, avg, max, farbg_sum, farbg_pedestal) und der Referenz wie LEDSA (Mittel ueber ref_img_indices der
  config_analysis.ini, sonst img_id <= 10). Kriterien (Spalte bezug):
  - REF_MAIN (farbg_sum_col_val, Hauptgroesse; seit 2026-11-11): Strahl ungueltig, wenn farbg_sum < SNR x sigma_sum
    (Leserauschen der Box-Summe je Lauf/Kamera, inventory/ledsa_read_noise.csv aus ledsa_h2_noise.py; SNR Standard 3,
    Sensitivitaet SNR_SENS). Kameras ohne optisches Schwarz (B4, sigma NaN): U_B-Kriterium mit dem Fernfeld-Sockel
    (ungueltig, wenn farbg_sum <= 0 oder ein relativer Sockelfehler U_B die optische Dicke um > THRESH verschiebt,
    db = U_B (P / S_korr + P0 / S0_korr), nur fuer b_korr > B_MIN); dort fuer alle SNR-Zeilen gleich (u_b = U_B).
    Raeume mit B4 zusaetzlich Zeilen schwelle = SNR_MIN mit u_b aus UB_SENS (0,1 / 0,3; seit 2026-11-20).
    Schicht ungueltig bei Weglaengen-Anteil > W_MAX_MAIN (0,5; bis 2026-11-19 0,25).
    Zusaetzlich seit 2026-11-25 die Sockel-Zone (ped_zone, nur Einzelkamera-Profile, alle REF_MAIN-Zeilen): LEDs mit
    stark springendem Fernfeld-Sockel (eine Bandseite mit wenigen Pixeln, weil die zweite Leiste derselben Kamera < 150 px
    daneben liegt; LEDSA nimmt das Minimum der Seiten -> Sockel zu tief) sind bei farbg < SAT_PED_SNR x Sprung
    ungueltig; dann Schichten ab SAT_PED_MARGIN vor diesen LEDs bis zum Leistenende (von der Kamera weg) gesperrt.
    Gestapelte Profile nicht (dort sum/farbg 0,96-1,005 ohne Delle, b30_220_300_R2/R3).
  - sum_col_val (Rohauslese, Sensitivitaet): gesaettigt, wenn Box - Sockel <= 0 oder die rohe optische Dicke um
    > Schwelle unterschaetzt ist (b_meas = -ln(S/S0) gegen b_korr = -ln((S - P)/(S0 - P0)), nur fuer b_korr > B_MIN);
    Schicht ungueltig bei Anteil > W_MAX (0,5).
  Je Bild und Schicht: Anteil der Weglaenge (led_array_*_distances_per_layer.txt; Zeilen wie LEDSA: Indexdatei
  rueckwaerts, ExtinctionCoefficients.calc_distance_array) aus ungueltigen Strahlen; gestapelt = beide Kameras zusammen
  (Bildpaare per Experiment_Time, Toleranz 3 s wie -as).
  -> plots_h2/saturation_<Raum>.csv.gz (bezug, schwelle, u_b, quelle, led_array, t_s, layer, anteil) + Zusammenfassung.
Gesetzte Kriterien (keine abgeleiteten Werte): SNR 3 und Anteil 0,5 (Festlegung 2026-11-19 nach Test B an b30_300_R2/R3:
mit 0,25 waren bei R3 zwischen 600 und 1200 s 36 % der (t, Schicht) gesperrt, mit 0,5 7 %, alte Maske 4 %; vorher
0,25 laut METHODS.md), U_B 0,2 / Schwelle 10 % / Anteil 0,5 (bisherige Kriterien). Fernfeld 150 300 bleibt
(Test B: 25 60 hebt LEDSA/LEM am Plateau nur um ~1 Prozentpunkt und macht die Maske strenger).
Aufruf: hh2-venv oder ledsa-Env.
"""
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ledsa_h2_config import (REF_MAIN, SAT_PED_JIT, SAT_PED_MARGIN, SAT_PED_SNR, SAT_SNR_MIN, SAT_TAU_MAX,  # noqa: E402
                             SAT_THRESH, SAT_U_B, SAT_W_MAX, SAT_W_MAX_MAIN, STACKS, STRIP_WINDOWS, cam_channel)

RUNS = Path(os.environ.get("H2_LEDSA_RUNS", HERE / "runs"))
NOISE = HERE / "inventory" / "ledsa_read_noise.csv"
SNR_MIN = SAT_SNR_MIN          # Werte in ledsa_h2_config (eine Quelle, seit 2026-11-20)
SNR_SENS = (2.0, 3.0, 3.6, 5.0)  # 3,6 = 3 x 1,2 (Rauschen im Rauch 1,1-1,3 x sigma_Kamera, Pruefung 2026-11-20 b)
W_MAX_MAIN = SAT_W_MAX_MAIN   # seit 2026-11-19: 0,5 (vorher 0,25)
THRESH = SAT_THRESH
THRESH_SENS = (0.05, 0.10, 0.20)
B_MIN = 0.1
W_MAX = SAT_W_MAX
U_B = SAT_U_B                 # gesetzter relativer Fehler des Sockels (Kameras ohne optisches Schwarz)
UB_SENS = (0.1, 0.3)          # Sensitivitaet U_B (B4), Zeilen schwelle = SNR_MIN, u_b = 0,1 / 0,3 (seit 2026-11-20, Pruefung e)
TOL_S = 3.0
# Spalten der Schritt-3-Dateien je Anzahl (LEDSA 0.13.0 mit Fernfeld-Sockel 7, ohne 5; frueherer LEDSA-Stand 6 mit bgsub)
COLS = {5: ["led_id", "line", "sum", "avg", "max"],
        6: ["led_id", "line", "sum", "avg", "max", "bgsub"],
        7: ["led_id", "line", "sum", "avg", "max", "farbg", "ped"]}


def workdir(run, cam):
    a = pd.read_csv(HERE / "setup" / "ledsa_camera_assignment.csv", comment="#")
    r = a[(a.run == run) & (a.cam == cam)].iloc[0]
    return r, RUNS / run / f"{r.position_id}_{cam}"


def radius(work):
    return int(re.search(r"search_area_radius = (\d+)", (work / "config.ini").read_text(encoding="utf-8")).group(1))


def read_sigma(run, cam):
    """Leserauschen der Box-Summe (ledsa_h2_noise.py); NaN ohne Eintrag bzw. ohne optisches Schwarz."""
    if not NOISE.exists():
        return np.nan
    d = pd.read_csv(NOISE, comment="#")
    r = d[(d.run == run) & (d.cam == cam)]
    return float(r.sigma_sum.iloc[0]) if len(r) else np.nan


def load_sums(work, ch=1):
    rows = []
    for f in (work / "analysis" / f"channel{ch}").glob("*_led_positions.csv"):
        img = int(f.name.split("_")[0])
        d = pd.read_csv(f, comment="#", header=None, skipinitialspace=True)
        d.columns = COLS[d.shape[1]]
        d["img_id"] = img
        rows.append(d[["img_id"] + [c for c in ("led_id", "line", "sum", "farbg", "ped") if c in d]])
    return pd.concat(rows)


def ray_table(run, cam):
    """Strahl-Tabelle je (Bild, LED): Box-Summe sum, Fernfeld-Sockel ped (N x Sockel je Pixel, von LEDSA) und farbg =
    sum - ped, Referenz sum0 / ped0 / farbg0, Experiment_Time t_exp; Attribut sigma = Leserauschen der Box-Summe."""
    _, work = workdir(run, cam)
    ch = cam_channel(run, cam)
    s = load_sums(work, ch)
    if "ped" not in s:
        raise SystemExit(f"[--] {work.name}: Schritt-3-Dateien ohne Fernfeld-Sockel (LEDSA 0.13.0 mit farfield_distances)")
    # Referenz wie LEDSA: ref_img_indices aus config_analysis.ini (ledsa_h2_config.select_ref_images), sonst img_id <= 10
    m = re.search(r"ref_img_indices = ([\d ]+)\s*$", (work / "config_analysis.ini").read_text(encoding="utf-8"), re.M)
    refs = [int(v) for v in m.group(1).split()] if m else list(range(1, 11))
    ref = s[s.img_id.isin(refs)].groupby("led_id")[["sum", "ped", "farbg"]].mean()
    s = s.join(ref, on="led_id", rsuffix="0")
    info = pd.read_csv(work / "analysis" / "image_infos_analysis.csv")
    info.columns = ["img_id", "name", "time", "t_exp"]
    s = s.merge(info[["img_id", "t_exp"]], on="img_id")
    s.attrs["sigma"] = read_sigma(run, cam)
    return s, work


def mark(s, thresh, bezug=REF_MAIN, u_b=U_B):
    """Spalte sat (Strahl ungueltig). bezug = REF_MAIN: thresh = SNR-Schwelle, ungueltig bei farbg < thresh x sigma; ohne
    sigma (kein optisches Schwarz) U_B-Kriterium mit dem Fernfeld-Sockel (Schwelle THRESH). bezug = "sum_col_val":
    gesaettigt, wenn S - P <= 0 oder die rohe optische Dicke um > thresh unterschaetzt ist."""
    s = s.copy()
    sig, sig0 = s["farbg"], s["farbg0"]
    if bezug == "sum_col_val":
        b_meas = -np.log(s["sum"] / s["sum0"])
        b_korr = -np.log((sig / sig0).where(sig > 0))
        s["sat"] = (sig <= 0) | ((b_korr > B_MIN) & (1 - b_meas / b_korr > thresh))
    elif np.isfinite(s.attrs.get("sigma", np.nan)):
        s["sat"] = sig < thresh * s.attrs["sigma"]
    else:
        with np.errstate(all="ignore"):
            bk = -np.log((sig / sig0).where(sig > 0))
            db = u_b * (s.ped / sig + s.ped0 / sig0)
        s["sat"] = (sig <= 0) | ((bk > B_MIN) & (db / bk > THRESH))
    if bezug != "sum_col_val" and SAT_TAU_MAX is not None:     # Probelauf Messgrenze (ledsa_h2_config.SAT_TAU_MAX)
        with np.errstate(all="ignore"):
            s["sat"] = s["sat"] | (-np.log((sig / sig0).where(sig > 0)) > SAT_TAU_MAX)
    return s


def ray_flags(run, cam, thresh=SNR_MIN, bezug=REF_MAIN, u_b=U_B):
    s, work = ray_table(run, cam)
    return mark(s, thresh, bezug, u_b), work


def layer_fraction(s, work, arr):
    # Zeilen der Weglaengen-Matrix wie LEDSA: Experiment.leds in Reihenfolge der Indexdatei, Matrix rueckwaerts
    ids = np.loadtxt(work / "analysis" / f"led_array_indices_{arr:03d}.csv", dtype=int)[::-1]
    A = np.loadtxt(work / f"led_array_{arr}_distances_per_layer.txt")
    sat = s[s.led_id.isin(ids)].pivot(index="t_exp", columns="led_id", values="sat").reindex(columns=ids)
    F = sat.to_numpy(float)
    return sat.index.to_numpy(float), F @ A, np.ones_like(F) @ A          # ungueltige bzw. gesamte Weglaenge je Schicht


def w_limit(bezug):
    return W_MAX_MAIN if bezug == REF_MAIN else W_MAX


def ped_jitter(s):
    """Sprung des Fernfeld-Sockels je LED von Bild zu Bild (std der ersten Differenz / sqrt 2, t > 0); unempfindlich
    gegen den langsamen Verlauf des Sockels im Brand."""
    p = s[s.t_exp > 0].sort_values("t_exp")
    return p.groupby("led_id").ped.apply(lambda v: np.std(np.diff(v.to_numpy())) / np.sqrt(2) if len(v) > 2 else np.nan)


def ped_zone(s, work, arr):
    """Sockel-Zone (2026-11-25) fuer ein Einzelkamera-Profil: LEDs mit stark springendem Sockel (Sprung >
    SAT_PED_JIT x Median der Leiste) sind ungueltig, wo farbg < SAT_PED_SNR x Sprung. Gibt es in einem Bild solche
    LEDs, werden alle Schichten von SAT_PED_MARGIN vor der kameranaechsten dieser LEDs bis zum Leistenende auf der von
    der Kamera abgewandten Seite gesperrt (oberhalb der Kamera nach oben, unterhalb nach unten): die Inversion gleicht
    deren zu kleine optische Dicke in den Schichten dahinter aus (b30_220_300_R2 F2L B1: Delle 1,8-2,0 m, Buckel
    2,1-2,3 m), die Weglaengen-Regel erfasst das nicht (ungueltiger Anteil hoechstens 0,38).
    -> (t_exp wie layer_fraction, 0/1-Matrix Bilder x Schichten, Anzahl auffaelliger LEDs)"""
    ids = np.loadtxt(work / "analysis" / f"led_array_indices_{arr:03d}.csv", dtype=int)[::-1]
    cfg = (work / "config_analysis.ini").read_text(encoding="utf-8")
    z_cam = float(re.search(r"camera_position = ([-\d. ]+)", cfg).group(1).split()[2])
    z0, z1 = (float(v) for v in re.search(r"domain_bounds = ([-\d. ]+)", cfg).group(1).split()[:2])
    n_l = int(re.search(r"num_layers = (\d+)", cfg).group(1))
    zc = z0 + (np.arange(n_l) + 0.5) * (z1 - z0) / n_l
    co = pd.read_csv(work / "analysis" / "led_search_areas_with_coordinates.csv", comment="#", header=None,
                     names=["led_id", "px", "py", "x", "y", "z", "w", "h"]).set_index("led_id")
    z_led = co.z.reindex(ids).to_numpy(float)
    jit = ped_jitter(s).reindex(ids).to_numpy(float)
    anom = jit > SAT_PED_JIT * np.nanmedian(jit)
    F = s[s.led_id.isin(ids)].pivot(index="t_exp", columns="led_id", values="farbg").reindex(columns=ids)
    # nur nach der Zuendung (vorher kleines farbg nur in verdeckten Bildern, die load_ledsa ohnehin verwirft)
    bad = anom[None, :] & (F.to_numpy(float) < SAT_PED_SNR * jit[None, :]) & (F.index.to_numpy(float) > 0)[:, None]
    zone = np.zeros((len(F), n_l))
    for i in np.flatnonzero(bad.any(axis=1)):
        zb = z_led[bad[i]]
        up, dn = zb[zb >= z_cam], zb[zb < z_cam]
        if up.size:
            zone[i, zc >= up.min() - SAT_PED_MARGIN] = 1.0
        if dn.size:
            zone[i, zc <= dn.max() + SAT_PED_MARGIN] = 1.0
    return F.index.to_numpy(float), zone, int(anom.sum())


def flag(run, room, snr=None):
    """Markierung je Kriterium: Hauptgroesse (bezug REF_MAIN, SNR-Schwellen SNR_SENS bzw. U_B ohne optisches Schwarz)
    und Rohauslese (bezug sum_col_val, Schwellen THRESH_SENS). Spalten bezug / schwelle / u_b (u_b nur, wo das
    U_B-Kriterium gilt)."""
    snr = float(snr) if snr is not None else SNR_MIN
    if SAT_TAU_MAX is not None:
        print(f"[!] PROBELAUF: Strahlen mit optischer Dicke > {SAT_TAU_MAX:g} zusaetzlich gesperrt (H2_LEDSA_TAU_MAX)")
    cams = STACKS[(run, room)]
    tabs = {cam: ray_table(run, cam) for cam in cams}
    has_ub = any(not np.isfinite(tabs[c][0].attrs["sigma"]) for c in cams)
    crits = ([(REF_MAIN, x, U_B) for x in sorted(set(SNR_SENS) | {snr})] + [("sum_col_val", th, U_B) for th in THRESH_SENS]
             + ([(REF_MAIN, snr, ub) for ub in UB_SENS] if has_ub else []))
    out, summ = [], []
    # Sockel-Zone je Kamera und Array (kriteriumsunabhaengig; nur Einzelkamera-Profile, gilt fuer alle REF_MAIN-Zeilen)
    zones = {}
    for cam in cams:
        s0, work = tabs[cam]
        for arr in range(len(STRIP_WINDOWS[(run, cam)])):
            zones[(cam, arr)] = ped_zone(s0, work, arr)
            tz, zm, n_anom = zones[(cam, arr)]
            print(f"Sockel-Zone {cam} Array {arr}: {n_anom} LEDs mit springendem Sockel, {int(zm.any(axis=1).sum())} Bilder mit Zone"
                  + (f" ({tz[zm.any(axis=1)].min():.0f}-{tz[zm.any(axis=1)].max():.0f} s, Schichten ab "
                     f"{np.flatnonzero(zm.any(axis=0)).min()})" if zm.any() else ""))
    for bez, th, ub_val in crits:
        per = {}
        for cam in cams:
            s0, work = tabs[cam]
            s = mark(s0, th, bez, ub_val)
            for arr in range(len(STRIP_WINDOWS[(run, cam)])):
                per[(cam, arr)] = layer_fraction(s, work, arr)
            ub = bez == REF_MAIN and not np.isfinite(s0.attrs["sigma"])
            summ.append(dict(bezug=bez, schwelle=th, u_b=ub_val if ub else np.nan, kamera=cam, kriterium="U_B" if ub else ("SNR" if bez == REF_MAIN else "roh"),
                             sigma=round(s0.attrs["sigma"], 2), strahlen_ungueltig_pct=round(100 * s.sat.mean(), 1)))
        u = ub_val if bez == REF_MAIN and has_ub else np.nan
        for arr in range(min(len(STRIP_WINDOWS[(run, c)]) for c in cams)):
            t0, sat0, tot0 = per[(cams[0], arr)]
            # Schichten ohne Strahl (Weglaenge 0, z. B. Schicht 0 bei LED 2.1 schraeg, F1U unterhalb des EDGE_SKIP): 0/0
            # -> Anteil NaN = keine Aussage (in ledsa_h2_profiles nicht gesperrt; die Inversion hat dort ohnehin keinen
            # Strahl). Gewollt, daher ohne RuntimeWarning (bis 2026-11-20 erschien sie und wurde in pair_chain.sh mit
            # grep -v Warn ausgeblendet).
            with np.errstate(invalid="ignore", divide="ignore"):
                if len(cams) == 1:                        # Einzelkamera-Raum (F1U, F3U): kein Stapel
                    srcs = ((cams[0], t0, sat0 / tot0),)
                else:
                    t1, sat1, tot1 = per[(cams[1], arr)]
                    j = np.abs(t1[None, :] - t0[:, None]).argmin(axis=1)
                    ok = np.abs(t1[j] - t0) <= TOL_S
                    srcs = ((f"stacked_{room}", t0[ok], (sat0[ok] + sat1[j[ok]]) / (tot0[ok] + tot1[j[ok]])),
                            (cams[0], t0, sat0 / tot0), (cams[1], t1, sat1 / tot1))
            for lab, t, w in srcs:
                w = np.where(np.isfinite(w), w, np.nan)
                if bez == REF_MAIN and (lab, arr) in zones:     # Einzelkamera: Sockel-Zone gesperrt (Anteil 1)
                    tz, zm, _ = zones[(lab, arr)]
                    if len(tz) != len(t) or not np.allclose(tz, t):
                        raise RuntimeError(f"{run} {lab} Array {arr}: Zeiten der Sockel-Zone passen nicht zur Maske")
                    w = np.where(zm > 0, 1.0, w)
                n_t, n_l = w.shape
                out.append(pd.DataFrame(dict(bezug=bez, schwelle=th, u_b=u, quelle=lab, led_array=arr,
                                             t_s=np.repeat(t, n_l), layer=np.tile(np.arange(n_l), n_t), anteil=w.ravel())))
    d = pd.concat(out, ignore_index=True)
    f = RUNS / run / "plots_h2" / f"saturation_{room}.csv.gz"
    f.parent.mkdir(exist_ok=True)
    d.to_csv(f, index=False, float_format="%.3f", compression={"method": "gzip", "mtime": 0})   # mtime 0: bitgleich ohne Inhaltsaenderung
    st = d[d.quelle == (f"stacked_{room}" if len(cams) > 1 else cams[0])]
    print(pd.DataFrame(summ).to_string(index=False))
    for (bez, th, ub), g in st.assign(ub=st.u_b.fillna(-1)).groupby(["bezug", "schwelle", "ub"]):
        inv = g.anteil > w_limit(bez)
        print(f"{bez} Schwelle {th:g}{f' U_B {ub:g}' if ub >= 0 else ''} (Anteil > {w_limit(bez):g}): gestapelt ungueltig {100 * inv.mean():.1f} % der "
              f"(t, Schicht); Zeitspanne mit >= 1 ungueltiger Schicht "
              f"{g[inv].t_s.min() if inv.any() else float('nan'):.0f}-{g[inv].t_s.max() if inv.any() else float('nan'):.0f} s")
    print(f"[ok] {f}")


if __name__ == "__main__":
    {"flag": flag}[sys.argv[1]](*sys.argv[2:])
