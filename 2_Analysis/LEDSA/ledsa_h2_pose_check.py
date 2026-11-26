# -*- coding: utf-8 -*-
r"""Kameralagen F2: Tabelle (setup/ledsa_camera_positions.csv) gegen Resektion, Pruefung 2026-10-22.

Anlass: die freie Resektion (ledsa_resection_check.py: nur Streifen-Endpunkte, Brennweite fest auf dem EXIF-Nennwert)
legt F2L/F2LU anders als die Tabelle (B1 y 7,35 statt 6,996, x 0,18 statt 0; B3 2,95 / 4,93 / 1,84 statt 2,808 / 5,07 /
1,756). Fuer LEDSA zaehlt die Weglaenge (Tiefe x beim Paar, y bei den Kaesten).
  fit      (Conda-Env ledsa, rawpy) Lochkamera an ALLE LEDs der in ledsa_h2_kasten_rays.KASTEN verfolgten Streifen
           (Referenzbild; Zeile per Parabel, Spalte per Schwerpunkt; Hoehe durch Abzaehlen vom unteren Ende, 60 LEDs/m),
           Brennweite und radiale Verzeichnung k1/k2 frei, Hauptpunkt Bildmitte, soft-L1. Lage frei, fest auf der
           Tabelle, fest auf der alten Resektion; Gegenproben nur LED 2.1 / ohne LED 2.1 -> setup/ledsa_pose_check.csv
  plateau  (hh2-venv) physikalische Gegenprobe ohne Optikmodell: am Plateau (1200-1700 s, Raum durchmischt) muss jeder
           Strahl dasselbe mittlere k liefern -> Strahl (LED 2.2 gruen und LED 2.1 gerade, LEDs bei 1,45 / 1,85 / 2,45 m)
           / Paar-Profil entlang desselben Strahls je Lage -> setup/ledsa_pose_plateau.csv
Ergebnis 2026-10-22: Der volle Fit ist nicht konsistent (gesamt 10-19 px, Teilmengen 3-7 px an weit auseinander
liegenden Lagen, B3 z 1,96-2,12 m, B1 x -0,08 m = hinter der Wand) -> Optikmodell/Streifenkoordinaten reichen fuer cm
nicht; robust nur B1 seitlich y ~7,25-7,35 (Tabelle 70 px gegen 19 px). Plateau: Tabelle B1 0,98-1,06, B2 0,91-1,00,
B3 0,94-1,01; alte Resektion B1 1,03-1,12, B3 0,93-0,97; voller Fit B2 0,89-0,93, B3 0,86-0,89 -> die Tabellenlage
bleibt (Weglaengen der Tabelle in sich am gleichfoermigsten; Paar zusaetzlich gegen die LEM am Plateau mit Belagabzug
0,96-1,04). B1 seitlich ~0,3 m daneben aendert die Weglaengen um < 1 %.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import ledsa_h2_kasten_rays as K   # noqa: E402

OUT_FIT = HERE / "setup" / "ledsa_pose_check.csv"
OUT_PLATEAU = HERE / "setup" / "ledsa_pose_plateau.csv"
LOOK = {"F2L": (1, 0, 0), "F2U": (1, 0, 0), "F2LL": (0, 1, 0), "F2LU": (0, 1, 0)}
EXIF_F = {"B1": (18, 22.3), "J1": (18, 22.3), "B2": (15, 22.3), "B3": (15, 22.3)}   # mm, Sensorbreite mm


def points(run, cam):
    """(u, v, X, Y, Z, Streifen) je LED im Referenzbild (Vollbild-Pixel)."""
    from scipy.signal import find_peaks
    strips, _ = K.geometry()
    wd, info, imgdir, P, geo = K._geo(run, cam)
    pos = K.KASTEN[(run, cam)]["pos"]
    rows = []
    for s, (p, a, b, ch) in geo.items():
        img = P[ch]
        rr = np.arange(a, b + 1)
        cc = np.round(np.polyval(p, rr)).astype(int)
        prof = np.stack([img[rr, cc + o] for o in range(-K.W_PX, K.W_PX + 1)], axis=1).sum(axis=1)
        prof = np.convolve(prof, np.ones(3) / 3, mode="same")
        pk, _ = find_peaks(prof, distance=6, prominence=0.15 * np.percentile(prof, 90))
        led, colour, mounting = K.STRIP_ID[s]
        g = strips[(strips.led_id == led) & (strips.colour == colour) & (strips.mounting == mounting)].iloc[0]
        x, y = g.x_top_m, g.y_top_m
        if s == "G22" and "B22" not in geo:              # Paar-Kamera: gruen + blau als ein Streifen
            gb = strips[(strips.led_id == "LED2.2") & (strips.colour == "blau")].iloc[0]
            x, y = (x + gb.x_top_m) / 2, (y + gb.y_top_m) / 2
        z = g.z_bottom_m + np.arange(len(pk))[::-1] * K.PITCH_M
        for ri, zi in zip(rr[pk], z):
            if zi > 2.535:                               # ueberzaehlige Spitzen oben (Reflex), s. B1 147 statt 143
                continue
            c0 = int(round(np.polyval(p, ri)))
            seg = np.clip(img[ri - 2:ri + 3, c0 - 8:c0 + 9].sum(axis=0), 0, None)
            seg = np.clip(seg - np.median(seg), 0, None)
            col = c0 - 8 + (seg * np.arange(seg.size)).sum() / seg.sum() if seg.sum() > 0 else c0
            j = ri - rr[0]
            pr = prof[j - 1:j + 2]
            den = pr[0] - 2 * pr[1] + pr[2] if len(pr) == 3 else 0
            drow = 0.5 * (pr[0] - pr[2]) / den if den != 0 else 0.0
            rows.append((2 * col + 0.5, 2 * (ri + drow) + 0.5, x, y, zi, s))
    return pd.DataFrame(rows, columns=["u", "v", "X", "Y", "Z", "strip"]), 2 * P[1].shape[1], 2 * P[1].shape[0], pos


def _R0(look):
    f = np.array(look, float)
    up = np.array([0, 0, 1.0])
    return np.stack([np.cross(f, up), -up, f])          # Kamera rechts / unten / vorwaerts in Weltkoordinaten


def _project(rv, f, k1, k2, C, X, W, H, R0):
    from scipy.spatial.transform import Rotation
    R = Rotation.from_rotvec(rv).as_matrix() @ R0
    Xc = (X - C) @ R.T
    xn, yn = Xc[:, 0] / Xc[:, 2], Xc[:, 1] / Xc[:, 2]
    r2 = xn ** 2 + yn ** 2
    d = 1 + k1 * r2 + k2 * r2 ** 2
    return np.column_stack([W / 2 + f * xn * d, H / 2 + f * yn * d])


def _fit(df, W, H, f0, C0, R0, C_fixed=None):
    from scipy.optimize import least_squares
    X, uv = df[["X", "Y", "Z"]].to_numpy(float), df[["u", "v"]].to_numpy(float)
    if C_fixed is None:
        fun = lambda p: (_project(p[3:6], p[6], p[7], p[8], p[:3], X, W, H, R0) - uv).ravel()   # noqa: E731
        p0 = np.r_[C0, 0, 0, 0, f0, 0, 0]
    else:
        Cf = np.asarray(C_fixed, float)
        fun = lambda p: (_project(p[:3], p[3], p[4], p[5], Cf, X, W, H, R0) - uv).ravel()     # noqa: E731
        p0 = np.r_[0, 0, 0, f0, 0, 0]
    r = least_squares(fun, p0, loss="soft_l1", f_scale=3.0, x_scale="jac")
    res = r.fun.reshape(-1, 2)
    try:
        sd = np.sqrt(np.diag(np.linalg.inv(r.jac.T @ r.jac) * (r.fun ** 2).sum() / (len(r.fun) - len(p0))))
    except np.linalg.LinAlgError:
        sd = np.full(len(p0), np.nan)
    return r.x, sd, float(np.sqrt((res ** 2).sum(axis=1).mean())), float(np.abs(res).max())


def fit():
    _, cams = K.geometry()
    out = []
    for (run, cam), cfg in K.KASTEN.items():
        df, W, H, pos = points(run, cam)
        R0 = _R0(LOOK[pos])
        fmm, sw = EXIF_F[cam]
        f0 = fmm / sw * W
        C_tab = cams.loc[pos, ["x_m", "y_m", "z_m"]].astype(float).to_numpy()
        base = dict(run=run, cam=cam, pos=pos, n_leds=len(df))
        print(f"\n{run} {cam} {pos}: {len(df)} LEDs, f(EXIF) {f0:.0f} px")
        variants = [("frei, alle Streifen", df, None)]
        for name, C in (("fest Tabelle", C_tab), ("fest alte Resektion", K.resect_pos(run, pos))):
            if C is not None:
                variants.append((name, df, C))
        variants += [("frei, nur LED 2.1", df[df.strip.str.startswith("G21")], None),
                     ("frei, ohne LED 2.1", df[~df.strip.str.startswith("G21")], None)]
        for name, d, C in variants:
            x, sd, rms, mx = _fit(d, W, H, f0, C_tab, R0, C)
            if C is None:
                row = dict(variante=name, x_m=x[0], y_m=x[1], z_m=x[2], sx_m=sd[0], sy_m=sd[1], sz_m=sd[2],
                           f_mm=x[6] / W * sw, k1=x[7], k2=x[8])
            else:
                row = dict(variante=name, x_m=C[0], y_m=C[1], z_m=C[2], f_mm=x[3] / W * sw, k1=x[4], k2=x[5])
            row.update(rms_px=rms, max_px=mx, n_punkte=len(d))
            out.append({**base, **row})
            print(f"  {name:22s} C = ({row['x_m']:.3f}, {row['y_m']:.3f}, {row['z_m']:.3f}), f {row['f_mm']:.1f} mm, "
                  f"RMS {rms:.1f} px (max {mx:.0f})")
    with open(OUT_FIT, "w", encoding="utf-8", newline="") as f:
        f.write("# ledsa_h2_pose_check.py fit: Lochkamera an alle LEDs (Brennweite, k1, k2 frei; Hauptpunkt Bildmitte)\n")
        pd.DataFrame(out).to_csv(f, index=False, float_format="%.4f")
    print(f"[ok] {OUT_FIT}")


def plateau():
    import warnings
    Z_CENTERS = K.Z_CENTERS
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    _, cams = K.geometry()
    pf = pd.read_csv(OUT_FIT, comment="#")
    out = []
    for (run, cam), cfg in K.KASTEN.items():
        pos = cfg["pos"]
        g2, k2 = K.stacked(run, "F2")
        lagen = {"Tabelle": tuple(cams.loc[pos, ["x_m", "y_m", "z_m"]].astype(float))}
        r = K.resect_pos(run, pos)
        if r is not None:
            lagen["alte Resektion"] = r
        f = pf[(pf.run == run) & (pf.cam == cam) & (pf.variante == "frei, alle Streifen")]
        if len(f):
            lagen["Fit alle LEDs"] = tuple(f[["x_m", "y_m", "z_m"]].iloc[0])
        for name, xyz in lagen.items():
            t, zc, cz, k = K.ray_k(run, cam, xyz)
            for s in ("G22", "G21a"):
                for z in K.Z_SHOW:
                    i = int(np.argmin(np.abs(zc - z)))
                    a = K.interp_gap(g2, t, k[s][:, i]) * K.widmann(1)
                    b = K.ray_mean(k2, Z_CENTERS, cz, zc[i])
                    m = (g2 >= 1200) & (g2 < 1700) & np.isfinite(a) & (b > K.K_MIN)
                    if m.sum() > 3:
                        out.append(dict(run=run, cam=cam, pos=pos, lage=name, x_m=xyz[0], y_m=xyz[1], z_m=xyz[2],
                                        strahl=s, z_led_m=round(zc[i], 2),
                                        ratio_plateau=float(np.nanmedian(a[m] / b[m]))))
    d = pd.DataFrame(out)
    with open(OUT_PLATEAU, "w", encoding="utf-8", newline="") as f:
        f.write("# ledsa_h2_pose_check.py plateau: Strahl / Paar-Profil am Plateau 1200-1700 s je Kameralage (soll 1)\n")
        d.to_csv(f, index=False, float_format="%.4f")
    s = d.groupby(["run", "cam", "pos", "lage"], sort=False).ratio_plateau.agg(["min", "max"]).round(2)
    print(s.to_string())
    print(f"[ok] {OUT_PLATEAU}")


if __name__ == "__main__":
    {"fit": fit, "plateau": plateau}[sys.argv[1]]()
