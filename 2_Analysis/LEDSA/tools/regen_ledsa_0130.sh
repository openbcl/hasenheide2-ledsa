#!/bin/bash
# Vollstaendige H2-Neuberechnung mit LEDSA 0.13.0 (METHODS.md): je Lauf alle ausgewerteten Kameras
# (ledsa_h2_config.STRIP_WINDOWS: run_cam [-> Tracking | drop] -> Rauschen), dann alle Raeume des Laufs
# (ledsa_h2_config.STACKS: pair_chain bzw. single_chain: Analyse-Configs, -a/-as, Uhr, Maske, Profile).
# Aufruf: regen_ledsa_0130.sh <Lauf> [<Lauf> ...]   (Laeufe nacheinander; fuer Parallelbetrieb mehrfach starten)
# Arbeitsordner = runs/ (H2_LEDSA_RUNS nicht setzen), farfield 150 300 (H2_LEDSA_FARFIELD nicht setzen).
unset H2_LEDSA_RUNS H2_LEDSA_FARFIELD
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
TRACK="H2_uvcb_160_075_R1:B1"            # bewegte Kamera unter den ausgewerteten (Drift-Survey 216 px)
DROP="H2_b30_220_300_R2:J1"              # defekte Bilder (BAD_IMAGES)
for RUN in "$@"; do
  CAMS=$(cd "$L" && PYTHONPATH= "$VENV" -c "import ledsa_h2_config as C; print(' '.join(sorted({c for r, c in C.STRIP_WINDOWS if r == '$RUN'})))")
  ROOMS=$(cd "$L" && PYTHONPATH= "$VENV" -c "import ledsa_h2_config as C; print(' '.join(sorted({rm for r, rm in C.STACKS if r == '$RUN'})))")
  CAMS=${CAMS//$'\r'/}; ROOMS=${ROOMS//$'\r'/}
  echo "##### $RUN: Kameras $CAMS | Raeume $ROOMS  $(date +%H:%M)"
  for CAM in $CAMS; do
    echo "===== $RUN $CAM $(date +%H:%M)"
    bash "$TOOLS/run_cam.sh" "$RUN" "$CAM" || { echo "FEHLER run_cam $RUN $CAM"; continue; }
    ledsa_env > /dev/null || exit 1
    cam_info "$RUN" "$CAM"
    if [[ " $TRACK " == *" $RUN:$CAM "* ]]; then
      (cd "$RUNS/$RUN/$D" && "$PY" "$L/ledsa_h2_track.py") || echo "FEHLER track $RUN $CAM"
    fi
    if [[ " $DROP " == *" $RUN:$CAM "* ]]; then
      (cd "$L" && "$PY" ledsa_h2_config.py drop "$RUN" "$CAM") || echo "FEHLER drop $RUN $CAM"
    fi
    (cd "$L" && "$PY" ledsa_h2_noise.py "$RUN" "$CAM") || echo "FEHLER noise $RUN $CAM"
    echo "FERTIG $RUN $CAM $(date +%H:%M)"
  done
  for ROOM in $ROOMS; do
    DIRS=$(cd "$L" && PYTHONPATH= "$VENV" -c "import ledsa_h2_config as C; print(' '.join(p.name for p in C.stack_dirs('$RUN', '$ROOM')))")
    DIRS=${DIRS//$'\r'/}
    set -- $DIRS
    echo "===== Raum $RUN $ROOM ($DIRS) $(date +%H:%M)"
    if [ $# -eq 2 ]; then
      bash "$TOOLS/pair_chain.sh" "$RUN" "$ROOM" "$1" "$2" || echo "FEHLER pair $RUN $ROOM"
    else
      bash "$TOOLS/single_chain.sh" "$RUN" "$ROOM" "$1" || echo "FEHLER single $RUN $ROOM"
    fi
    echo "FERTIG Raum $RUN $ROOM $(date +%H:%M)"
  done
  echo "##### FERTIG $RUN $(date +%H:%M)"
done
