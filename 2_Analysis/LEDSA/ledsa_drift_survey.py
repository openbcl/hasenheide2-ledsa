# -*- coding: utf-8 -*-
r"""Kamera-Drift aller H2-LEDSA-Serien (Stichprobe), bevor feste LEDSA-Suchbereiche verwendet werden.

Anlass (2026-10-13): B1 kroch in H2_uvcb_160_075_R1 ueber den Lauf ~212 px quer zum Streifen (ledsa_h2_track.py);
LEDSA -s3 setzt feste Suchbereiche (Radius 8-12 px) voraus. Dieses Skript misst je Serie und Kamera die globale
Bildverschiebung gegenueber dem LEDSA-Referenzbild (10. Bild der Serie, wie ref_img_id = erste + 9 in
ledsa_h2_config.py), unabhaengig von Streifenfenstern.

Stichprobe: die Bilder aus inventory/exif.csv (jedes 20. Bild = 100 s, mit EXIF-Zeit) je Ordner aus
setup/ledsa_camera_assignment.csv; Zeit relativ zur Zuendung mit CLOCK_OFFSET_S aus ledsa_h2_config.py.
Verfahren je Bild: Bayer-Gruen (beide G-Pixel, Schwarzwert abgezogen), 2x2 gebinnt (= 1/4 Sensoraufloesung),
3x3-Median (Hotpixel), log1p, Bandpass (Gauss 1 minus Gauss 8 Binpixel), Hann-Fenster; Phasenkorrelation gegen das
Referenzbild, Subpixel per Parabel, Suche bis +-MAX_SHIFT_PX. Ausgabe in Sensorpixeln (= LEDSA-Pixel, LEDSA liest
die Bayer-Matrix in voller Aufloesung). Guete: PSR = (Spitze - Mittel) / Streuung der Korrelationsflaeche im
Suchbereich ohne +-EXCL Binpixel um die Spitze; bei dichtem Rauch verschwinden LEDs und Szene -> PSR bricht ein.
Das Verhaeltnis zur zweithoechsten Spitze (ratio) ist nur Zusatzinfo: das periodische LED-Raster erzeugt
Nebenspitzen im LED-Abstand, ratio liegt daher auch bei korrekten Werten nur bei 1,5-2 (Validierung B1
uvcb_160_075_R1: Survey vs. ledsa_h2_track.py auf 1-3 px gleich, bei ratio 1,5-4,5).
Validierung (2026-10-13): kuenstlich verschobenes Bild (+40, -100) px -> (+40,0, -100,0) px.
Alias laengs des Streifens: das periodische LED-Raster liefert Korrelationsspitzen im Abstand eines LED-Abstands
(B4 +-32-40, B2/B3 +-23-24, J2 +-20 px), teils mit PSR 15-64 ueber mehrere Bilder (B4 nhep_220_300_R1). Deshalb
werden je Bild alle lokalen Spitzen >= CAND_FRAC x Hauptspitze gespeichert (Spalte cands) und in resolve() vom
Serienanfang (Referenzbild = 10. Bild, d ~ 0) zeitlich vorwaerts jeweils die Spitze naechst dem letzten gueltigen Wert
gewaehlt. Ein echter Sprung quer zum Streifen (B1 b30_220_300_R1, -60 px) hat dort keine periodische Nebenspitze und
bleibt erhalten. Restmehrdeutigkeit: im dichten Rauch (PSR ~8-15) fehlt der echte Kandidat oft ganz, dann bleibt der
Wert um einen LED-Abstand laengs mehrdeutig (B3 b30_220_300_R3, 197-1097 s: -28 statt -4 px); Spalte max_d_psr15_px der
Zusammenfassung nutzt nur Bilder mit PSR >= PSR_ROBUST. Getestet und verworfen (2026-10-13): LED-Pixel je Bild maskieren (gedehnt zu einem Band) -> neue
Aliasse (-136/-76/+36 px) und im dichten Rauch ganz maskierte Bilder.
Grenzen: nur Translation (keine Drehung/Massstab), ein globaler Wert je Bild (bei Verzeichnung kann die LED-Lage
lokal einige px abweichen); fuer die Auslese selbst bleibt ledsa_h2_track.py massgeblich.

Aufruf (hh2-venv): python ledsa_drift_survey.py [--only <Lauf>[:<Kamera>]] [--force] [--workers 6] [--plot-only]
Ausgabe: inventory/drift_survey.csv (je Bild), inventory/drift_survey_summary.csv (je Serie), drift_survey.png/pdf.
"""
import argparse
import io
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rawpy
from scipy.ndimage import gaussian_filter, maximum_filter, median_filter

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
from ledsa_h2_config import CLOCK_OFFSET_S       # noqa: E402
from ledsa_paths import w_path                   # noqa: E402

INV = HERE / "inventory"
OUT = INV / "drift_survey.csv"
SUMMARY = INV / "drift_survey_summary.csv"
MAX_SHIFT_PX = 600          # Suchbereich [Sensorpixel]
BIN = 4                     # Sensorpixel je Binpixel (Bayer-Gruen 2x2 + Binning 2x2)
EXCL = 3                    # Ausschluss um die Spitze fuer die zweithoechste Spitze [Binpixel]
# Mindest-PSR fuer einen gueltigen Wert, aus dem Gesamtlauf 2026-10-13 (2076 Bilder, 63 Serien): Anteil > 5 px vom
# gleitenden Median bei PSR < 6: 83 %, 6-10: 12-14 %, 10-30: 8-21 %, > 30: 1 % -> PSR allein trennt ab ~6; 8 mit Abstand,
# den Rest faengt die Medianpruefung
PSR_MIN = 8.0
CAND_FRAC = 0.5             # Kandidaten-Spitzen: lokale Maxima >= CAND_FRAC x Hauptspitze
N_CAND = 8                  # max. Zahl Kandidaten je Bild
LAMBDA_PX = 10.0            # Viterbi: Strafe [px] je Einheit fehlender relativer Spitzenhoehe (resolve); getestet 5/10/20:
                            # 5 bleibt bei B3 b30_220_300_R3 auf dem Alias, 20 kehrt erst 400 s spaeter zurueck
PSR_ROBUST = 15.0           # Zusammenfassung: max_d_psr15_px nur aus Bildern mit PSR >= PSR_ROBUST
MED_WIN = 5                # Fenster [Stichprobenpunkte] fuer die Ausreisserpruefung
OUTLIER_PX = 5.0            # max. Abstand zum gleitenden Median [Sensorpixel]


def prep(path):
    """Kanal-Gruen-Bild, gebinnt und bandpassgefiltert, mit Hann-Fenster."""
    with open(path, "rb") as f:
        buf = f.read()
    with rawpy.imread(io.BytesIO(buf)) as r:
        a = r.raw_image_visible.astype(np.float32)
        pat = r.raw_pattern
        black = np.asarray(r.black_level_per_channel, dtype=np.float32)
        desc = r.color_desc.decode()
    h, w = (a.shape[0] // 4) * 4, (a.shape[1] // 4) * 4
    g = np.zeros((h // 2, w // 2), np.float32)
    for i in range(2):
        for j in range(2):
            c = pat[i, j]
            if desc[c] == "G":
                g += np.clip(a[i:h:2, j:w:2] - black[c], 0, None)
    g = g.reshape(h // 4, 2, w // 4, 2).sum((1, 3))
    g = np.log1p(median_filter(g, 3))
    g = gaussian_filter(g, 1.0) - gaussian_filter(g, 8.0)
    win = np.outer(np.hanning(g.shape[0]), np.hanning(g.shape[1])).astype(np.float32)
    return np.fft.rfft2(g * win)


def phase_corr(f_ref, f_img, shape):
    """Verschiebung d (Zeile, Spalte) [Sensorpixel] mit Bild(x) = Ref(x - d), Spitze, PSR, Spitze/Nebenspitze."""
    r = f_ref.conj() * f_img
    r /= np.abs(r) + 1e-20
    c = np.fft.irfft2(r, s=shape)
    c = np.fft.fftshift(c)
    cy, cx = shape[0] // 2, shape[1] // 2
    m = MAX_SHIFT_PX // BIN
    sub = c[cy - m:cy + m + 1, cx - m:cx + m + 1]
    iy, ix = np.unravel_index(np.argmax(sub), sub.shape)
    peak = sub[iy, ix]
    masked = sub.copy()
    masked[max(iy - EXCL, 0):iy + EXCL + 1, max(ix - EXCL, 0):ix + EXCL + 1] = -np.inf
    second = masked.max()
    side = masked[np.isfinite(masked)]
    psr = (peak - side.mean()) / side.std()

    def para(v_m, v_0, v_p):
        d = v_m - 2 * v_0 + v_p
        return 0.0 if d == 0 else 0.5 * (v_m - v_p) / d
    def sub_px(jy, jx):
        fy = para(sub[jy - 1, jx], sub[jy, jx], sub[jy + 1, jx]) if 0 < jy < sub.shape[0] - 1 else 0.0
        fx = para(sub[jy, jx - 1], sub[jy, jx], sub[jy, jx + 1]) if 0 < jx < sub.shape[1] - 1 else 0.0
        return (jy - m + fy) * BIN, (jx - m + fx) * BIN
    # Kandidaten: lokale Maxima >= CAND_FRAC x Hauptspitze (Alias-Aufloesung in resolve), Hauptspitze zuerst
    loc = (sub == maximum_filter(sub, size=2 * EXCL + 1)) & (sub >= CAND_FRAC * peak)
    ky, kx = np.nonzero(loc)
    order = np.argsort(-sub[ky, kx])[:N_CAND]
    cands = "|".join("{:.1f}:{:.1f}:{:.2f}".format(*sub_px(ky[i], kx[i]), sub[ky[i], kx[i]] / peak) for i in order)
    dy, dx = sub_px(iy, ix)
    return dy, dx, float(peak), float(psr), float(peak / second) if second > 0 else np.inf, cands


def resolve(g):
    """Alias-Aufloesung je Serie (Viterbi): unter den Kandidaten der PSR-gueltigen Bilder die Folge mit minimalen Kosten
    Summe |Sprung| [px] + LAMBDA_PX x (1 - relative Spitzenhoehe), Start bei d = 0 (Referenzbild = 10. Bild am
    Serienanfang). Ein reines Naechster-Nachbar-Verfahren pflanzt eine Fehlwahl fort (B3 b30_220_300_R3: bei 197 s fehlt
    der echte Kandidat -> Aliaskette bis zum Ende +20 statt -4 px). Rohwerte bleiben als dy_raw/dx_raw."""
    g = g[g.psr >= PSR_MIN].sort_values("t_rel_s").copy()
    g["dy_raw"], g["dx_raw"] = g.dy_px, g.dx_px
    if g.empty:
        return g
    K = [np.array([[float(v) for v in t.split(":")] for t in str(c).split("|")]) for c in g.cands]
    cost = np.hypot(*K[0][:, :2].T) + LAMBDA_PX * (1 - K[0][:, 2])
    back = []
    for a, b in zip(K[:-1], K[1:]):
        step = np.hypot(b[:, None, 0] - a[None, :, 0], b[:, None, 1] - a[None, :, 1]) + cost[None, :]
        back.append(np.argmin(step, axis=1))
        cost = step.min(axis=1) + LAMBDA_PX * (1 - b[:, 2])
    j = int(np.argmin(cost))
    path = [j]
    for bk in reversed(back):
        j = int(bk[j])
        path.append(j)
    path.reverse()
    g["dy_px"] = [k[j, 0] for k, j in zip(K, path)]
    g["dx_px"] = [k[j, 1] for k, j in zip(K, path)]
    return g


def valid(d):
    """Gueltige Werte: PSR >= PSR_MIN, Alias-aufgeloest (resolve), UND hoechstens OUTLIER_PX vom gleitenden Median
    (MED_WIN Punkte, zentriert) derselben Serie (Rest-Ausreisser). Ein echter bleibender Sprung (B1 b30_220_300_R1,
    -60 px quer) bleibt erhalten. dy_px/dx_px im Ergebnis = aufgeloeste Werte."""
    out = []
    for _, g in d.groupby(["run", "cam"], sort=False):
        g = resolve(g)
        if g.empty:
            continue
        my = g.dy_px.rolling(MED_WIN, center=True, min_periods=1).median()
        mx = g.dx_px.rolling(MED_WIN, center=True, min_periods=1).median()
        out.append(g[np.hypot(g.dy_px - my, g.dx_px - mx) <= OUTLIER_PX])
    return pd.concat(out) if out else d.iloc[:0]


def series_list():
    a = pd.read_csv(HERE / "setup" / "ledsa_camera_assignment.csv", comment="#")
    meta = pd.read_csv(REPO / "1_Measurements" / "experiment_metadata.txt", sep=";", encoding="utf-8").set_index("ID")
    a["ign"] = [pd.to_datetime(f"{meta.loc[r].Date} {meta.loc[r].Start_time}") for r in a.run]
    return a


def files_of(folder):
    fl = pd.read_csv(INV / "files.csv.gz")
    fl = fl[fl.folder == folder.replace("/", "\\")].sort_values("mtime")      # nie nach Namen (Zaehlerueberlauf)
    ex = pd.read_csv(INV / "exif.csv")
    ex = ex[ex.folder == folder.replace("/", "\\")].copy()
    ex["t_exif"] = pd.to_datetime(ex.DTO, format="%Y:%m:%d %H:%M:%S") + pd.to_timedelta(ex.SubSec / 100, unit="s")
    return fl, ex


def measure(only=None, force=False, workers=6):
    done = pd.read_csv(OUT) if OUT.exists() and not force else pd.DataFrame()
    rows = [done] if len(done) else []
    ser = series_list()
    if only:
        run, _, cam = only.partition(":")
        ser = ser[(ser.run == run) & ((ser.cam == cam) if cam else True)]
    pool = ThreadPoolExecutor(workers)
    for s in ser.itertuples():
        fl, ex = files_of(s.folder)
        if len(fl) < 10 or ex.empty:
            print(f"[--] {s.run} {s.cam}: {len(fl)} Dateien, {len(ex)} EXIF-Zeilen -> uebersprungen")
            continue
        key = (done.run == s.run) & (done.cam == s.cam) if len(done) else None
        have = set(done[key].name) if key is not None else set()
        todo = ex[~ex.name.isin(have)]
        if todo.empty:
            continue
        ref_name = fl.name.iloc[9]
        t0 = time.time()
        f_ref = prep(w_path(f"{s.folder.replace('/', chr(92))}\\{ref_name}"))
        shape = (f_ref.shape[0], (f_ref.shape[1] - 1) * 2)
        paths = [w_path(f"{s.folder.replace('/', chr(92))}\\{n}") for n in todo.name]
        off = CLOCK_OFFSET_S.get((s.run, s.cam), 0)
        out = []
        for e, f_img in zip(todo.itertuples(), pool.map(prep, paths)):
            if f_img.shape != f_ref.shape:
                print(f"     {e.name}: andere Bildgroesse -> uebersprungen")
                continue
            dy, dx, peak, psr, ratio, cands = phase_corr(f_ref, f_img, shape)
            t_rel = (e.t_exif - pd.Timedelta(seconds=off) - s.ign).total_seconds()
            out.append(dict(run=s.run, cam=s.cam, position_id=s.position_id, room=s.room, name=e.name, ref=ref_name,
                            t_rel_s=round(t_rel, 1), dy_px=round(dy, 1), dx_px=round(dx, 1), peak=round(peak, 4),
                            psr=round(psr, 1), ratio=round(ratio, 2), cands=cands))
        d = pd.DataFrame(out)
        rows.append(d)
        pd.concat(rows, ignore_index=True).to_csv(OUT, index=False)
        v = valid(d)
        mx = np.hypot(v.dy_px, v.dx_px).max() if len(v) else np.nan
        print(f"[ok] {s.run} {s.cam} ({s.position_id}): {len(d)} Bilder, gueltig {len(v)}, max |d| {mx:.1f} px, "
              f"{time.time() - t0:.0f} s", flush=True)
    pool.shutdown()


def summarize():
    d = pd.read_csv(OUT)
    out = []
    for (run, cam), g in d.groupby(["run", "cam"], sort=False):
        v = valid(g).sort_values("t_rel_s")
        v["d_px"] = np.hypot(v.dy_px, v.dx_px)
        last = v.iloc[-1] if len(v) else None
        out.append(dict(run=run, cam=cam, position_id=g.position_id.iloc[0], room=g.room.iloc[0], n=len(g),
                        n_valid=len(v), t_valid_from_s=v.t_rel_s.min() if len(v) else np.nan,
                        t_valid_to_s=v.t_rel_s.max() if len(v) else np.nan,
                        max_d_px=round(v.d_px.max(), 1) if len(v) else np.nan,
                        max_d_psr15_px=round(v.d_px[v.psr >= PSR_ROBUST].max(), 1) if (v.psr >= PSR_ROBUST).any() else np.nan,
                        max_dy_px=round(v.dy_px.abs().max(), 1) if len(v) else np.nan,
                        max_dx_px=round(v.dx_px.abs().max(), 1) if len(v) else np.nan,
                        last_dy_px=last.dy_px if last is not None else np.nan,
                        last_dx_px=last.dx_px if last is not None else np.nan))
    s = pd.DataFrame(out)
    with open(SUMMARY, "w", encoding="utf-8", newline="") as f:
        f.write(f"# Drift je Serie gegen das LEDSA-Referenzbild (ledsa_drift_survey.py), nur gueltige Werte "
                f"(PSR >= {PSR_MIN}, Alias aufgeloest, Medianpruefung); Sensorpixel\n")
        s.to_csv(f, index=False)
    print(s.to_string(index=False))
    return s


CAM_ORDER = ["B1", "J1", "B4", "J2", "B2", "B3"]


def plot():
    """Bildunterschrift: Globale Bildverschiebung |d| der LEDSA-Kameras gegenueber dem LEDSA-Referenzbild (10. Bild
    der Serie), Stichprobe alle 100 s, Phasenkorrelation; eine Linie je Lauf (Farbe = Brennstoff, Linienstil = Menge),
    nur gueltige Werte (PSR >= PSR_MIN). Gestrichelt: LEDSA-Suchradius (B1 8 px, B4 12 px), Sensorpixel."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    sys.path.insert(0, str(REPO / "2_Analysis" / "Plotstyle"))
    import h2_plotstyle as ps
    from ledsa_h2_config import SEARCH_RADIUS_PX
    d = pd.read_csv(OUT)
    d = valid(d)
    d["d_px"] = np.hypot(d.dy_px, d.dx_px).clip(lower=0.3)
    with ps.paper_style(9):
        w = ps.figsize_single()[0]
        fig, axs = plt.subplots(3, 2, figsize=(w, w * 1.05), sharex=True, sharey=True)
        seen = {}
        for ax, cam in zip(axs.flat, CAM_ORDER):
            g = d[d.cam == cam]
            for run, gr in g.groupby("run", sort=False):
                col, ls, mk, lab = ps.series_style(run)
                gr = gr.sort_values("t_rel_s")
                ax.plot(gr.t_rel_s, gr.d_px, color=col, ls=ls, marker=mk, ms=2.2, lw=0.8)
                seen[lab] = (col, ls, mk)
            if cam in SEARCH_RADIUS_PX:
                ax.axhline(SEARCH_RADIUS_PX[cam], color="0.4", ls="--", lw=0.7)
            pos = "/".join(dict.fromkeys(g.sort_values("t_rel_s").position_id))
            ax.text(0.03, 0.95, ps.tex(f"{cam} ({pos})"), transform=ax.transAxes, va="top", fontsize=8)
            ax.set_yscale("log")
            ax.grid(True, alpha=0.2)
        for ax in axs[-1]:
            ax.set_xlabel(r"$t$ / s")
        for ax in axs[:, 0]:
            ax.set_ylabel(r"$|d|$ / px")
        axs[0, 0].set_ylim(0.25, 600)
        handles = [Line2D([], [], color=c, ls=l, marker=m, ms=3, lw=0.8, label=ps.tex(k)) for k, (c, l, m) in seen.items()]
        fig.tight_layout(rect=(0, 0.09, 1, 1))
        fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False, fontsize=7)
        for ext in ("png", "pdf"):
            fig.savefig(HERE / "inventory" / f"drift_survey.{ext}")
        plt.close(fig)
    print(f"[ok] {HERE / 'inventory' / 'drift_survey.png'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--only")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--plot-only", action="store_true")
    args = ap.parse_args()
    if not args.plot_only:
        measure(args.only, args.force, args.workers)
    summarize()
    plot()
