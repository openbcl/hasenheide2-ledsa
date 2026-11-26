# -*- coding: utf-8 -*-
r"""Pruefung der LEDSA-Kamerapositionen in F2 per Resektion aus den LED-Streifen (H2).

Je Bild (Vorschau-JPEG aus dem RAW im Bildarchiv, vor der Zuendung): LED-Streifen erkennen (Farbmaske, raeumliche Gruppen,
zeilenweises Verfolgen — robust gegen die Verzeichnungs-Kruemmung am Bildrand), den Streifen aus
setup/ledsa_led_strips.csv zuordnen und eine Lochkamera fitten: Brennweite aus EXIF (B2/B3 EF-M 15 mm, B1/J1 18 mm,
B4 60 mm), Hauptpunkt = Bildmitte, radiale Verzeichnung k1 frei; (a) Position frei, (b) Position fest auf den
Kandidaten (setup/ledsa_camera_positions.csv). Verwendet werden die nicht angeschnittenen Endpunkte (oben/unten).
Zuordnung (beide Blickrichtungen in F2 ergeben dieselbe Reihenfolge links -> rechts): LED 2.2 Rot, LED 2.2 Gruen,
LED 2.2 Blau, LED 2.1 gerade, LED 2.1 schraeg; Gruen dicht am Blau (< 150 px) = LED 2.2, rechts davon genau zwei = LED 2.1.
LED 2.2 Rot geht NICHT in die Posen ein: mit x = 3,028 der urspruenglichen Angabe lagen seine Enden in den Kasten-
Ansichten 220-260 px daneben (alle anderen 5-35 px); seit 2026-10-13 steht in der CSV der korrigierte Wert 3,208, Rot
bleibt trotzdem draussen, damit die Triangulation ein unabhaengiger Beleg dafuer bleibt. Stattdessen wird er trianguliert, je Ansicht nur in der seitlichen (gut bestimmten)
Koordinate: Kaesten (Blick +y) -> x in der Wandebene y = 7,654, F2-Paar (Blick +x) -> y.

Ergebnis 2026-10-12 (setup/ledsa_resection_check.csv):
  * Ansicht B (B3 10.-12.08., B2 13.08.): Position frei (2,94-3,00 / 4,92-4,98 / 1,83-1,84) m, 11-12 px; fest F2LU
    36-43 px gegen F2LL 92-95 px -> F2LU. Ansicht A (B2 10.-12.08., B3 13.08.): nur 4-5 Endpunkte (LED-2.1-Oberenden
    angeschnitten) -> direkt unbestimmt, per Ausschluss F2LL (zwei Kameras, zwei Kastenpositionen).
  * B1 13.08. frei z = 0,98 m (10 px) -> F2L; J1 11.08. frei z = 2,02 m (13 px) -> F2U (stuetzt die Umrechnung der
    Chronik-Kuerzel O/U = oben/unten). B4 10.08. (60 mm, enger Ausschnitt) nicht auswertbar.
  * LED 2.2 Rot: x = 3,213 (oben) / 3,215 (unten) statt 3,028, y = 7,65 und z = 2,528 / 0,055 wie in der Angabe ->
    Zahlendreher, korrigiert auf 3,208 (2026-10-13); oben und unten innerhalb 3 mm uebereinander -> "schraeg" ist keine Neigung.
    Gegenprobe (jeweils ein Streifen aus dem Posen-Fit genommen): alle uebrigen Streifen reproduzieren x auf 0,2-1,3 cm
    (LED 2.1 schraeg am Bildrand 2,5-3,3 cm).
Braucht Zugriff auf das Bildarchiv. Aufruf: python ledsa_resection_check.py
"""
import io
from pathlib import Path

import numpy as np
import pandas as pd
import rawpy
from PIL import Image, ImageOps
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
from ledsa_paths import w_path                 # noqa: E402  (Rohbilder seit 2026-10-13 sortiert)
LED = pd.read_csv(HERE / "setup" / "ledsa_led_strips.csv", comment="#")
POS = pd.read_csv(HERE / "setup" / "ledsa_camera_positions.csv", comment="#").set_index("position_id")
OUT = HERE / "setup" / "ledsa_resection_check.csv"
SENSOR_W_MM = {"M50": 22.3, "R50": 22.3, "R7": 22.3, "D610": 35.9}
AQU, PAIR = ["F2LL", "F2LU"], ["F2L", "F2U"]
# (Kamera, Tag, Lauf, Datei, Modell, Brennweite mm, Kandidaten, Blickrichtung)
CASES = [
    ("B2", "10.08.", "H2_uvcb_160_075_R1", r"26-08-10\B2\V1\IMG_0159.CR3", "M50", 15, AQU, (0, 1, 0)),
    ("B3", "10.08.", "H2_uvcb_160_075_R1", r"26-08-10\B3\V1\IMG_7034.CR3", "M50", 15, AQU, (0, 1, 0)),
    ("B2", "11.08.", "H2_b30_220_300_R1", r"26-08-11\B2\V3\IMG_1590.CR3", "M50", 15, AQU, (0, 1, 0)),
    ("B3", "11.08.", "H2_b30_220_300_R1", r"26-08-11\B3\V3\IMG_9026.CR3", "M50", 15, AQU, (0, 1, 0)),
    ("B2", "12.08.", "H2_b30_220_300_R2", r"26-08-12\B2\V2\IMG_3428.CR3", "M50", 15, AQU, (0, 1, 0)),
    ("B3", "12.08.", "H2_b30_220_300_R2", r"26-08-12\B3\V2\IMG_0830.CR3", "M50", 15, AQU, (0, 1, 0)),
    ("B2", "13.08.", "H2_nhep_220_600_R2", r"26-08-13\B2\V1\IMG_5307.CR3", "M50", 15, AQU, (0, 1, 0)),
    ("B2", "13.08.", "H2_b30_220_600_R2", r"26-08-13\B2\V3\IMG_6383.CR3", "M50", 15, AQU, (0, 1, 0)),
    ("B3", "13.08.", "H2_b30_220_600_R2", r"26-08-13\B3\V3\IMG_3074.CR3", "M50", 15, AQU, (0, 1, 0)),
    ("B1", "10.08.", "H2_uvcb_160_075_R1", r"26-08-10\B1\260810_V1\DSC_0599.CR3", "R50", 18, PAIR, (1, 0, 0)),
    ("B1", "11.08.", "H2_b30_220_300_R1", r"26-08-11\B1\260811_V3\DSC_0051.CR3", "R50", 18, PAIR, (1, 0, 0)),
    ("B1", "13.08.", "H2_b30_220_600_R2", r"26-08-13\B1\260813_V3\DSC_0065.CR3", "R50", 18, PAIR, (1, 0, 0)),
    ("J1", "13.08.", "H2_b30_220_600_R2", r"26-08-13\J1\V3\2C6A5776.CR3", "R7", 18, PAIR, (1, 0, 0)),
    ("J1", "11.08.", "H2_b30_220_300_R1", r"26-08-11\J1\V3\2C6A0559.CR3", "R7", 18, PAIR, (1, 0, 0)),
    ("B4", "10.08.", "H2_uvcb_160_075_R1", r"26-08-10\B4\V1\DSC_6738.NEF", "D610", 60, PAIR, (1, 0, 0)),
]


def load(rel):
    with rawpy.imread(str(w_path(rel))) as raw:            # rel = alter Schluessel
        th = raw.extract_thumb()
    return np.asarray(ImageOps.exif_transpose(Image.open(io.BytesIO(th.data))).convert("RGB"))


def _tracks(col, ys, xs, H, step=10, tol=15):
    """Streifen zeilenweise verfolgen (robust gegen Verzeichnungs-Kruemmung am Bildrand): je Zeilenband die
    Pixel-Laeufe (Luecke > 15 px trennt) als Mittelpunkte, Verknuepfung zur Spur mit naechstem letzten Punkt."""
    tracks = []
    order = np.argsort(ys)
    ys, xs = ys[order], xs[order]
    edges = np.searchsorted(ys, np.arange(0, H + step, step))
    for b in range(len(edges) - 1):
        xb = np.sort(xs[edges[b]:edges[b + 1]])
        if len(xb) < 3:
            continue
        runs = np.split(xb, np.nonzero(np.diff(xb) > 15)[0] + 1)
        yc = b * step + step / 2
        for r in runs:
            if len(r) < 3:
                continue
            xc = float(np.median(r))
            cand = [t for t in tracks if yc - t[-1][1] <= 120 and abs(t[-1][0] - xc) < tol]
            if cand:
                min(cand, key=lambda t: abs(t[-1][0] - xc)).append((xc, yc))
            else:
                tracks.append([(xc, yc)])
    out = []
    for t in tracks:
        t = np.asarray(t)
        if len(t) < 30 or np.ptp(t[:, 1]) < 400:
            continue
        (xt, yt), (xb_, yb) = t[0], t[-1]
        out.append(dict(colour=col, top=(xt, yt - step / 2), bot=(xb_, yb + step / 2), top_ok=yt > 100,
                        bot_ok=yb < H - 100, x_mid=float(np.interp(H / 2, t[:, 1], t[:, 0])), n=len(t)))
    return out


def detect(a, thr=70):
    r, g, b = (a[..., i].astype(float) for i in range(3))
    masks = {"rot": (r > thr) & (r > 1.8 * g) & (r > 1.8 * b), "gruen": (g > thr) & (g > 1.5 * r) & (g > 1.15 * b),
             "blau": (b > thr) & (b > 1.5 * r) & (b > 1.15 * g)}
    H, Wd = a.shape[:2]
    out = []
    for col, m in masks.items():
        ys, xs = np.nonzero(m)
        if len(xs) < 300:
            continue
        cnt = np.bincount(xs // 50, minlength=Wd // 50 + 3) > 20
        g0 = None
        for k in range(len(cnt)):
            if cnt[k] and g0 is None:
                g0 = k
            if g0 is not None and not cnt[k:k + 3].any():
                sel = (xs >= g0 * 50) & (xs < k * 50)
                out += _tracks(col, ys[sel], xs[sel], H)
                g0 = None
    return sorted(out, key=lambda d: d["x_mid"])


def assign(det):
    """Erkannte Streifen -> (led_id, colour, mounting); unsichere Faelle werden ausgelassen."""
    rot = [d for d in det if d["colour"] == "rot"]
    blau = [d for d in det if d["colour"] == "blau"]
    gruen = [d for d in det if d["colour"] == "gruen"]
    out = []
    if len(rot) == 1:
        out.append((rot[0], ("LED2.2", "rot", "schraeg")))
    if len(blau) == 1:
        xb = blau[0]["x_mid"]
        out.append((blau[0], ("LED2.2", "blau", "gerade")))
        near = [d for d in gruen if abs(d["x_mid"] - xb) < 150]
        right = [d for d in gruen if d["x_mid"] > xb + 150]
        if len(near) == 1:
            out.append((near[0], ("LED2.2", "gruen", "gerade")))
        if len(right) == 2:
            out += [(right[0], ("LED2.1", "gruen", "gerade")), (right[1], ("LED2.1", "gruen", "schraeg"))]
    return out


def project(p, X, f, cx, cy, C=None):
    rv, C, k1 = (p[:3], p[3:6], p[6]) if C is None else (p[:3], C, p[3])
    Xc = (Rotation.from_rotvec(rv).as_matrix() @ (X - C).T).T
    u, v = Xc[:, 0] / Xc[:, 2], Xc[:, 1] / Xc[:, 2]
    s = 1 + k1 * (u ** 2 + v ** 2)
    return np.c_[f * u * s + cx, f * v * s + cy], Xc[:, 2]


def look_rot(look):
    fwd = np.asarray(look, float) / np.linalg.norm(look)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
    return Rotation.from_matrix(np.vstack([right, np.cross(fwd, right), fwd])).as_rotvec()


def fit(x, X, f, cx, cy, look, C_fixed=None, C0=None):
    def res(p):
        uv, z = project(p, X, f, cx, cy, C_fixed)
        return np.r_[(uv - x).ravel(), 1e3 * np.minimum(z, 0)]
    best = None
    for yaw in np.radians([-30, -15, 0, 15, 30]):
        rv = look_rot(Rotation.from_rotvec([0, 0, yaw]).apply(look))
        p0 = np.r_[rv, C0, 0.0] if C_fixed is None else np.r_[rv, 0.0]
        r = least_squares(res, p0, loss="soft_l1", f_scale=30)
        best = r if best is None or r.cost < best.cost else best
    uv, _ = project(best.x, X, f, cx, cy, C_fixed)
    return best, float(np.sqrt(((uv - x) ** 2).sum(1)).mean())


EXCLUDE = {("LED2.2", "rot")}   # urspruenglich x = 3,028 (falsch) -> nicht in die Posen, separat trianguliert


def ray(p, f, cx, cy, uv):
    """Sehstrahl (Ursprung, Richtung) eines Bildpunkts fuer die gefittete Pose p (Verzeichnung invertiert)."""
    rv, C, k1 = p[:3], p[3:6], p[6]
    u0, v0 = (uv[0] - cx) / f, (uv[1] - cy) / f
    u, v = u0, v0
    for _ in range(30):
        sc = 1 + k1 * (u * u + v * v); u, v = u0 / sc, v0 / sc
    d = Rotation.from_rotvec(rv).as_matrix().T @ np.array([u, v, 1.0])
    return C, d / np.linalg.norm(d)


def verdict(row, cands):
    if row.get("n_points", 0) < 6 or not np.isfinite(row.get("err_free_px", np.nan)):
        return "unbestimmt (zu wenige Endpunkte)"
    if row["err_free_px"] > 25:
        return "nicht auswertbar (Fit schlecht)"
    e = sorted(row[f"err_{c}_px"] for c in cands)
    return row["best"] if e[1] > 1.25 * e[0] else f"{row['best']} (knapp)"


def main():
    rows, red_rays = [], {"top": [], "bot": []}
    for cam, day, run, rel, model, fmm, cands, look in CASES:
        a = load(rel)
        H, Wd = a.shape[:2]
        f = fmm / SENSOR_W_MM[model] * Wd
        pairs = assign(detect(a))
        x, X, red = [], [], {}
        for d, key in pairs:
            s = LED[(LED.led_id == key[0]) & (LED.colour == key[1]) & (LED.mounting == key[2])].iloc[0]
            for end, xyz in (("top", (s.x_top_m, s.y_top_m, s.z_top_m)), ("bot", (s.x_bottom_m, s.y_bottom_m, s.z_bottom_m))):
                if not d[f"{end}_ok"]:
                    continue
                if key[:2] in EXCLUDE:
                    red[end] = d[end]
                else:
                    x.append(d[end]); X.append(xyz)
        x, X = np.asarray(x, float), np.asarray(X, float)
        row = dict(cam=cam, day=day, run=run, file=rel, n_points=len(x),
                   strips=" ".join(f"{k[0]}-{k[1]}" for _, k in pairs))
        if len(x) < 6:
            row["verdict"] = "unbestimmt (zu wenige Endpunkte)"
            print(f"{cam} {day}: nur {len(x)} Endpunkte -> uebersprungen"); rows.append(row); continue
        C0 = POS.loc[cands, ["x_m", "y_m", "z_m"]].to_numpy(float).mean(0)
        r, err = fit(x, X, f, Wd / 2, H / 2, look, C0=C0)
        row.update(x_free_m=r.x[3], y_free_m=r.x[4], z_free_m=r.x[5], err_free_px=err)
        for c in cands:
            rc, ec = fit(x, X, f, Wd / 2, H / 2, look, C_fixed=POS.loc[c, ["x_m", "y_m", "z_m"]].to_numpy(float))
            row[f"err_{c}_px"] = ec
        row["best"] = min(cands, key=lambda c: row[f"err_{c}_px"])
        row["verdict"] = verdict(row, cands)
        if row["verdict"] in cands or row["verdict"].endswith("(knapp)"):
            for end, uv in red.items():
                red_rays[end].append((cam, day, ray(r.x, f, Wd / 2, H / 2, uv)))
        rows.append(row)
        print(f"{cam} {day} {run}: frei ({r.x[3]:.2f}, {r.x[4]:.2f}, {r.x[5]:.2f}) m, {err:.0f} px, n = {len(x)} | "
              + " | ".join(f"{c} {row[f'err_{c}_px']:.0f} px" for c in cands) + f"  -> {row['verdict']}")
    df = pd.DataFrame(rows)
    # gut konditioniert ist je Ansicht nur die SEITLICHE Koordinate: Kaesten (Blick +y) -> x in der Wandebene
    # y = 7,654 der Angabe; F2-Paar (Blick +x) -> y in der Ebene x = Mittel der Kasten-Werte
    tri = []
    for end, rr in red_rays.items():
        xs = [C[0] + (7.654 - C[1]) / d[1] * d[0] for cam, day, (C, d) in rr if cam in ("B2", "B3")]
        zs = [C[2] + (7.654 - C[1]) / d[1] * d[2] for cam, day, (C, d) in rr if cam in ("B2", "B3")]
        if not xs:
            continue
        xm = float(np.mean(xs))
        ys_ = [C[1] + (xm - C[0]) / d[0] * d[1] for cam, day, (C, d) in rr if cam not in ("B2", "B3")]
        tri.append(f"LED2.2 rot {end}: x = {xm:.3f} (Spanne {min(xs):.3f}-{max(xs):.3f}, {len(xs)} Kasten-Ansichten), "
                   f"z = {np.mean(zs):.3f}" + (f", y = {np.mean(ys_):.3f} ({len(ys_)} F2-Paar-Ansichten)" if ys_ else ""))
        print("Triangulation " + tri[-1])
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# Resektion aus LED-Streifen-Endpunkten, erzeugt von ledsa_resection_check.py; err_* = mittlerer "
                 "Rueckprojektionsfehler bei fester Kandidatenposition, *_free = Position frei gefittet; LED 2.2 rot "
                 "nicht in den Posen (unabhaengige Pruefung von x; Angabe 3,028, korrigiert 3,208)\n")
        for t in tri:
            fh.write(f"# Triangulation {t}\n")
        df.to_csv(fh, index=False, float_format="%.3f", lineterminator="\n")
    print(f"[ok] {OUT.relative_to(HERE)}")


if __name__ == "__main__":
    main()
