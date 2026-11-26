# -*- coding: utf-8 -*-
r"""Inventar der H2-LEDSA-Fotos (Sichtung 2026-10-10).

Quelle: <H2_CAMPAIGN_ROOT> (RAW: CR3/NEF), seit 2026-10-13 sortiert
(ledsa_sort.py); Ordner im Inventar weiter unter dem urspruenglichen Schluessel <26-08-TT>\<Kamera>\V<n>
(Abbildung alt <-> neu: ledsa_paths.py).
  --scan   liest die Ablage neu ein (Dateiliste aller Bilder + EXIF fuer jedes 20. sowie das letzte Bild;
           ~10 min ueber das Netz) -> inventory/files.csv.gz, inventory/exif.csv
  (ohne)   wertet die vorhandenen Inventardateien aus -> inventory/series_summary.csv + Konsole

Zeitbasis: Anfang/Ende aus EXIF (DateTimeOriginal + SubSec); die Dateizeit (mtime) wird nur fuer die
Aussetzer-Suche genutzt und nur dort, wo sie gegen EXIF konsistent ist (in einigen Ordnern = Kopierzeit).
Zaehlerueberlauf 9999 -> 0001 (3 Ordner) wird bei der Sortierung beruecksichtigt; B1 beginnt je Lauf bei
DSC_0001 -> Dateinamen sind ueber Laeufe nicht eindeutig, nie nach Namen ordnen.
Lauf-Zuordnung V<n> -> Lauf und Zuendung/Lueftung aus 1_Measurements/_Notes/Versuchsprotokolle.pdf.
Kamerauhren sind NICHT abgeglichen (B1 am 10.08./V1 ca. -1 h); Versatz spaeter per LEM-Kreuzkorrelation.
"""
import argparse
import csv
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
INV = HERE / "inventory"
from ledsa_paths import ROOT, old_key          # noqa: E402  (neue Ablage, alte Schluessel)
STEP = 20

# Kamera-Ordner -> Geraet (EXIF-Seriennummer; B1-B4 = H1-Kameras C1/C2/C3/N1)
CAMERAS = {
    "B1": ("Canon EOS R50", "253030005587", "C1"),
    "B2": ("Canon EOS M50", "103030012246", "C2"),
    "B3": ("Canon EOS M50", "703045005027", "C3"),
    "B4": ("NIKON D610", "", "N1"),
    "J1": ("Canon EOS R7", "433037000846", ""),
    "J2": ("Canon EOS R7", "463037002735", ""),
}
# (Tag, V) -> Lauf. Zuendung (Date + Start_time) und Lueftung (Start_ventilation = "Fenster F3 auf", aus den
# Roh-Ereignissen) kommen aus experiment_metadata.txt (Ortszeit), wie in der Messpipeline.
RUNS = {
    ("26-08-10", "V1"): "H2_uvcb_160_075_R1",
    ("26-08-10", "V2"): "H2_uvcb_220_300_R1",
    ("26-08-11", "V2"): "H2_uvcb_220_300_R2",
    ("26-08-11", "V3"): "H2_b30_220_300_R1",
    ("26-08-11", "V4"): "H2_nhep_220_300_R1",
    ("26-08-12", "V1"): "H2_nhep_220_300_R2",
    ("26-08-12", "V2"): "H2_b30_220_300_R2",
    ("26-08-12", "V3"): "H2_nhep_220_600_R1",
    ("26-08-12", "V4"): "H2_b30_220_600_R1",
    ("26-08-13", "V1"): "H2_nhep_220_600_R2",
    ("26-08-13", "V2"): "H2_b30_220_300_R3",
    ("26-08-13", "V3"): "H2_b30_220_600_R2",
}
METAFILE = HERE.parents[1] / "1_Measurements" / "experiment_metadata.txt"


def run_times(run):
    """(Zuendung, Lueftung) als datetime (Ortszeit) aus den Metadaten."""
    md = pd.read_csv(METAFILE, sep=";", encoding="utf-8").set_index("ID").loc[run]
    ign = pd.to_datetime(f"{md.Date} {md.Start_time}")
    ven = pd.to_datetime(f"{md.Date} {md.Start_ventilation}")
    return ign.to_pydatetime(), ven.to_pydatetime()


def scan():
    sys.path.insert(0, str(HERE))
    import rawexif
    INV.mkdir(exist_ok=True)
    t0 = time.time()
    rows_f, rows_e = [], []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames.sort()
        rel = os.path.relpath(dirpath, ROOT)
        if rel != ".":
            rel = old_key(rel)
        files = sorted(f for f in filenames if f.upper().endswith((".CR3", ".NEF", ".JPG", ".MP4")))
        if not files:
            continue
        ents = {e.name: e for e in os.scandir(dirpath)}
        for i, f in enumerate(files):
            st = ents[f].stat()
            rows_f.append([rel, f, st.st_size, f"{st.st_mtime:.3f}"])
            if f.upper().endswith((".CR3", ".NEF")) and (i % STEP == 0 or i == len(files) - 1):
                try:
                    x = rawexif.read(os.path.join(dirpath, f), 65536)
                except Exception as exc:
                    x = {"Model": f"ERR {exc}"}
                rows_e.append([rel, f, x.get("Model"), x.get("BodySerialNumber"), x.get("DateTimeOriginal"),
                               x.get("SubSecTimeOriginal"), x.get("OffsetTimeOriginal"), x.get("ExposureTime"),
                               x.get("FNumber"), x.get("ISO")])
        print(f"{time.time() - t0:7.0f} s  {rel}  {len(files)}", flush=True)
    pd.DataFrame(rows_f, columns=["folder", "name", "size", "mtime"]).to_csv(INV / "files.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    pd.DataFrame(rows_e, columns=["folder", "name", "Model", "Serial", "DTO", "SubSec", "Offset", "Exp", "FNum",
                                  "ISO"]).to_csv(INV / "exif.csv", index=False)


def _order_key(nums):
    """Zaehlerueberlauf 9999 -> 0001 innerhalb eines Ordners: kleine Nummern hinter die grossen sortieren."""
    nums = np.asarray(nums)
    if nums.max() > 9000 and nums.min() < 1000:
        return np.where(nums < 5000, nums + 10000, nums)
    return nums


def analyze():
    f = pd.read_csv(INV / "files.csv.gz")
    e = pd.read_csv(INV / "exif.csv")
    f = f[f.name.str.upper().str.endswith((".CR3", ".NEF"))].copy()
    f["num"] = f.name.str.extract(r"(\d+)\.\w+$")[0].astype(int)
    e["t_exif"] = pd.to_datetime(e.DTO, format="%Y:%m:%d %H:%M:%S", errors="coerce") + \
        pd.to_timedelta(pd.to_numeric(e.SubSec, errors="coerce").fillna(0) / 100, unit="s")
    m = f.merge(e[["folder", "name", "t_exif", "Exp", "FNum", "ISO"]], on=["folder", "name"], how="left")
    m["t_m"] = pd.to_datetime(m.mtime, unit="s", utc=True).dt.tz_convert("Europe/Berlin").dt.tz_localize(None)
    rows, gaps = [], []
    for folder, g in m.groupby("folder", sort=True):
        g = g.assign(k=_order_key(g.num.to_numpy())).sort_values("k").reset_index(drop=True)
        parts = Path(folder.replace("\\", "/")).parts
        day, cam = parts[0], parts[1] if len(parts) > 1 else ""
        sub = parts[2] if len(parts) > 2 else "(Wurzel)"
        V = sub[-2:] if sub[-2:-1] == "V" else None
        s = g.dropna(subset=["t_exif"])
        if s.empty:
            continue
        t0, t1 = s.t_exif.iloc[0], s.t_exif.iloc[-1]
        steps = np.diff(s.t_exif.to_numpy()).astype("timedelta64[ms]").astype(float) / 1000 / np.diff(s.index.to_numpy())
        interval = float(np.median(steps)) if len(steps) else np.nan
        # Ueberlauf-Ordner: erstes/letztes Bild sind evtl. keine EXIF-Stichproben (Stichprobe nach Namensfolge)
        # -> von der naechsten Stichprobe um die fehlenden Bilder x Intervall zurueck- bzw. hochrechnen
        n_before, n_after = int(s.index[0]), len(g) - 1 - int(s.index[-1])
        if np.isfinite(interval):
            t0 = t0 - pd.to_timedelta(n_before * interval, unit="s")
            t1 = t1 + pd.to_timedelta(n_after * interval, unit="s")
        dur = (t1 - t0).total_seconds()
        res = (s.t_exif - s.t_m).dt.total_seconds()
        mt_ok = bool((res.max() - res.min()) < 4)
        expo = sorted({f"1/{round(1 / x)} F{fn:g} ISO{int(i)}" for x, fn, i in zip(s.Exp, s.FNum, s.ISO) if x > 0})
        run = RUNS.get((day, V))
        rec = dict(day=day, cam=cam, sub=sub, run=run or "", n=len(g),
                   model=CAMERAS.get(cam, ("",))[0], h1_id=CAMERAS.get(cam, ("", "", ""))[2],
                   first_exif=t0, last_exif=t1, interval_s=round(interval, 1),
                   missing_est=int(round(dur / interval + 1 - len(g))) if interval > 0 else None,
                   mtime_ok=mt_ok, file_first=g.name.iloc[0], file_last=g.name.iloc[-1], exposure=" | ".join(expo))
        if run:
            ign, ven = run_times(run)
            rec.update(start_rel_ign_s=round((t0 - ign).total_seconds()), end_rel_ign_s=round((t1 - ign).total_seconds()),
                       end_rel_vent_s=round((t1 - ven).total_seconds()))
            if mt_ok:
                t = g.t_m + pd.to_timedelta(res.median(), unit="s")
                dt = t.diff().dt.total_seconds()
                for i in np.where(dt > 1.8 * interval)[0]:
                    gaps.append(dict(day=day, cam=cam, run=run, after=g.name[i - 1], gap_s=round(dt[i]),
                                     from_rel_ign_s=round((t[i - 1] - ign).total_seconds()),
                                     to_rel_ign_s=round((t[i] - ign).total_seconds())))
        rows.append(rec)
    r = pd.DataFrame(rows)
    r.to_csv(INV / "series_summary.csv", index=False)
    pd.DataFrame(gaps).to_csv(INV / "series_gaps.csv", index=False)
    pd.set_option("display.width", 250); pd.set_option("display.max_rows", 300); pd.set_option("display.max_columns", 30)
    show = r[r.run != ""].copy()
    for c in ("first_exif", "last_exif"):
        show[c] = show[c].dt.strftime("%H:%M:%S")
    print(show[["day", "cam", "run", "n", "first_exif", "last_exif", "interval_s", "missing_est", "start_rel_ign_s",
                "end_rel_ign_s", "end_rel_vent_s", "exposure"]].to_string(index=False))
    print(f"\n[ok] {INV / 'series_summary.csv'} + series_gaps.csv")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--scan", action="store_true", help="Ablage im Bildarchiv neu einlesen (~10 min)")
    a = ap.parse_args()
    if a.scan:
        scan()
    analyze()
