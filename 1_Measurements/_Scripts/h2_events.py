# -*- coding: utf-8 -*-
"""Lüftungszeit aus dem Kopf der processed-CSV (Start_ventilation = "Fenster F3 auf", hh:mm:ss) relativ zur Zündung
(Start_time, volle Minute). Auszug aus der H2-Auswertung (_vent_seconds, unverändert); ledsa_h2_fouling
braucht aus den processed-CSVs nur die Lüftungszeit."""
import re

import numpy as np


def vent_s(path):
    """Lüftung in s nach der Zündung (NaN ohne Eintrag)."""
    v_txt = t0_txt = None
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if not line.startswith("#") and not line.startswith("\ufeff#"):
                break
            m = re.search(r"Start_ventilation:\s*([\d.:]+)", line)
            if m:
                v_txt = m.group(1)
            m = re.search(r"Start_time:\s*([\d:]+)", line)
            if m:
                t0_txt = m.group(1)
    return _vent_seconds(v_txt, t0_txt)


def _vent_seconds(v_txt, t0_txt):
    """H1-Kopf: Sekunden; H2-Kopf: Uhrzeit hh:mm[:ss] ('Fenster F3 auf') -> Differenz zur
    Startzeit hh:mm (Zuendung auf der vollen Minute)."""
    if v_txt is None:
        return np.nan
    if ":" not in v_txt:
        return float(v_txt)
    if t0_txt is None:
        return np.nan
    v = [float(x) for x in v_txt.split(":")] + [0.0]; t0 = [float(x) for x in t0_txt.split(":")] + [0.0]
    return (v[0] * 3600 + v[1] * 60 + v[2]) - (t0[0] * 3600 + t0[1] * 60 + t0[2])
