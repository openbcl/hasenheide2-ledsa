# Diagnose 2026-11-25 (LEDSA im dichten Rauch, Fernfeld-Baender); README.md hier. Aufruf: python fremd_im_band.py <ausgabeordner>
# Punkt 4: (a) Pixelzahl der Fernfeld-Baender je LED und Seite (LEDSA build_farfield_geometry), (b) Fremd-Fundstellen
# (LEDs, die -s1 fand, die aber nicht in den Suchbereichen sind -> nicht aus den Baendern ausgenommen) in den Baendern.
# Lage der Fundstellen aus plots/led_search_areas.plot.pdf (pdftotext -bbox: LED-Nummern + Achsenbeschriftung).
import os, re, subprocess, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
sys.path.insert(0, os.environ.get("LEDSA_EXPORT", "<LEDSA_0.13.0>"))   # LEDSA v0.13.0 (tools/env.sh)
from ledsa.data_extraction.farfield_background import build_farfield_geometry
pd.set_option("display.width", 250)
WRE = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>')


def words(pdf):
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "w.html"
        subprocess.run(["pdftotext", "-bbox", str(pdf), str(out)], check=True)
        t = out.read_text(encoding="utf-8", errors="replace")
    w = pd.DataFrame([(float(a), float(b), float(c), float(d), s) for a, b, c, d, s in WRE.findall(t)],
                     columns=["x0", "y0", "x1", "y1", "s"])
    w["h"] = w.y1 - w.y0
    w["xc"], w["yc"] = (w.x0 + w.x1) / 2, (w.y0 + w.y1) / 2
    return w


def found_points(work):
    w = words(work / "plots" / "led_search_areas.plot.pdf")
    big = w[w.h > 4 * w.h.min()]
    num = big[big.s.str.fullmatch(r"\d+")].copy()
    num["v"] = num.s.astype(float)
    led = w[(w.h < 2 * w.h.min()) & w.s.str.fullmatch(r"\d+")]
    # Achsenbeschriftung: y-Ticks links (gleiches x), x-Ticks unten (gleiches y)
    xl = num.x1.min()
    yt = num[(num.x1 - xl).abs() < 15]
    rest = num[~num.index.isin(yt.index)]
    # x-Achse: Zeile (gleiches y0) mit >= 2 verschiedenen, mit x streng steigenden Werten; die meisten, dann die unterste
    # (Farbskala "10^3"/"2x10^3" hat gleiche Werte "10" und faellt heraus)
    cand = []
    for _, grp in rest.groupby(rest.y0.round(0)):
        q = grp.sort_values("xc")
        if q.v.nunique() >= 2 and (np.diff(q.v.to_numpy()) > 0).all():
            cand.append((len(q), q.y0.mean(), q))
    xt = max(cand, key=lambda c: (c[0], c[1]))[2]
    ay = np.polyfit(yt.yc, yt.v, 1)
    ax = np.polyfit(xt.xc, xt.v, 1)
    # Beschriftung sitzt versetzt zur LED; Versatz aus den Suchbereichen (naechste Nachbarn, Median)
    pts = np.column_stack([np.polyval(ay, led.yc), np.polyval(ax, led.x0)])        # (Zeile, Spalte)
    return pts, (ax, ay, len(xt), len(yt))


def analyse(run, cam_dir):
    work = L / "runs" / run / cam_dir
    cfg = (work / "config.ini").read_text(encoding="utf-8")
    rad = int(re.search(r"search_area_radius = (\d+)", cfg).group(1))
    sa = np.loadtxt(work / "analysis" / "led_search_areas.csv", delimiter=",", comments="#").astype(int)
    arrays = [np.loadtxt(f, dtype=int) for f in sorted((work / "analysis").glob("led_array_indices_*.csv"))]
    pts, info = found_points(work)
    from scipy.spatial import cKDTree
    t_sa = cKDTree(sa[:, 1:3].astype(float))
    d, j = t_sa.query(pts)
    near = d < 60
    off = np.median(pts[near] - sa[j[near], 1:3], axis=0)
    pts = pts - off
    d, j = t_sa.query(pts)
    own = d < max(rad, 6)
    foreign = pts[~own]
    geo = build_farfield_geometry(sa, arrays, (20000, 20000), rad, (150, 300))
    rows = []
    t_f = cKDTree(foreign) if len(foreign) else None
    for a, ids in enumerate(arrays):
        for i in ids:
            p = geo.pixels[i]
            if p is None:
                continue
            rec = dict(arr=a, led=i)
            for k in (0, 1):
                r_, c_ = p[k]
                rec[f"n{k}"] = len(r_)
                if t_f is not None and len(r_):
                    # Fremd-LED im Band, wenn ihr Bild (Radius R) Bandpixel trifft
                    dd, _ = t_f.query(np.column_stack([r_, c_]))
                    rec[f"f{k}"] = int((dd <= rad).sum())
                else:
                    rec[f"f{k}"] = 0
            rows.append(rec)
    g = pd.DataFrame(rows)
    return g, len(pts), int(own.sum()), len(foreign), off, info


res = []
for run_dir in sorted((L / "runs").iterdir()):
    for cd in sorted(run_dir.iterdir()):
        if not (cd / "analysis" / "led_search_areas.csv").exists():
            continue
        try:
            g, n_all, n_own, n_f, off, info = analyse(run_dir.name, cd.name)
        except Exception as e:
            print(run_dir.name, cd.name, "FEHLER", e, flush=True)
            continue
        for a, d in g.groupby("arr"):
            nmin = d[["n0", "n1"]].min(axis=1)
            fb = (d.f0 > 0) & (d.f1 > 0)
            f1s = (d.f0 > 0) | (d.f1 > 0)
            res.append(dict(run=run_dir.name, cam=cd.name, arr=a, n_led=len(d), fund=n_all, eigen=n_own, fremd=n_f,
                            ticks=f"{info[2]}/{info[3]}", off=f"{off[0]:.0f}/{off[1]:.0f}",
                            n_min_med=int(nmin.median()), n_min_min=int(nmin.min()), leds_duenn_lt400=int((nmin < 400).sum()), leds_duenn_1_399=int(((nmin > 0) & (nmin < 400)).sum()),
                            leds_fremd_eine_seite=int(f1s.sum()), leds_fremd_beide=int(fb.sum()),
                            fremdpix_max=int(d[["f0", "f1"]].max(axis=1).max())))
        print(res[-1], flush=True)
r = pd.DataFrame(res)
r.to_csv(Path(sys.argv[1]) / "fremd_im_band.csv", index=False)
print(r.to_string(index=False))
