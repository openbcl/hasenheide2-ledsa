#!/bin/bash
# Vollstaendige Raum-Kette fuer ein Kamera-Paar (F2-Paar oder Kasten-Stapel F2K), nach prep_cam.sh beider Kameras:
# run_pair (Inversion farbg_sum_col_val + sum_col_val in einem Lauf, Uhr, Profile) -> Gueltigkeitsmarkierung -> Profile
# mit Maske. Aufruf: pair_chain.sh <Lauf> <Raum> <Ordner unten> <Ordner oben>
# Bis 2026-11 (frueherer LEDSA-Stand): danach sidebg-Spalte ins HDF (extend) und eigene sidebg-/bgsub-Inversion.
set -o pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
RUN=$1; ROOM=$2; LO=$3; UP=$4
echo "===== Paar $RUN $ROOM $(date +%H:%M)"
bash "$TOOLS/run_pair.sh" "$RUN" "$ROOM" "$LO" "$UP" 2>&1 | grep -v Warn || { echo "FEHLER run_pair"; exit 1; }
cd "$L"
PYTHONPATH= "$VENV" ledsa_h2_saturation.py flag "$RUN" "$ROOM" 2>&1 | grep -E "Schwelle 3 |\[ok\]" || echo "FEHLER flag"
PYTHONPATH= "$VENV" ledsa_h2_profiles.py "$RUN" "$ROOM" | tail -1
echo "FERTIG Paar $RUN $ROOM $(date +%H:%M)"
