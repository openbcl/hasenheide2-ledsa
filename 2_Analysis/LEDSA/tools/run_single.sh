#!/bin/bash
# Einzelkamera-Raum (F1U, F3U; Eintrag in ledsa_h2_config.SINGLES): analysis-Konfiguration (optional andere
# Referenzgroesse), -a, Standard zurueck, [Uhrpruefung], Profile.
# Aufruf: run_single.sh <Lauf> <Raum> <Ordner> [<Referenzgroesse>]
set -eo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
RUN=$1; ROOM=$2; D=$3; PROP=$4
ledsa_env > /dev/null
cd "$L" && "$PY" ledsa_h2_config.py analysis "$RUN" "$ROOM" $PROP | tail -1
LOG=a_log${PROP:+_$PROP}.txt
cd "$RUNS/$RUN/$D"; "$PY" -m ledsa -a > "$LOG" 2>&1 || { echo "FEHLER $D -a $PROP ($LOG)"; exit 1; }; echo "$D -a ${PROP:-sum_col_val} ok"
if [ -n "$PROP" ]; then cd "$L" && "$PY" ledsa_h2_config.py analysis "$RUN" "$ROOM" | tail -1; fi
if [ -z "$PROP" ]; then cd "$L" && PYTHONPATH= "$VENV" ledsa_h2_clock.py "$RUN" "$ROOM" | tail -2; fi
cd "$L" && PYTHONPATH= "$VENV" ledsa_h2_profiles.py "$RUN" "$ROOM" | tail -1
echo "FERTIG $RUN $ROOM $D ${PROP:-sum_col_val}"
