# -*- coding: utf-8 -*-
r"""Kasten-Ueberhoehung F2 (2026-10-21): mittleres k entlang einzelner Sehstrahlen der Kasten-Kamera, ohne Inversion.

Anlass: die Kasten-Kameras (F2K, LED 2.2 rot) lesen an der Spitze und nach dem Erloeschen 6-17 % mehr als das F2-Paar
(LED 2.1 gruen), am Plateau gleich. Gepruefte Ursachen:
Temperatur der roten LEDs, Wellenlaenge, Inversion, Kasten-Optik, Lage des Streifens.

Prinzip: eine Kamera sieht mehrere Streifen. Fuer waagerecht geschichteten Rauch ist tau/L zu einer LED der Hoehe z
das Mittel von k ueber [z_Kamera, z] (gerader Strahl, Hoehe linear in der Weglaenge) -- unabhaengig vom Streifen und
ohne Inversion. Die Kasten-Kamera F2LL sieht fuenf Streifen: LED 2.2 rot (R22), gruen (G22), blau (B22) nebeneinander
(12-15 cm) an der Ostwand und LED 2.1 gruen gerade (G21a) / schraeg (G21b) im Raum (dieselben Streifen wie das Paar).
Erweitert (2026-10-22, Raumverteilung F2): dieselbe Rohauslese fuer die Paar-Kamera F2L (B1; sieht LED 2.1 und am
Bildrand LED 2.2, gruen und blau dort ~11 px auseinander -> ein Fenster, gruener Kanal) und die obere Kasten-Kamera F2LU
(B3). B1: Strahl zu LED 2.2 (3,4 m) gegen LED 2.1 (4,5 m) in derselben Kamera = Pruefung auf eine tau-abhaengige
Unterlesung des Paars; die LED-2.2-Strahlen gehen nicht in die Paar-Inversion ein (die LED-2.1-Strahlen schon ->
dort nur Selbstkonsistenz).
  geo <Lauf> <Kamera>   Streifenverfolgung im Referenzbild -> runs/<Lauf>/<Arbeitsordner>/kasten_rays_geo.png (Kontrolle)
  read <Lauf> <Kamera>  Rohbilder (Conda-Env ledsa, rawpy; Ordner laut setup/ledsa_camera_assignment.csv im Bildarchiv oder
                        LEDSA_IMG_CACHE) -> je Bild und Streifen die Summe im Streifenfenster minus Seitenband-Median
                        (wie sidebg) in 10-cm-Hoehenbins des eigenen Bayer-Kanals -> runs/<Lauf>/<Arbeitsordner>/
                        kasten_rays.csv.gz. Streifen werden im Referenzbild (Bild 10) verfolgt (Polynom 3. Grades,
                        Objektivverzeichnung), Hoehe je Zeile durch Abzaehlen der LEDs vom unteren Ende (60 LEDs/m,
                        Enden aus setup/ledsa_led_strips.csv). Zeiten aus analysis/image_infos_analysis.csv (inkl. retime).
  eval                  (hh2-venv) mittleres k je Streifen/Hoehe; Vergleiche je Phase (relativ zur LEM-Spitze 2,3 m):
                        (a) in der Kamera: G22/G21a (anderer Sehstrahl), R22/G22 und B22/G22 (Farbe, Widmann 1,0088),
                        (b) Strahl G22 bzw. G21a gegen das gestapelte Paar-Profil (638 nm) entlang desselben
                            Strahls,
                        (c) gestapelt F2 / F2K gegen LEM (1,5 / 1,9 / 2,3 m), einmal je Lauf
                        -> inventory/ledsa_kasten_rays.csv, ledsa_kasten_rays_series.csv.gz
  plot                  -> inventory/ledsa_kasten_rays.png/pdf (untere Kasten-Kamera)
Zuordnung G21a = gerade: von F2LL aus liegt der schraege Streifen (y 7,219) naeher und steiler zur Blickachse
(dx/dy 0,536 gegen 0,501) -> weiter rechts im Bild, sein unteres Ende hoeher (Hoehenwinkel -0,375 gegen -0,392);
von F2L aus (Blick +x, rechts = -y) liegt der gerade Streifen (y 7,377) links, sein unteres Ende tiefer.
"""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))
from ledsa_h2_config import INVERSION, REF_MAIN   # noqa: E402
INV = HERE / "inventory"
# Schichtmitten der Inversion (ledsa_h2_config.INVERSION: 25 Schichten 0-2,53 m)
_Z0, _Z1 = (float(v) for v in INVERSION["domain_bounds"].split())
Z_EDGES = np.linspace(_Z0, _Z1, INVERSION["num_layers"] + 1)
Z_CENTERS = 0.5 * (Z_EDGES[:-1] + Z_EDGES[1:])
RUNS = Path(os.environ.get("H2_LEDSA_RUNS", HERE / "runs"))

# Kamera je Lauf: Position (Arbeitsordner <pos>_<Kamera>), Streifen -> (Spalte im Vollbild nahe der Bildmitte,
# Bayer-Kanal); Spalten aus dem Referenzbild, Kontrolle per "geo"
KASTEN = {
    ("H2_uvcb_220_300_R2", "B2"): dict(pos="F2LL", strips={
        "R22": (2575, 0), "G22": (2731, 1), "B22": (2772, 2), "G21a": (4580, 1), "G21b": (4680, 1)}),
    ("H2_nhep_220_600_R1", "B2"): dict(pos="F2LL", strips={
        "R22": (2632, 0), "G22": (2785, 1), "B22": (2828, 2), "G21a": (4660, 1), "G21b": (4750, 1)}),
    ("H2_uvcb_220_300_R2", "B1"): dict(pos="F2L", strips={
        "R22": (2290, 0), "G22": (2425, 1), "G21a": (2745, 1), "G21b": (2880, 1)}),
    ("H2_uvcb_220_300_R2", "B3"): dict(pos="F2LU", strips={
        "R22": (2575, 0), "G22": (2760, 1), "B22": (2800, 2), "G21a": (4505, 1), "G21b": (4610, 1)}),
    ("H2_nhep_220_600_R1", "B1"): dict(pos="F2L", strips={
        "R22": (2300, 0), "G22": (2428, 1), "G21a": (2748, 1), "G21b": (2905, 1)}),
    ("H2_nhep_220_600_R1", "B3"): dict(pos="F2LU", strips={
        "R22": (2610, 0), "G22": (2800, 1), "B22": (2840, 2), "G21a": (4570, 1), "G21b": (4690, 1)}),
}
FIG_CAM = "F2LL"                         # Figur: untere Kasten-Kamera
STRIP_ID = {"R22": ("LED2.2", "rot", "schraeg"), "G22": ("LED2.2", "gruen", "gerade"),
            "B22": ("LED2.2", "blau", "gerade"), "G21a": ("LED2.1", "gruen", "gerade"),
            "G21b": ("LED2.1", "gruen", "schraeg")}
PITCH_M = 1 / 60.0                       # LED-Abstand (150 LEDs auf 0,045-2,53 m)
ZB = np.round(np.arange(0.3, 2.5001, 0.1), 3)
W_PX, SB_PX, BLK = 6, (12, 20), 20       # Halbbild: Fenster +-6, Seitenband 12-20 beidseits, Verfolgungsblock
LAM = {0: 628.0, 1: 521.0, 2: 468.0}
EXP = 1.0088
K_MIN = 0.1                              # Vergleiche nur, wo die Bezugsgroesse (638 nm) > K_MIN
Z_SHOW = (1.45, 1.85, 2.45)


def widmann(ch):
    return (638.0 / LAM[ch]) ** -EXP


def geometry():
    s = pd.read_csv(HERE / "setup" / "ledsa_led_strips.csv", comment="#")
    c = pd.read_csv(HERE / "setup" / "ledsa_camera_positions.csv", comment="#").set_index("position_id")
    return s, c


# ----------------------------------------------------------------------------------------------- read (rawpy)
def _planes(path):
    import rawpy
    with rawpy.imread(str(path)) as raw:
        d = raw.raw_image_visible.astype(np.float32)
        c = raw.raw_colors_visible
        bl = np.array(raw.black_level_per_channel, float)
    out = {}
    for ch in (0, 1, 2):
        acc, n = None, 0
        for dy in (0, 1):
            for dx in (0, 1):
                k = c[dy, dx]
                if k == ch or (ch == 1 and k == 3):
                    p = d[dy::2, dx::2] - bl[k]
                    acc = p if acc is None else acc + p
                    n += 1
        out[ch] = acc / n
    return out


def _track(img, c_full, half=10):
    """Streifen von der Bildmitte nach oben/unten verfolgen (Schwerpunkt je Block) -> Polynom, Zeilenbereich."""
    nr = img.shape[0]
    mid = nr // 2
    c = c_full // 2
    blk = img[mid - BLK:mid + BLK, c - 25:c + 26].sum(axis=0)
    c = c - 25 + int(np.argmax(blk))
    pts = []
    for direction in (-1, 1):
        cc = float(c)
        r0 = mid if direction == 1 else mid - BLK
        while 0 <= r0 and r0 + BLK <= nr:
            ci = int(round(cc))
            seg = img[r0:r0 + BLK, ci - half:ci + half + 1].sum(axis=0)
            bg = np.median(np.concatenate([img[r0:r0 + BLK, ci + SB_PX[0]:ci + SB_PX[1]].ravel(),
                                           img[r0:r0 + BLK, ci - SB_PX[1]:ci - SB_PX[0]].ravel()]))
            seg = np.clip(seg - BLK * bg, 0, None)
            if seg.sum() > 0:
                cc = ci - half + float((seg * np.arange(seg.size)).sum() / seg.sum())
            pts.append((r0 + BLK / 2, cc, seg.max()))
            r0 += direction * BLK
    pts = np.array(sorted(pts))
    on = pts[:, 2] > 0.2 * np.median(pts[np.abs(pts[:, 0] - mid) < 300, 2])
    a = b = int(np.argmin(np.abs(pts[:, 0] - mid)))
    while a - 1 >= 0 and on[a - 1]:
        a -= 1
    while b + 1 < len(on) and on[b + 1]:
        b += 1
    p = np.polyfit(pts[a:b + 1, 0], pts[a:b + 1, 1], 3)
    return p, max(int(pts[a, 0] - BLK / 2), 0), min(int(pts[b, 0] + BLK / 2), nr - 1)


def _readout(args):
    """Je Streifen (eigener Kanal): Zeilensumme im Fenster minus (2W+1) x Seitenband-Median."""
    path, geo = args
    try:
        P = _planes(path)
    except Exception:  # noqa: BLE001  (defektes Rohbild -> ueberspringen)
        return None
    res = {}
    for s, (p, r_top, r_bot, ch) in geo.items():
        img = P[ch]
        nc = img.shape[1]
        rr = np.arange(r_top, r_bot + 1)
        cc = np.round(np.polyval(p, rr)).astype(int)
        col = lambda o: img[rr, np.clip(cc + o, 0, nc - 1)]  # noqa: E731
        win = np.stack([col(o) for o in range(-W_PX, W_PX + 1)], axis=1)
        side = np.stack([col(o) for o in list(range(SB_PX[0], SB_PX[1])) + list(range(-SB_PX[1] + 1, -SB_PX[0] + 1))],
                        axis=1)
        res[s] = win.sum(axis=1) - (2 * W_PX + 1) * np.median(side, axis=1)
    return res


def _row_z(ref, z_bottom):
    """LED-Spitzen im Referenzprofil vom unteren Ende abgezaehlt -> Hoehe je Zeile (dazwischen interpoliert)."""
    from scipy.signal import find_peaks
    p = np.convolve(ref, np.ones(3) / 3, mode="same")
    pk, _ = find_peaks(p, distance=6, prominence=0.15 * np.percentile(p, 90))
    z = z_bottom + np.arange(len(pk))[::-1] * PITCH_M          # pk aufsteigend = von oben nach unten
    return np.interp(np.arange(len(ref)), pk, z, left=np.nan, right=np.nan), len(pk)


def workdir(run, cam):
    return RUNS / run / f"{KASTEN[(run, cam)]['pos']}_{cam}"


def image_dir(run, cam):
    """Bildordner laut setup/ledsa_camera_assignment.csv (Bildarchiv) bzw. LEDSA_IMG_CACHE/<Lauf>/<Serienordner> (wie
    ledsa_h2_s1scan.ref_image; config.ini kann auf eine geloeschte lokale Kopie zeigen)."""
    from ledsa_paths import ROOT
    a = pd.read_csv(HERE / "setup" / "ledsa_camera_assignment.csv", comment="#")
    r = a[(a.run == run) & (a.cam == cam)].iloc[0]
    cache = os.environ.get("LEDSA_IMG_CACHE")
    return Path(cache) / run / Path(r.folder_w).name if cache else ROOT / Path(r.folder_w)


def _geo(run, cam):
    wd = workdir(run, cam)
    info = pd.read_csv(wd / "analysis" / "image_infos_analysis.csv")
    info.columns = ["id", "name", "clock", "t"]
    imgdir = image_dir(run, cam)
    P = _planes(imgdir / info.name.iloc[9])
    geo = {}
    for s, (c_full, ch) in KASTEN[(run, cam)]["strips"].items():
        p, a, b = _track(P[ch], c_full)
        geo[s] = (p, a, b, ch)
        print(f"{s}: Kanal {ch}, Zeilen {a}-{b} (Halbbild), Spalte oben/Mitte/unten "
              f"{[round(2 * np.polyval(p, r)) for r in (a, (a + b) / 2, b)]}", flush=True)
    return wd, info, imgdir, P, geo


def geo_plot(run, cam):
    """Kontrollbild: Streifenspuren auf dem Referenzbild (Gruenkanal, log)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    wd, info, _, P, geo = _geo(run, cam)
    fig, ax = plt.subplots(figsize=(12, 8))
    ax.imshow(np.log1p(np.clip(P[1], 0, None)), cmap="gray", aspect="auto")
    for s, (p, a, b, ch) in geo.items():
        rr = np.arange(a, b + 1)
        ax.plot(np.polyval(p, rr), rr, lw=0.6, label=f"{s} (Kanal {ch})")
    ax.legend(fontsize=7)
    ax.set_title(f"{run} {cam} {KASTEN[(run, cam)]['pos']}: {info.name.iloc[9]} (Halbbild)", fontsize=8)
    fig.savefig(wd / "kasten_rays_geo.png", dpi=90)
    print(f"[ok] {wd / 'kasten_rays_geo.png'}")


def read(run, cam, nproc=5):
    from concurrent.futures import ProcessPoolExecutor
    wd, info, imgdir, P, geo = _geo(run, cam)
    strips, _ = geometry()
    ref = _readout((imgdir / info.name.iloc[9], geo))
    zrow = {}
    for s in geo:
        led, colour, mounting = STRIP_ID[s]
        zb = float(strips[(strips.led_id == led) & (strips.colour == colour) & (strips.mounting == mounting)].z_bottom_m.iloc[0])
        zrow[s], n = _row_z(ref[s], zb)
        print(f"{s}: {n} LEDs erkannt, z {np.nanmin(zrow[s]):.2f}-{np.nanmax(zrow[s]):.2f} m", flush=True)
    rows = []
    with ProcessPoolExecutor(nproc) as ex:
        for i, (r, t, n) in enumerate(zip(ex.map(_readout, [(imgdir / n, geo) for n in info.name], chunksize=2),
                                          info.t, info.name)):
            if r is None:
                print("unlesbar", n, flush=True)
                continue
            row = {"t_s": t, "image": n}
            for s in geo:
                for lo, hi in zip(ZB[:-1], ZB[1:]):
                    m = (zrow[s] >= lo) & (zrow[s] < hi)
                    row[f"{s}_z{(lo + hi) / 2:.2f}"] = float(r[s][m].sum()) if m.sum() >= 5 else np.nan
            rows.append(row)
            if i % 100 == 0:
                print(i, t, flush=True)
    import gzip
    import io
    out = wd / "kasten_rays.csv.gz"
    # mtime=0: gzip-Kopf ohne Zeitstempel (Neuberechnung ohne Inhaltsaenderung bitgleich, 2026-11-26)
    with gzip.GzipFile(out, "wb", mtime=0) as gz, io.TextIOWrapper(gz, encoding="utf-8", newline="") as f:
        f.write(f"# ledsa_h2_kasten_rays.py read {run} {cam}: Summe im Streifenfenster minus Seitenband (eigener Kanal,"
                f" Halbbild-Bayer), 10-cm-Hoehenbins; Spalten <Streifen>_z<Bin-Mitte>\n")
        pd.DataFrame(rows).to_csv(f, index=False, float_format="%.6g")
    print(f"[ok] {out} ({len(rows)} Bilder)")


# ----------------------------------------------------------------------------------------------- eval
def resect_pos(run, pos):
    """Freie Resektionslage (setup/ledsa_resection_check.csv) fuer die Empfindlichkeit: F2LU = B3-Fit desselben Tages
    (10.-12.08.), F2L = B1-Fit (nur 13.08. bestimmt, fuer alle Tage), F2LL unbestimmt -> None."""
    r = pd.read_csv(HERE / "setup" / "ledsa_resection_check.csv", comment="#")
    r = r[r.verdict == pos].dropna(subset=["x_free_m"])
    if pos == "F2LU":
        a = pd.read_csv(HERE / "setup" / "ledsa_camera_assignment.csv", comment="#")
        day = a[a.run == run].day.iloc[0]                      # 26-08-11 -> 11.08.
        r = r[(r.cam == "B3") & (r.day == f"{day[-2:]}.{day[3:5]}.")]
    if r.empty:
        return None
    return tuple(r[["x_free_m", "y_free_m", "z_free_m"]].iloc[0].astype(float))


def ray_k(run, cam, xyz=None):
    """{Streifen: (t, k[t, bin])} mittleres k entlang des Strahls im Kanal des Streifens (ohne Widmann); Kameralage aus
    setup/ledsa_camera_positions.csv oder xyz (Empfindlichkeit)."""
    cfg = KASTEN[(run, cam)]
    d = pd.read_csv(workdir(run, cam) / "kasten_rays.csv.gz", comment="#")
    strips, cams = geometry()
    cx, cy, cz = cams.loc[cfg["pos"], ["x_m", "y_m", "z_m"]].astype(float) if xyz is None else xyz
    t = d.t_s.to_numpy(float)
    zc = (ZB[:-1] + ZB[1:]) / 2
    out = {}
    for s in cfg["strips"]:
        led, colour, mounting = STRIP_ID[s]
        g = strips[(strips.led_id == led) & (strips.colour == colour) & (strips.mounting == mounting)].iloc[0]
        dh = np.hypot(g.x_top_m - cx, g.y_top_m - cy)
        S = d[[f"{s}_z{z:.2f}" for z in zc]].to_numpy(float)
        S0 = np.nanmedian(S[t <= 0], axis=0)
        L = np.hypot(dh, zc - cz)
        out[s] = -np.log(np.clip(S / S0, 1e-4, None)) / L
    return t, zc, cz, out


GAP_S = 8.0                              # wie ledsa_h2_profiles.GAP_S: kein Bild naeher als GAP_S -> NaN


def interp_gap(grid, t, v):
    """np.interp auf das Raster, aber NaN, wo das naechste Bild > GAP_S entfernt ist (Aufnahmeluecken, z. B. B3
    nhep_220_600_R1 1052-2021 s)."""
    out = np.interp(grid, t, v)
    i = np.clip(np.searchsorted(t, grid), 1, len(t) - 1)
    dist = np.minimum(np.abs(t[i - 1] - grid), np.abs(t[i] - grid))
    return np.where(dist <= GAP_S, out, np.nan)


def ray_mean(k, z_layers, z0, z1):
    """Mittel von k(z') ueber [z0, z1] je Zeile von k (gerader Strahl: Hoehe linear in der Weglaenge)."""
    zz = np.linspace(min(z0, z1), max(z0, z1), 50)
    return np.array([np.interp(zz, z_layers, row) for row in k]).mean(axis=1)


def stacked(run, room):
    import ledsa_h2_profiles as P
    ks, grid = [], None
    for (lab, _), ((g, prof), _, _) in P.collect(RUNS / run, room, REF_MAIN).items():
        if lab == "stacked":
            ks.append(np.column_stack([prof[z] for z in sorted(prof)]))
            grid = g
    with np.errstate(all="ignore"):
        return grid, np.nanmean(ks, axis=0)


def phases(run):
    """Phasen relativ zur LEM-Spitze bei 2,3 m (11-s-Mittel, 60-900 s) und zur Lueftung (Metadaten)."""
    import ledsa_h2_profiles as P
    meas, tm = P.load_meas(run)
    lem = pd.Series(meas["Extinction LEM_4_F2_2.3 (1/m)"].to_numpy(float)).rolling(11, center=True, min_periods=3).mean()
    m = (tm >= 60) & (tm <= 900)
    tp = float(tm[m][np.nanargmax(lem.to_numpy()[m])])
    return tp, {"anstieg": (60.0, tp - 60), "spitze": (tp - 60, tp + 60), "nach_spitze": (tp + 120, tp + 600),
                "plateau": (1200.0, 1700.0)}


def evaluate():
    import ledsa_h2_profiles as P
    rows, ser = [], []
    done_lem = set()
    for (run, cam), cfg in KASTEN.items():
        if not (workdir(run, cam) / "kasten_rays.csv.gz").exists():
            print(f"[--] {run} {cam}: keine Rohauslese (read)")
            continue
        t, zc, cz, k = ray_k(run, cam)
        tp, ph = phases(run)
        pos = cfg["pos"]
        # (a) in der Kamera
        cmp_a = {"G22/G21a": ("G22", "G21a", 1, 1), "G21b/G21a": ("G21b", "G21a", 1, 1),
                 "R22/G22 (Widmann)": ("R22", "G22", 0, 1), "B22/G22 (Widmann)": ("B22", "G22", 2, 1)}
        for name, (sa, sb, ca, cb) in cmp_a.items():
            if sa not in k or sb not in k:
                continue
            a, b = k[sa] * widmann(ca), k[sb] * widmann(cb)
            for i, z in enumerate(zc):
                for p, (t0, t1) in ph.items():
                    m = (t >= t0) & (t < t1) & (b[:, i] > K_MIN)
                    if m.sum() >= 3:
                        rows.append(dict(run=run, cam=cam, pos=pos, vergleich=name, z_m=round(z, 2), phase=p,
                                         ratio=float(np.nanmedian(a[m, i] / b[m, i])), n=int(m.sum())))
        # (b) Strahl G22 / G21a gegen Paar-Profil entlang desselben Strahls (638 nm)
        g2, k2 = stacked(run, "F2")
        for s in ("G22", "G21a"):
            for i, z in enumerate(zc):
                ray_m = interp_gap(g2, t, k[s][:, i]) * widmann(1)
                pred_m = ray_mean(k2, Z_CENTERS, cz, z)
                for src, tt, a, b in (("Messung", g2, ray_m, pred_m),):
                    for p, (t0, t1) in ph.items():
                        m = (tt >= t0) & (tt < t1) & (b > K_MIN) & np.isfinite(a)
                        if m.sum() >= 3:
                            rows.append(dict(run=run, cam=cam, pos=pos, vergleich=f"Strahl {s} / Paar-Profil ({src})",
                                             z_m=round(z, 2), phase=p, ratio=float(np.nanmedian(a[m] / b[m])),
                                             n=int(m.sum())))
                    if s == "G22" and round(z, 2) in Z_SHOW:
                        for q, v in (("box", a), ("pair", b)):
                            ser.append(pd.DataFrame(dict(run=run, pos=pos, source=src, z_m=round(z, 2), kind=q, t_s=tt,
                                                         k=v)).iloc[::5])
        # Empfindlichkeit Kameralage: Strahlmittel mit der freien Resektionslage (Paar-Profil unveraendert in
        # Tabellengeometrie)
        xyz = resect_pos(run, pos)
        if xyz is not None:
            tr, _, czr, kr = ray_k(run, cam, xyz)
            for i, z in enumerate(zc):
                ray_m = interp_gap(g2, tr, kr["G22"][:, i]) * widmann(1)
                pred_m = ray_mean(k2, Z_CENTERS, czr, z)
                for p, (t0, t1) in ph.items():
                    m = (g2 >= t0) & (g2 < t1) & (pred_m > K_MIN) & np.isfinite(ray_m)
                    if m.sum() >= 3:
                        rows.append(dict(run=run, cam=cam, pos=pos,
                                         vergleich="Strahl G22 / Paar-Profil (Messung, Resektionslage)", z_m=round(z, 2),
                                         phase=p, ratio=float(np.nanmedian(ray_m[m] / pred_m[m])), n=int(m.sum())))
            print(f"{run} {cam} {pos}: Resektionslage {xyz}")
        # (c) gestapelt F2 / F2K gegen LEM, einmal je Lauf
        if run in done_lem:
            continue
        done_lem.add(run)
        meas, tm = P.load_meas(run)
        for h, c in ((1.5, "Extinction LEM_2_F2_1.5 (1/m)"), (1.9, "Extinction LEM_3_F2_1.9 (1/m)"),
                     (2.3, "Extinction LEM_4_F2_2.3 (1/m)")):
            lem = pd.Series(meas[c].to_numpy(float)).rolling(11, center=True, min_periods=3).mean().to_numpy()
            j = int(np.argmin(np.abs(Z_CENTERS - h)))
            for room in ("F2", "F2K"):
                g, kk = stacked(run, room)
                le = np.interp(g, tm, lem)
                for p, (t0, t1) in ph.items():
                    m = (g >= t0) & (g < t1) & (le > K_MIN) & np.isfinite(kk[:, j])
                    if m.sum() >= 3:
                        rows.append(dict(run=run, cam="-", pos="-", vergleich=f"{room} gestapelt / LEM", z_m=h, phase=p,
                                         ratio=float(np.nanmedian(kk[m, j] / le[m])), n=int(m.sum())))
        print(f"{run}: LEM-Spitze 2,3 m bei {tp:.0f} s; Phasen " + ", ".join(f"{p} {a:.0f}-{b:.0f}" for p, (a, b) in ph.items()))
    df = pd.DataFrame(rows)
    df.to_csv(INV / "ledsa_kasten_rays.csv", index=False, float_format="%.4f")
    pd.concat(ser).to_csv(INV / "ledsa_kasten_rays_series.csv.gz", index=False, float_format="%.5g", compression={"method": "gzip", "mtime": 0})
    order = ["anstieg", "spitze", "nach_spitze", "plateau"]
    for (run, pos, v), g in df.groupby(["run", "pos", "vergleich"], sort=False):
        sub = g[g.z_m.isin(Z_SHOW + (1.5, 1.9, 2.3))]
        print(f"\n{run} {pos} | {v}")
        print(sub.pivot(index="z_m", columns="phase", values="ratio").reindex(columns=order).round(2).to_string())
    print(f"\n[ok] {INV / 'ledsa_kasten_rays.csv'}")


# ----------------------------------------------------------------------------------------------- plot
def plot():
    """Bildunterschrift: Kasten-Kamera F2LL, mittleres k entlang der Sehstrahlen zu LED 2.2 gruen (ohne Inversion, 638 nm)
    gegen das gestapelte F2-Paar-Profil (LED 2.1), entlang derselben Strahlen integriert. Oben: k bei z = 1,85 m
    (Strahlmittel ueber 1,107-1,85 m). Unten: Verhaeltnis Kastenstrahl / Paar-Profil fuer LEDs bei 1,45 / 1,85 /
    2,45 m. Senkrechte Linien: Erloeschen (gestrichelt), LEM-Spitze 2,3 m (punktiert). Verhaeltnis nur, wo das
    Paar-Profil > 0,1 1/m."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    sys.path.insert(0, str(REPO / "2_Analysis" / "Plotstyle"))
    sys.path.insert(0, str(REPO / "1_Measurements" / "_Scripts"))
    import h2_plotstyle as ps
    import firetest_pipeline as fp
    meta = fp.load_metadata(REPO / "1_Measurements" / "experiment_metadata.txt")
    s = pd.read_csv(INV / "ledsa_kasten_rays_series.csv.gz")
    s = s[s.pos == FIG_CAM]
    runs = [r for (r, _), v in KASTEN.items() if v["pos"] == FIG_CAM]
    zcol = {1.45: "C0", 1.85: "C1", 2.45: "C4"}           # C2 = Kastenstrahl oben
    with ps.paper_style(9):
        w = ps.figsize_single()[0]
        fig, axs = plt.subplots(2, len(runs), figsize=(w, w * 0.7), sharex=True, sharey="row")
        for j, run in enumerate(runs):
            ax, bx = axs[0, j], axs[1, j]
            for kind, c in (("box", "C2"), ("pair", "k")):
                g = s[(s.run == run) & (s.source == "Messung") & (s.z_m == 1.85) & (s.kind == kind)]
                ax.plot(g.t_s, g.k, color=c, lw=1.0)
            for z, c in zcol.items():
                a = s[(s.run == run) & (s.source == "Messung") & (s.z_m == z)]
                box, pair = a[a.kind == "box"].k.to_numpy(), a[a.kind == "pair"].k.to_numpy()
                r = np.where(pair > K_MIN, box / pair, np.nan)
                bx.plot(a[a.kind == "box"].t_s, pd.Series(r).rolling(5, center=True, min_periods=2).mean(), color=c,
                        lw=0.9)
            tp, _ = phases(run)
            fo = float(meta[run]["Burning_Duration"])
            for x in (ax, bx):
                x.axvline(fo, color="0.4", lw=0.6, ls="--")
                x.axvline(tp, color="0.4", lw=0.6, ls=":")
                x.grid(True, alpha=0.2)
            bx.axhline(1, color="k", lw=0.5)
            _, _, _, lab = ps.series_style(run)
            fuel, rest = lab.split(" ", 1)
            ax.text(0.96, 0.96, ps.tex(f"{fuel}\n{rest} R{run[-1]}"), transform=ax.transAxes, fontsize=6, va="top",
                    ha="right", linespacing=1.1)
            bx.set_xlabel(r"$t$ / s")
        axs[0, 0].set_ylabel(r"$\bar{k}$ along ray / m$^{-1}$")
        axs[0, 0].set_ylim(bottom=0)
        axs[1, 0].set_ylabel(r"box ray / pair profile")
        axs[1, 0].set_ylim(0.7, 1.4)
        axs[0, 0].set_xlim(0, 1800)
        fig.tight_layout(rect=(0, 0.09, 1, 1))
        fig.legend(handles=[Line2D([], [], color="C2", lw=1.0, label="box camera ray (LED 2.2 green)"),
                            Line2D([], [], color="k", lw=1.0, label="pair profile along the same ray")]
                   + [Line2D([], [], color=c, lw=0.9, label=ps.tex(f"ratio, LED at z = {z} m")) for z, c in zcol.items()],
                   loc="lower center", ncol=3, frameon=False, fontsize=6.5)
        for ext in ("png", "pdf"):
            fig.savefig(INV / f"ledsa_kasten_rays.{ext}")
        plt.close(fig)
    print(f"[ok] {INV / 'ledsa_kasten_rays.png'}")


def exponent():
    """Differentieller Test des Widmann-Exponenten wie Test A der Hasenheide-1-Auswertung: je (Kamera, Zeit,
    Hoehenbin >= 1,0 m) ln k_norm gegen ln lambda ueber LED 2.2 rot/gruen/blau (nebeneinander, praktisch derselbe
    Strahl), n_true = 1,0088 - Steigung; dazu getrennt rot-gruen und gruen-blau. Nur Kameras mit allen drei Streifen
    (Kaesten), alle drei Kanaele k_norm > K_MIN. -> inventory/ledsa_kasten_rays_exponent.csv (Median je Lauf/Kamera/Phase
    und gepoolt) und factor_dev_pct = (638/521)^|n - 1,0088| - 1 (Fehler der gruen->638-nm-Normierung)."""
    rows = []
    lam = {"R22": LAM[0], "G22": LAM[1], "B22": LAM[2]}
    ch = {"R22": 0, "G22": 1, "B22": 2}
    ll = np.log(list(lam.values()))
    for (run, cam), cfg in KASTEN.items():
        if not (workdir(run, cam) / "kasten_rays.csv.gz").exists():
            continue
        t, zc, cz, k = ray_k(run, cam)
        if not all(s in k for s in lam):
            continue
        _, ph = phases(run)
        kn = {s: k[s] * widmann(ch[s]) for s in lam}
        for i, z in enumerate(zc):
            if z < 1.0:
                continue
            for p, (t0, t1) in ph.items():
                m = (t >= t0) & (t < t1) & np.all([kn[s][:, i] > K_MIN for s in lam], axis=0)
                for j in np.flatnonzero(m):
                    v = np.log([kn[s][j, i] for s in lam])
                    rows.append(dict(run=run, cam=cam, pos=cfg["pos"], phase=p, z_m=round(z, 2),
                                     n3=EXP - np.polyfit(ll, v, 1)[0],
                                     n_rg=EXP - (v[0] - v[1]) / np.log(LAM[0] / LAM[1]),
                                     n_gb=EXP - (v[1] - v[2]) / np.log(LAM[1] / LAM[2])))
    d = pd.DataFrame(rows)
    agg = lambda g: pd.Series(dict(n=len(g), n3=g.n3.median(), n_rg=g.n_rg.median(), n_gb=g.n_gb.median()))  # noqa: E731
    out = pd.concat([d.groupby(["run", "cam", "pos", "phase"]).apply(agg).reset_index(),
                     d.groupby(["run", "cam", "pos"]).apply(agg).reset_index().assign(phase="alle"),
                     agg(d).to_frame().T.assign(run="gepoolt", cam="-", pos="-", phase="alle")], ignore_index=True)
    out["factor_dev_pct"] = 100 * ((638.0 / LAM[1]) ** (EXP - out.n3.astype(float)).abs() - 1)
    with open(INV / "ledsa_kasten_rays_exponent.csv", "w", encoding="utf-8", newline="") as f:
        f.write("# ledsa_h2_kasten_rays.py: Widmann-Exponent aus LED 2.2 rot/gruen/blau (Test A der Hasenheide-1-Auswertung); "
                "factor_dev_pct = Fehler der gruen->638-nm-Normierung\n")
        out.to_csv(f, index=False, float_format="%.4f")
    print(out[out.phase == "alle"].round(3).to_string(index=False))
    print(f"[ok] {INV / 'ledsa_kasten_rays_exponent.csv'}")


PLAN_RUNS = ("H2_uvcb_220_300_R2", "H2_nhep_220_600_R1")   # Raumfigur je Lauf mit allen drei Kameras
CAM_COL = {"F2L": "C9", "F2LL": "C3", "F2LU": "C5"}


def plot_f2(run):
    """Bildunterschrift: Raumverteilung in F2 (je Lauf, Datei ledsa_kasten_rays_f2_<Lauf ohne H2_>). Links: Grundriss F2
    (setup/ledsa_f2_plan.csv; Waende grau, Tueren als Luecken) mit den Sehstrahlen der drei Kameras zu LED 2.2
    (durchgezogen) und LED 2.1 (gestrichelt), LEM-Strahlen (schwarz, 1,5 / 1,9 / 2,3 m) und Thermoelementbaum (Kreuz).
    Rechts: je Kamera mittleres k entlang des Strahls zu LED 2.2 gruen (ohne Inversion) geteilt durch das gestapelte
    Paar-Profil entlang desselben Strahls, fuer LEDs bei 1,45 / 1,85 / 2,45 m. Senkrechte Linien: Erloeschen
    (gestrichelt), LEM-Spitze 2,3 m (punktiert). F2L = Paar unten (Strahlen an der Wand zum Flur), F2LL/F2LU = Kaesten
    unten/oben."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    sys.path.insert(0, str(REPO / "2_Analysis" / "Plotstyle"))
    sys.path.insert(0, str(REPO / "1_Measurements" / "_Scripts"))
    import h2_plotstyle as ps
    import firetest_pipeline as fp
    meta = fp.load_metadata(REPO / "1_Measurements" / "experiment_metadata.txt")
    s = pd.read_csv(INV / "ledsa_kasten_rays_series.csv.gz")
    s = s[s.run == run]
    strips, cams = geometry()
    plan = pd.read_csv(HERE / "setup" / "ledsa_f2_plan.csv", comment="#").set_index("id")
    xb = lambda ident: plan.loc[ident, ["v1", "v2", "v3", "v4", "v5", "v6"]].astype(float).tolist()  # noqa: E731
    tree = plan.loc["TC_F2_2_5", ["v1", "v2", "v3"]].astype(float).tolist()
    poss = [p for p in ("F2L", "F2LL", "F2LU") if p in set(s.pos)]
    zcol = {1.45: "C0", 1.85: "C1", 2.45: "C4"}
    tp, _ = phases(run)
    fo = float(meta[run]["Burning_Duration"])
    with ps.paper_style(9):
        w = ps.figsize_single()[0]
        fig = plt.figure(figsize=(w, w * 0.78))
        gs = fig.add_gridspec(len(poss), 2, width_ratios=[1.15, 1], hspace=0.12, wspace=0.3)
        ax = fig.add_subplot(gs[:, 0])
        # Raum F2 (setup/ledsa_f2_plan.csv): Innenflaechen x 0 / 4,5 (Wall_07), y 4,4 (Wall_05) / 7,7 (Wall_03 bzw. Mesh-Grenze);
        # Tueren und Fenster als Luecken, Vorsprung Wall_01
        X0, X1 = 0.0, xb("Wall_07")[0]
        Y0, Y1 = xb("Wall_05")[3], xb("Wall_03")[2]
        d1, d2, wf = xb("Door_F1-F2")[:2], xb("Door_F2-FC")[:2], xb("Window_F2")[2:4]
        wall = dict(color="0.55", lw=2.0, solid_capstyle="butt")
        ax.plot([X0, d1[0]], [Y0, Y0], **wall)
        ax.plot([d1[1], X1], [Y0, Y0], **wall)
        ax.plot([X0, d2[0]], [Y1, Y1], **wall)
        ax.plot([d2[1], X1], [Y1, Y1], **wall)
        ax.plot([X0, X0], [Y0, Y1], **wall)
        ax.plot([X1, X1], [Y0, wf[0]], **wall)
        ax.plot([X1, X1], [wf[1], Y1], **wall)
        ax.plot([X1, X1], wf, color="C0", lw=2.0, solid_capstyle="butt")
        x0, x1, y0, y1 = xb("Wall_01")[:4]
        ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, color="0.55", lw=0))
        ax.text(sum(d1) / 2, Y0 + 0.08, "door to F1", ha="center", va="bottom", fontsize=6)
        ax.text(sum(d2) / 2 + 0.05, Y1 - 0.08, "door to corridor", ha="left", va="top", fontsize=6)
        ax.text(X1 - 0.08, sum(wf) / 2, "window", rotation=90, ha="right", va="center", fontsize=6)
        for p in poss:
            cx, cy = cams.loc[p, ["x_m", "y_m"]].astype(float)
            for led, ls in (("LED2.2", "-"), ("LED2.1", "--")):
                for _, g in strips[(strips.led_id == led) & (strips.colour == "gruen")].iterrows():
                    ax.plot([cx, g.x_top_m], [cy, g.y_top_m], color=CAM_COL[p], ls=ls, lw=0.8)
            ax.plot(cx, cy, "s", color=CAM_COL[p], ms=4)
            off = {"F2L": (4, -9), "F2LL": (5, -6), "F2LU": (-24, -6)}[p]
            ax.annotate(p, (cx, cy), xytext=off, textcoords="offset points", fontsize=6, color=CAM_COL[p])
        for h in ("1_5", "1_9", "2_3"):
            x0, x1, y0, y1 = xb(f"LEM_LOS_F2_{h}")[:4]
            ax.plot([x0, x1], [y0, y1], color="k", lw=1.2)
        ax.plot(tree[0], tree[1], "kx", ms=4)
        for _, g in strips[strips.room == "F2"].iterrows():
            ax.plot(g.x_top_m, g.y_top_m, "o", color="0.3", ms=2)
        ax.set_aspect("equal")
        ax.set_xlim(-0.2, 4.75)
        ax.set_ylim(4.2, 7.9)
        ax.set_xlabel(r"$x$ / m")
        ax.set_ylabel(r"$y$ / m")
        ax.grid(True, alpha=0.2)
        for i, p in enumerate(poss):
            bx = fig.add_subplot(gs[i, 1])
            for z, c in zcol.items():
                a = s[(s.pos == p) & (s.source == "Messung") & (s.z_m == z)]
                box, pair = a[a.kind == "box"].k.to_numpy(), a[a.kind == "pair"].k.to_numpy()
                r = np.where(pair > K_MIN, box / pair, np.nan)
                bx.plot(a[a.kind == "box"].t_s, pd.Series(r).rolling(5, center=True, min_periods=2).mean(), color=c,
                        lw=0.9)
            bx.axhline(1, color="k", lw=0.5)
            bx.axvline(fo, color="0.4", lw=0.6, ls="--")
            bx.axvline(tp, color="0.4", lw=0.6, ls=":")
            bx.set_ylim(0.7, 1.4)
            bx.set_xlim(0, 1800)
            bx.grid(True, alpha=0.2)
            bx.text(0.98, 0.93, p, transform=bx.transAxes, ha="right", va="top", fontsize=7, color=CAM_COL[p])
            if i < len(poss) - 1:
                bx.tick_params(labelbottom=False)
            else:
                bx.set_xlabel(r"$t$ / s")
            if i == len(poss) // 2:
                bx.set_ylabel(r"ray / pair profile")
        fig.subplots_adjust(left=0.09, right=0.98, top=0.98, bottom=0.2)
        fig.legend(handles=[Line2D([], [], color="0.3", lw=0.8, label="ray to LED 2.2"),
                            Line2D([], [], color="0.3", lw=0.8, ls="--", label="ray to LED 2.1"),
                            Line2D([], [], color="k", lw=1.2, label="LEM beams"),
                            Line2D([], [], color="k", marker="x", ls="", ms=4, label="TC tree")]
                   + [Line2D([], [], color=c, lw=0.9, label=ps.tex(f"LED at z = {z} m")) for z, c in zcol.items()],
                   loc="lower center", ncol=4, frameon=False, fontsize=6.5)
        for ext in ("png", "pdf"):
            fig.savefig(INV / f"ledsa_kasten_rays_f2_{run[3:]}.{ext}")
        plt.close(fig)
    print(f"[ok] {INV / f'ledsa_kasten_rays_f2_{run[3:]}.png'}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "eval"
    if cmd == "read":
        read(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 5)
    elif cmd == "geo":
        geo_plot(sys.argv[2], sys.argv[3])
    elif cmd == "exponent":
        exponent()
    elif cmd == "eval":
        evaluate()
        exponent()
        plot()
        for r in PLAN_RUNS:
            plot_f2(r)
    elif cmd == "plot":
        plot()
        for r in PLAN_RUNS:
            plot_f2(r)
