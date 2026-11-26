# -*- coding: utf-8 -*-
r"""Pfade der H2-LEDSA-Rohbilder im Bildarchiv nach der Sortierung vom 2026-10-13 (ledsa_sort.py).

Das Inventar (inventory/files.csv.gz, series_summary.csv) und die Skripte fuehren Ordner weiterhin unter dem
URSPRUENGLICHEN Schluessel <JJ-MM-TT>\<Kamera>\<V-Ordner> (bzw. Videos\<Lauf>); dieses Modul bildet ihn ueber den
ausgefuehrten Plan (setup/ledsa_sort_plan.csv) auf die neue Ablage ab und zurueck:
    w_path(r"26-08-12\B1\260812_V4\DSC_0001.CR3")
      -> <H2_CAMPAIGN_ROOT>\1_Measurements\H2_b30_220_600_R1\3_LEDSA\26-08-12_V4_B1_F2L\DSC_0001.CR3
    old_key(r"1_Measurements\H2_b30_220_600_R1\3_LEDSA\26-08-12_V4_B1_F2L") -> r"26-08-12\B1\260812_V4"
"""
import os
from functools import lru_cache
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
# Bildarchiv: Ordner, dessen Unterordner 1_Measurements/<Lauf>/3_LEDSA/<Serie>/ die Rohbilder enthaelt
ROOT = Path(os.environ.get("H2_CAMPAIGN_ROOT", "<H2_CAMPAIGN_ROOT>"))
PLAN = HERE / "setup" / "ledsa_sort_plan.csv"


@lru_cache(maxsize=1)
def _moves():
    p = pd.read_csv(PLAN, comment="#", keep_default_na=False)
    m = p[p.action == "move"][["src", "dst"]].itertuples(index=False)
    return sorted(((s, d) for s, d in m), key=lambda sd: -len(sd[0]))      # laengster Praefix zuerst


def _map(rel, pairs):
    rel = str(rel).replace("/", "\\").strip("\\")
    for a, b in pairs:
        if rel == a or rel.startswith(a + "\\"):
            return b + rel[len(a):]
    raise KeyError(f"kein Eintrag im Sortierplan fuer {rel!r}")


def new_rel(old_rel):
    """Alter Schluessel (Ordner oder Datei, relativ zu ROOT) -> neuer relativer Pfad."""
    return _map(old_rel, _moves())


def w_path(old_rel):
    """Alter Schluessel -> absoluter Pfad in der neuen Ablage im Bildarchiv."""
    return ROOT / new_rel(old_rel)


def old_key(new_rel_path):
    """Neuer relativer Pfad -> alter Schluessel (fuer Inventar-Scans in der neuen Ablage)."""
    return _map(new_rel_path, sorted(((d, s) for s, d in _moves()), key=lambda ds: -len(ds[0])))
