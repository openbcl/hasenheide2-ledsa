# -*- coding: utf-8 -*-
"""Auszug aus h2_meta.py der H2-Auswertung (single source der Sensor-QC): nur die LEM-Ausfälle, die die
LEDSA-Skripte maskieren (ledsa_h2_profiles.load_meas); die übrigen Festlegungen (H1-Anker, Konfigurationen)
gehören nicht zu diesem Repo. Der Block unten ist unverändert übernommen."""

# Sensorausfaelle: (Lauf, Spalte im Rohformat) -> erste ungueltige Zeit [s]
# (Erkennung: Sprung auf die Anschlagschiene k > 5 1/m fuer >= 60 s)
QC_INVALID_FROM = {
    ("H2_uvcb_220_300_R1", "Extinction LEM_1_F1_2.3 (1/m)"): 915.0,
    ("H2_nhep_220_300_R1", "Extinction LEM_1_F1_2.3 (1/m)"): 1069.0,
    # Pruefung 2026-10-10: LEM_2-Totalausfaelle nach dem Fenster der Spitzenwert-Auswertung (Sprung auf die Schiene 7-14 1/m bis Record-Ende;
    # Protokoll 12.08.: danach Diodenwechsel LEM 1 & 2) -> nur fuer Darstellung/Abklingen bis 3600 s relevant
    ("H2_uvcb_220_300_R1", "Extinction LEM_2_F2_1.5 (1/m)"): 1480.0,
    ("H2_nhep_220_600_R1", "Extinction LEM_2_F2_1.5 (1/m)"): 1354.0,
}
