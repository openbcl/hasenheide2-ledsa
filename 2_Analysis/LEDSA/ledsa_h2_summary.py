# -*- coding: utf-8 -*-
r"""Gesamtuebersicht LEDSA gegen LEM ueber alle ausgewerteten Laeufe und Raeume (Stapel F2 = LED 2.1 gruen, F2K =
Kasten-Kameras LED 2.2 rot).

Liest runs/<Lauf>/plots_h2/ledsa_vs_lem_<Raum>.csv (ledsa_h2_profiles.compare_table: Spitze, Plateau 1200 s bis min(1900 s, Lueftung), mit
Saettigungsmaske je Referenzgroesse) und, wo vorhanden, ledsa_vs_lem_fouling_<Raum>_farbg.csv (ledsa_h2_fouling.py:
Plateau mit konstant abgezogenem LEM-Belag R_lo/R_hi, Abklingfenster). Keine eigene Rechnung, nur Zusammenfuehrung.
-> inventory/ledsa_summary.csv (alle Zeilen) und Konsolen-Uebersicht: je Lauf/Raum die maßgebliche Quelle (gestapelt;
   F2K b30_220_300_R2: untere Kamera, weil die obere bei Z+553 s endet), Mittel ueber die LED-Arrays.
Aufruf (hh2-venv): python ledsa_h2_summary.py
"""
import os
import re
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
RUNS = Path(os.environ.get("H2_LEDSA_RUNS", HERE / "runs"))
KEY = ["run", "room", "source", "led_array", "z_lem_m"]
SOURCE_OVERRIDE = {("H2_b30_220_300_R2", "F2K"): "F2LL_B2",      # obere Kamera endet bei Z+553 s
                   ("H2_nhep_220_600_R1", "F2K"): "F2LL_B2"}     # obere Kamera ohne Bilder 1051-2020 s


def load():
    cmp, fou = [], []
    for f in sorted(RUNS.glob("*/plots_h2/ledsa_vs_lem_*.csv")):
        m = re.fullmatch(r"ledsa_vs_lem_(F1|F2K?|F3)\.csv", f.name)
        n = re.fullmatch(r"ledsa_vs_lem_fouling_(F1|F2K?|F3)_farbg\.csv", f.name)
        run = f.parents[1].name
        if m:
            d = pd.read_csv(f, comment="#")
            cmp.append(d.assign(run=run, room=m.group(1)))
        elif n:
            d = pd.read_csv(f)
            fou.append(d.assign(room=n.group(1), reference_property="farbg_sum_col_val"))
    c = pd.concat(cmp, ignore_index=True)
    c["z_lem_m"] = c.z_lem_m.round(1)
    fo = pd.concat(fou, ignore_index=True)
    fo["z_lem_m"] = fo.z_lem_m.round(1)
    keep = ["ratio_plateau_const_lo", "ratio_plateau_const_hi", "ratio_decay_raw", "ratio_decay_const_lo",
            "diff_decay_raw", "R_lo", "R_hi"]
    return c.merge(fo[KEY + ["reference_property"] + keep], on=KEY + ["reference_property"], how="left")


def main():
    d = load()
    out = HERE / "inventory" / "ledsa_summary.csv"
    with open(out, "w", encoding="utf-8", newline="") as fh:
        fh.write("# LEDSA/LEM-Gesamtuebersicht (ledsa_h2_summary.py): Zusammenfuehrung von ledsa_vs_lem_<Raum>.csv und "
                 "ledsa_vs_lem_fouling_<Raum>_farbg.csv; Verhaeltnisse LEDSA/LEM, Plateau 1200 s bis min(1900 s, Lueftung)\n")
        d.to_csv(fh, index=False, float_format="%.4f")
    sel = []
    for (run, room), g in d.groupby(["run", "room"]):
        src = SOURCE_OVERRIDE.get((run, room), f"stacked_{room}")
        if src not in set(g.source) and g.source.nunique() == 1:     # Einzelkamera-Raum (F1U, F3U)
            src = g.source.iloc[0]
        sel.append(g[g.source == src])
    s = pd.concat(sel)
    piv = (s.groupby(["run", "room", "source", "reference_property", "z_lem_m"])
            [["ratio_peak", "ratio_plateau", "ratio_plateau_const_lo"]].mean().round(2)
            .unstack("z_lem_m"))
    pd.set_option("display.width", 250)
    print(piv.to_string())
    print(f"[ok] {out}")


if __name__ == "__main__":
    main()
