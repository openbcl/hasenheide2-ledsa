#!/bin/bash
# Nach s3 beider Kameras: analysis-Konfiguration (Referenzbilder), -a je Kamera, Uhr-Kreuzkorrelation, -as, Profile.
# Aufruf: run_pair.sh <Lauf> <Raum> <Ordner unten> <Ordner oben>   (z. B. H2_b30_220_300_R2 F2 F2L_B1 F2U_J1)
# Ergibt die Uhrpruefung einen Versatz: CLOCK_OFFSET_S eintragen, ledsa_h2_config.py retime <Lauf> <Kamera>, neu laufen.
set -eo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
RUN=$1; ROOM=$2; LO=$3; UP=$4
ledsa_env > /dev/null
R="$RUNS/$RUN"
cd "$L" && "$PY" ledsa_h2_config.py analysis "$RUN" "$ROOM" | tail -1
for D in "$LO" "$UP"; do cd "$R/$D"; "$PY" -m ledsa -a > a_log.txt 2>&1 || { echo "FEHLER $D -a (a_log.txt)"; exit 1; }; echo "$D -a ok"; done
cd "$L" && PYTHONPATH= "$VENV" ledsa_h2_clock.py "$RUN" "$ROOM" | tail -3
cd "$R/stacked_$ROOM" && rm -f time_alignment_led_array_*.txt && "$PY" -m ledsa -as > as_log.txt 2>&1 \
  && grep -A2 "Alignment result" time_alignment_led_array_0.txt | tail -2
cd "$L" && PYTHONPATH= "$VENV" ledsa_h2_profiles.py "$RUN" "$ROOM" | tail -1
echo "FERTIG $RUN $ROOM"
