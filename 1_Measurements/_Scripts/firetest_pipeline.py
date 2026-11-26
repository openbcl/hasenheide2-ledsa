# -*- coding: utf-8 -*-
"""Auszug aus der H2-Messpipeline (firetest_pipeline.py): nur die Teile, die die LEDSA-Skripte nutzen
(Darstellungshilfen, Metadaten).
Die volle Pipeline (Rohdaten -> processed-CSV) gehört nicht zu diesem Repo; der Code unten ist unverändert übernommen."""
import json

import numpy as np
import pandas as pd


PLOT_MASK_K = 5.0   # 1/m: darueber = Geraete-Abschalt-/Dropout-Spike (T->0 => k~14, SICK ~7);
#                     real max ~3.4 (b30/600) -> fuers PLOTTEN maskieren (langer Nachlauf zeigt Spikes)


def mask_spikes(y, thr=PLOT_MASK_K, win=25):
    """Fuer die DARSTELLUNG entstoeren (aendert keine gespeicherten Daten):
      1) schmale Reconnect-/Dropout-Spikes (1-2 Samples, jeder Hoehe) via zentriertem
         Rolling-Median glaetten -> die vielen duennen Vertikalen im langen Nachlauf weg;
      2) sustained Abschalt-Extremwerte (|k|>thr, T->0 => k~14, SICK ~7) auf nan setzen.
    win s laesst den (breiten) Brand-Peak praktisch unveraendert."""
    s = pd.Series(np.asarray(y, dtype=float)).rolling(win, center=True, min_periods=1).median()
    a = s.to_numpy().copy()
    a[np.abs(a) > thr] = np.nan
    return a


def load_metadata(metadata_file):
    def parse_cfg(val):
        try:
            return json.loads(str(val).replace('none', 'null'))
        except Exception:
            return {}
    meta_df = pd.read_csv(metadata_file, sep=';', encoding='utf-8')
    meta_df["Start_abs"] = pd.to_datetime(meta_df["Date"] + " " + meta_df["Start_time"],
                                          format="%Y-%m-%d %H:%M:%S", errors="coerce")
    return {row["ID"]: {**row, "Sensor_Config": parse_cfg(row.get("Sensor_Config", "{}"))}
            for _, row in meta_df.iterrows()}
