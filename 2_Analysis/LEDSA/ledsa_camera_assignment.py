# -*- coding: utf-8 -*-
r"""Zuordnung LEDSA-Kamera -> Position je Lauf (H2).

Quelle: Chronik im Labbook (`0_LabbookHasenheide2/Chronik.one`, Stand 2026-10-12; je Versuch Tabelle „LEDSA
Einstellungen“ mit Kamera-ID und PosID), geprueft gegen die Bildgeometrie der Laufbilder (Sichtung 2026-10-12:
LED 1 in F1 einzeln gruen, LED 2.2 als einzige mit Blau, LED 3 in F3 Rot+Gruen rechts vom Fenster). Positionen und
Koordinaten: setup/ledsa_camera_positions.csv.

PosID-Schreibweisen in der Chronik: die Eintraege vom 10./11.08. nutzen L/U (lower/upper, wie die Positionstabelle;
Kaesten AquL/AquU), die spaeteren O/U (oben/unten). Umrechnung: F2U(unten) = F2L, F2O = F2U, F1O = F1U, F3O = F3U,
AquU(unten) = F2LL, AquO = F2LU. Beleg: der Eintrag uvcb_160_075_R1 steht in beiden Schreibweisen in der Datei
(B1 = F2L / F2U(unten), B4 = F2U / F2O) und beschreibt dieselbe Anordnung; die Bilder von B1/B4 bestaetigen das Paar.
Die Chronik-Datei enthaelt mehrere Seitenrevisionen (ausgelesen als Textfragmente, kein vollstaendiger OneNote-Parser).
Eindeutig: B1, B4, J1, J2. Bei B2/B3 widersprechen sich die Revisionen scheinbar — tatsaechlich haben die beiden
Kaesten-Kameras am 13.08. getauscht: 10./11.08. (L/U) B2 = AquL, B3 = AquU, am 13.08. (O/U) B2 = AquO, B3 = AquU.
Unabhaengig bestaetigt per Resektion (ledsa_resection_check.py): die Ansicht mit z = 1,83 m (F2LU) gehoert B3 am
10.-12.08. und B2 am 13.08. (V3; V1 = nhep_220_600_R2 zeigt dieselbe Ansicht wie V3), die andere ist per Ausschluss
F2LL. Ebenso per Resektion: B1 = F2L (z 0,98-1,07 m), J1 (ab 11.08.) = F2U (z 2,02-2,09 m).
B4 wechselt die Raeume: 10.08. F2U, 11.08. F3U, 12.08. und nhep_220_600_R2 F1U (Bild: nur LED 1), b30_220_300_R3 und
b30_220_600_R2 F3U. Dadurch hat F1 am 13.08. V2/V3 und F3 am 12.08. sowie bei nhep_220_600_R2 keine Kamera.

Ausgabe: setup/ledsa_camera_assignment.csv. Aufruf: python ledsa_camera_assignment.py
"""
from pathlib import Path

import pandas as pd

from ledsa_paths import new_rel        # Ordner in der seit 2026-10-13 sortierten Ablage im Bildarchiv

HERE = Path(__file__).resolve().parent
INV = HERE / "inventory" / "series_summary.csv"
POS = HERE / "setup" / "ledsa_camera_positions.csv"
OUT = HERE / "setup" / "ledsa_camera_assignment.csv"

D10 = ("H2_uvcb_160_075_R1", "H2_uvcb_220_300_R1")
D11 = ("H2_uvcb_220_300_R2", "H2_b30_220_300_R1", "H2_nhep_220_300_R1")
D12 = ("H2_nhep_220_300_R2", "H2_b30_220_300_R2", "H2_nhep_220_600_R1", "H2_b30_220_600_R1", "H2_nhep_220_600_R2")
D13 = ("H2_b30_220_300_R3", "H2_b30_220_600_R2")
# Kamera -> [(Laeufe, Position, Bildbefund)]
CHRONIK = {
    "B1": [(D10 + D11 + D12 + D13, "F2L", "LED 2.1 + LED 2.2, Fenster F2")],
    "B2": [(D10 + D11 + D12[:-1], "F2LL", "Kasten, Ansicht A (per Ausschluss)"),
           (D12[-1:] + D13, "F2LU", "Kasten, Ansicht B (Resektion z 1,83 m)")],
    "B3": [(D10 + D11 + D12, "F2LU", "Kasten, Ansicht B (Resektion z 1,83-1,84 m)"),
           (D13, "F2LL", "Kasten, Ansicht A (per Ausschluss)")],
    "B4": [(D10, "F2U", "wie B1 (LED 2.1 + LED 2.2)"), (D11 + D13, "F3U", "LED 3 Rot+Gruen, Fenster links"),
           (D12, "F1U", "nur LED 1 (ein gruener Streifen)")],
    "J1": [(D10, "F3U", "Kueche F3, LED 3 rechts vom Fenster"), (D11 + D12 + D13, "F2U", "wie B1 (LED 2.1 + LED 2.2)")],
    "J2": [(D10 + D11, "F1U", "LED 1 einzeln gruen, Plakat, Fenster rechts")],
}


def main():
    s = pd.read_csv(INV)
    s = s[s.run.notna()]
    room = pd.read_csv(POS, comment="#").set_index("position_id").room
    rows = []
    for r in s.itertuples():
        hit = [(p, why) for runs, p, why in CHRONIK.get(r.cam, []) if r.run in runs]
        if len(hit) != 1:
            raise SystemExit(f"keine/mehrdeutige Zuordnung fuer {r.cam} {r.run}")
        pos, why = hit[0]
        old = f"{r.day}\\{r.cam}\\{r.sub}"
        rows.append(dict(run=r.run, day=r.day, cam=r.cam, folder=old.replace("\\", "/"),
                         folder_w=new_rel(old).replace("\\", "/"), position_id=pos,
                         room=room[pos], exposure=r.exposure, bildbefund=why))
    df = pd.DataFrame(rows).sort_values(["day", "run", "position_id"])
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("# Kamera -> Position je Lauf laut Chronik (Labbook), geprueft gegen die Laufbilder; erzeugt von "
                 "ledsa_camera_assignment.py (Umrechnung der PosID-Schreibweisen dort). B2/B3 tauschen am 13.08. "
                 "(Chronik + Resektion)\n")
        df.to_csv(fh, index=False, lineterminator="\n")
    tab = df.pivot_table(index="run", columns="position_id", values="cam", aggfunc="first")
    order = [r for r in dict.fromkeys(s.sort_values("first_exif").run)]
    print(tab.reindex(order)[["F1U", "F2L", "F2U", "F2LL", "F2LU", "F3U"]].fillna("-").to_string())
    print(f"[ok] {OUT.relative_to(HERE)} ({len(df)} Serien)")


if __name__ == "__main__":
    main()
