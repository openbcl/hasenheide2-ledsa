# -*- coding: utf-8 -*-
r"""Sortierung der H2-LEDSA-Rohbilder im Bildarchiv nach H1-Vorbild (Plan, Ausfuehrung, Pruefung, Rueckgaengig).

Ablage vorher: <alter Kampagnenordner>\<JJ-MM-TT>\<Kamera>\<V-Ordner> (+ Kalibrierung, lose Aufbaubilder, Kartenreste)
und Videos\<Lauf>. Ablage nachher (Festlegung 2026-10-13):
  1_Measurements\<Lauf>\3_LEDSA\<JJ-MM-TT>_V<n>_<Kamera>_<PosID>\   (Laufserien, Dateien unveraendert)
  1_Measurements\<Lauf>\5_Photo_Video\                              (DJI-Videos)
  _Setup\<JJ-MM-TT>\<Kamera>\                                       (Kalibrierungs- und Aufbaubilder)
Grundsaetze: nur GANZE Ordner werden umbenannt (os.rename, serverseitig auf demselben Share, keine Kopie); Dateien
werden nie einzeln bewegt, nie zusammengelegt (B1 beginnt je Lauf wieder bei DSC_0001), nie ueberschrieben; geloescht
werden nur Ordner, die beim Ausfuehren LEER sind. Lauf/Position je Ordner aus setup/ledsa_camera_assignment.csv
(Chronik + Resektion), Inventar = inventory/files.csv.gz.

Aufruf:
  python ledsa_sort.py             Probelauf: Plan erstellen und pruefen -> setup/ledsa_sort_plan.csv (nichts im Bildarchiv)
  python ledsa_sort.py --execute   Plan erneut erstellen, mit der gespeicherten Datei vergleichen, dann ausfuehren;
                                   jeder Schritt -> setup/ledsa_sort_log.csv; Abbruch beim ersten Fehler
  python ledsa_sort.py --verify    neue Ablage gegen Plan/Inventar pruefen (Dateizahl, Namen, Groessen)
  python ledsa_sort.py --undo      Schritte aus dem Log in umgekehrter Reihenfolge zuruecknehmen
"""
import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
# Umgebungsvariablen nur fuer den Trockentest an einer lokalen Nachbildung (Standard = echte Ablage)
ROOT = Path(os.environ.get("LEDSA_SORT_ROOT", r"<H2_CAMPAIGN_ROOT>"))
INV = Path(os.environ.get("LEDSA_SORT_INV", HERE / "inventory" / "files.csv.gz"))
ASSIGN = HERE / "setup" / "ledsa_camera_assignment.csv"
OUTDIR = Path(os.environ.get("LEDSA_SORT_OUT", HERE / "setup"))
PLAN = OUTDIR / "ledsa_sort_plan.csv"
LOG = OUTDIR / "ledsa_sort_log.csv"
DAY_RE = re.compile(r"^\d\d-\d\d-\d\d$")
MAX_PATH = int(os.environ.get("LEDSA_SORT_MAXPATH", 240))   # Reserve zur Windows-Grenze 260 (Test: hoeher)
NOTES = {r"26-08-12\J1\100EOSR7": "Aufbaubilder 12.08. (vor V2) und 13.08. (vor V1), als Ganzes nach _Setup\\26-08-12",
         r"26-08-13\B3\V1": "leer: B3 hat bei nhep_220_600_R2 nicht aufgenommen",
         r"26-08-13\B4\118ND610": "leer: Kartenordner-Rest", r"26-08-13\B4\119ND610": "leer: Kartenordner-Rest"}


def listing():
    """Alle Dateien und Ordner unter ROOT (relativ, mit Groesse); Ordner auch ohne Dateien."""
    files, dirs = [], []
    stack = [ROOT]
    while stack:                                   # os.scandir: Groesse kommt aus dem Verzeichnis-Listing (schnell)
        d = stack.pop()
        rel = os.path.relpath(d, ROOT)
        with os.scandir(d) as it:
            for e in it:
                if e.is_dir(follow_symlinks=False):
                    stack.append(e.path)
                    dirs.append(os.path.relpath(e.path, ROOT))
                else:
                    files.append((rel, e.name, e.stat(follow_symlinks=False).st_size))
    return pd.DataFrame(files, columns=["folder", "name", "size"]), sorted(dirs)


def build_plan(files, dirs):
    a = pd.read_csv(ASSIGN, comment="#")
    a["folder"] = a.folder.str.replace("/", "\\", regex=False)
    by_folder = a.set_index("folder")
    steps, checks = [], []

    def add(kind, action, src, dst="", note=""):
        sel = files[(files.folder == src) | files.folder.str.startswith(src + "\\")] if action == "move" else files.iloc[:0]
        steps.append(dict(step=len(steps) + 1, kind=kind, action=action, src=src, dst=dst,
                          n_files=len(sel), bytes=int(sel["size"].sum()), note=note or NOTES.get(src, "")))

    add("struktur", "mkdir", "", "1_Measurements")
    add("struktur", "mkdir", "", "_Setup")
    runs_with_video = sorted(d.split("\\")[1] for d in dirs if d.startswith("Videos\\") and d.count("\\") == 1)
    for run in sorted(set(a.run) | set(runs_with_video)):
        add("struktur", "mkdir", "", f"1_Measurements\\{run}")
        if run in set(a.run):
            add("struktur", "mkdir", "", f"1_Measurements\\{run}\\3_LEDSA")
    # 1) Laufserien
    for folder, r in by_folder.sort_index().iterrows():
        day, cam, sub = folder.split("\\")
        v = re.search(r"V\d", sub).group()
        add("lauf", "move", folder, f"1_Measurements\\{r.run}\\3_LEDSA\\{day}_{v}_{cam}_{r.position_id}",
            note=f"{r.run} {cam} {r.position_id}")
    # 2) Videos je Lauf
    for run in runs_with_video:
        add("video", "move", f"Videos\\{run}", f"1_Measurements\\{run}\\5_Photo_Video")
    # 3) was in den Kameraordnern danach uebrig ist: leere Unterordner loeschen, Rest (Aufbau) als Ganzes nach _Setup
    moved = set(by_folder.index)
    setup_days = set()
    for day in sorted(d for d in dirs if DAY_RE.match(d)):
        for cam in sorted(d.split("\\")[1] for d in dirs if d.startswith(day + "\\") and d.count("\\") == 1):
            cdir = f"{day}\\{cam}"
            rest_sub = [d for d in dirs if d.startswith(cdir + "\\") and d.count("\\") == 2 and d not in moved]
            loose = files[files.folder == cdir]
            for sd in rest_sub:
                if not ((files.folder == sd) | files.folder.str.startswith(sd + "\\")).any():
                    add("leer", "rmdir", sd)
            keep = [sd for sd in rest_sub if ((files.folder == sd) | files.folder.str.startswith(sd + "\\")).any()]
            if keep or len(loose):
                if day not in setup_days:
                    add("struktur", "mkdir", "", f"_Setup\\{day}"); setup_days.add(day)
                what = ", ".join([s.split("\\")[-1] for s in keep] + ([f"{len(loose)} lose Bilder"] if len(loose) else []))
                add("aufbau", "move", cdir, f"_Setup\\{day}\\{cam}", note=what)
            else:
                add("leer", "rmdir", cdir)
        add("leer", "rmdir", day)
    if runs_with_video:
        add("leer", "rmdir", "Videos")
    plan = pd.DataFrame(steps)

    # ---------------- Pruefungen
    inv = pd.read_csv(INV)
    inv = inv[inv.name.str.upper().str.endswith(("CR3", "NEF", "MP4"))]
    m = files.merge(inv, on=["folder", "name"], how="outer", suffixes=("", "_inv"), indicator=True)
    checks.append(("Live-Ablage = Inventar (Ordner, Namen)", (m._merge == "both").all(),
                   f"{(m._merge != 'both').sum()} Abweichungen"))
    checks.append(("Groessen = Inventar", (m["size"] == m["size_inv"]).all(), ""))
    cov = pd.Series(0, index=files.index)
    for s in plan[plan.action == "move"].itertuples():
        hit = (files.folder == s.src) | files.folder.str.startswith(s.src + "\\")
        if s.kind == "aufbau":                       # Kameraordner: nur was nach den Laufserien noch drin ist
            hit &= ~files.folder.isin(moved)
        cov += hit.astype(int)
    checks.append(("jede Datei genau einmal bewegt", (cov == 1).all(),
                   f"0x: {(cov == 0).sum()}, >1x: {(cov > 1).sum()}"))
    for s in plan[plan.kind == "aufbau"].itertuples():   # n_files der Aufbau-Schritte auf den Rest korrigieren
        sel = files[((files.folder == s.src) | files.folder.str.startswith(s.src + "\\")) & ~files.folder.isin(moved)]
        plan.loc[plan.step == s.step, ["n_files", "bytes"]] = [len(sel), int(sel["size"].sum())]
    dsts = plan.loc[plan.dst != "", "dst"]
    checks.append(("Ziele eindeutig", dsts.is_unique, ""))
    exist = [d for d in dsts if (ROOT / d).exists()]
    checks.append(("kein Ziel existiert schon", not exist, ", ".join(exist[:5])))
    longest_all = 0
    for r in plan[plan.action == "move"].itertuples():
        sub = files[(files.folder == r.src) | files.folder.str.startswith(r.src + "\\")]
        for f in sub.itertuples():
            longest_all = max(longest_all, len(str(ROOT / r.dst / f.folder[len(r.src):].lstrip("\\") / f.name)))
    checks.append((f"Pfadlaenge <= {MAX_PATH}", longest_all <= MAX_PATH, f"max {longest_all}"))
    runs_dirs = plan[plan.kind == "lauf"]
    checks.append(("63 Laufserien", len(runs_dirs) == 63, f"{len(runs_dirs)}"))
    checks.append(("alle V-Ordner zugeordnet",
                   not [d for d in dirs if d.count("\\") == 2 and re.search(r"\\V\d$|_V\d$", d) and d not in moved
                        and ((files.folder == d) | files.folder.str.startswith(d + "\\")).any()], ""))
    return plan, checks


def write_plan(plan):
    with open(PLAN, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# Sortierplan LEDSA-Rohbilder, erzeugt von ledsa_sort.py; Basis {ROOT}\n")
        plan.to_csv(fh, index=False, lineterminator="\n")


def execute(plan):
    saved = pd.read_csv(PLAN, comment="#", keep_default_na=False)
    cur = plan.astype(str).reset_index(drop=True)
    if not saved.astype(str).reset_index(drop=True).equals(cur):
        sys.exit("Abbruch: Plan weicht von setup/ledsa_sort_plan.csv ab (Ablage veraendert?) -> erst Probelauf + Durchsicht")
    if LOG.exists():
        sys.exit(f"Abbruch: {LOG.name} existiert schon (fruehere Ausfuehrung?) -> erst klaeren/zuruecknehmen")
    with open(LOG, "w", encoding="utf-8", newline="\n") as log:
        log.write("time,step,action,src,dst,status\n")
        for s in plan.itertuples():
            src, dst = ROOT / s.src if s.src else None, ROOT / s.dst if s.dst else None
            try:
                if s.action == "mkdir":
                    if dst.exists():
                        raise FileExistsError(dst)
                    dst.mkdir()
                elif s.action == "move":
                    if dst.exists():
                        raise FileExistsError(dst)
                    os.rename(src, dst)
                elif s.action == "rmdir":
                    if any(src.iterdir()):
                        raise OSError(f"nicht leer: {src}")
                    src.rmdir()
                status = "ok"
            except Exception as e:                     # noqa: BLE001
                status = f"FEHLER {e!r}"
            log.write(f"{datetime.now().isoformat(timespec='seconds')},{s.step},{s.action},\"{s.src}\",\"{s.dst}\",\"{status}\"\n")
            log.flush()
            print(f"{s.step:3d} {s.action:5s} {s.src} -> {s.dst}: {status}")
            if status != "ok":
                sys.exit("Abbruch beim ersten Fehler; bisherige Schritte im Log (--undo moeglich)")


def verify(plan):
    files, dirs = listing()
    inv = pd.read_csv(INV)
    inv = inv[inv.name.str.upper().str.endswith(("CR3", "NEF", "MP4"))]
    moved = plan[(plan.action == "move") & (plan.kind != "aufbau")].set_index("src").dst.to_dict()

    def new_folder(old):
        for src, dst in sorted(moved.items(), key=lambda kv: -len(kv[0])):
            if old == src or old.startswith(src + "\\"):
                return dst + old[len(src):]
        day, cam = old.split("\\")[:2]
        return f"_Setup\\{day}\\{cam}" + old[len(f"{day}\\{cam}"):]
    exp = inv.assign(folder=inv.folder.map(new_folder))
    m = files.merge(exp, on=["folder", "name"], how="outer", suffixes=("", "_inv"), indicator=True)
    ok = (m._merge == "both").all() and (m["size"] == m["size_inv"]).all()
    print(f"Dateien jetzt {len(files)}, erwartet {len(exp)}; fehlend {(m._merge == 'right_only').sum()}, "
          f"unerwartet {(m._merge == 'left_only').sum()}, Groesse abweichend {(m['size'] != m['size_inv']).sum()}")
    left = [d for d in dirs if DAY_RE.match(d.split("\\")[0]) or d.startswith("Videos")]
    print(f"alte Ordner uebrig: {len(left)} {left[:5]}")
    print("VERIFY OK" if ok and not left else "VERIFY FEHLER")
    return ok and not left


def undo():
    log = pd.read_csv(LOG, keep_default_na=False)
    for s in log[log.status == "ok"].iloc[::-1].itertuples():
        src, dst = ROOT / s.src if s.src else None, ROOT / s.dst if s.dst else None
        try:
            if s.action == "move":
                if src.exists():
                    raise FileExistsError(src)
                os.rename(dst, src)
            elif s.action == "mkdir":
                dst.rmdir()                         # scheitert, falls nicht leer -> Abbruch
            elif s.action == "rmdir":
                src.mkdir()
        except Exception as e:                     # noqa: BLE001
            sys.exit(f"Rueckgaengig abgebrochen bei Schritt {s.step} ({s.action} {s.src} {s.dst}): {e!r}")
        print(f"zurueck: {s.step} {s.action} {s.src} {s.dst}")
    done = LOG.with_name(f"ledsa_sort_log_zurueckgenommen_{datetime.now():%Y%m%d_%H%M%S}.csv")
    LOG.rename(done)
    print(f"[ok] alles zurueckgenommen, Log -> {done.name}")


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--execute", action="store_true"); g.add_argument("--verify", action="store_true")
    g.add_argument("--undo", action="store_true")
    a = ap.parse_args()
    if a.undo:
        undo(); return
    if a.verify:
        verify(pd.read_csv(PLAN, comment="#", keep_default_na=False)); return
    files, dirs = listing()
    plan, checks = build_plan(files, dirs)
    print(f"Ablage: {len(files)} Dateien, {files['size'].sum() / 1e9:.1f} GB, {len(dirs)} Ordner")
    allok = True
    for name, ok, info in checks:
        allok &= bool(ok)
        print(f"  [{'ok' if ok else 'FEHLER'}] {name} {info}")
    print(plan.groupby(["kind", "action"]).agg(schritte=("step", "size"), dateien=("n_files", "sum")).to_string())
    if not allok:
        sys.exit("Pruefungen nicht bestanden -> kein Plan geschrieben")
    if a.execute:
        execute(plan)
        verify(plan)
    else:
        write_plan(plan)
        print(f"[ok] Probelauf, nichts veraendert -> {PLAN} ({len(plan)} Schritte)")


if __name__ == "__main__":
    main()
