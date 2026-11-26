#!/bin/bash
# Vollstaendige Kette fuer einen Einzelkamera-Raum (F1U/F3U), nach prep_cam.sh:
# run_single (Inversion farbg_sum_col_val + sum_col_val, Uhr, Profile) -> Gueltigkeitsmarkierung -> Profile mit Maske.
# Aufruf: single_chain.sh <Lauf> <Raum> <Ordner>   (z. B. H2_nhep_220_600_R2 F1 F1U_B4)
# Bis 2026-11 (frueherer LEDSA-Stand): danach sidebg-Spalte ins HDF (extend) und eigene sidebg-/bgsub-Inversion.
set -o pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
RUN=$1; ROOM=$2; D=$3
echo "===== Einzelkamera $RUN $ROOM $D $(date +%H:%M)"
bash "$TOOLS/run_single.sh" "$RUN" "$ROOM" "$D" || { echo "FEHLER run_single"; exit 1; }
cd "$L"
PYTHONPATH= "$VENV" ledsa_h2_saturation.py flag "$RUN" "$ROOM" 2>&1 | grep -E "Schwelle 3 |\[ok\]" || echo "FEHLER flag"
PYTHONPATH= "$VENV" ledsa_h2_profiles.py "$RUN" "$ROOM" | tail -1
echo "FERTIG Einzelkamera $RUN $ROOM $(date +%H:%M)"
