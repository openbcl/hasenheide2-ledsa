#!/bin/bash
# Kamera vorbereiten: Serie nach IMG_CACHE kopieren -> run_cam.sh (s1..s3) -> [Bewegungskorrektur] -> Leserauschen
# (ledsa_h2_noise.py, optisches Schwarz der ersten Analysebilder) -> Kopie loeschen (Platz sparen; die Rohdaten bleiben im Bildarchiv).
# Aufruf: prep_cam.sh <Lauf> <Kamera> [--track]
#   --track: ledsa_h2_track.py im Arbeitsordner nach s3 (nur senkrechte Streifen; vorher Drift-Survey ansehen,
#            inventory/drift_survey_summary.csv).
# Danach je Raum: pair_chain.sh (Kamera-Paar/Kaesten) oder single_chain.sh (F1U/F3U).
# Bis 2026-11 (frueherer LEDSA-Stand) stand statt des Leserauschens eine eigene Seitenband-Messung.
set -o pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
RUN=$1; CAM=$2; TRACK=$3
cam_info "$RUN" "$CAM" || { echo "FEHLER Zuordnung $RUN $CAM"; exit 1; }
echo "===== $RUN $CAM ($D) $(date +%H:%M) Kopie"
copy_cam "$RUN" "$FW" || exit 1
cleanup() { rm -rf "$IMG_CACHE/$RUN/$FW" && echo "  Kopie geloescht $(date +%H:%M)"; }
bash "$TOOLS/run_cam.sh" "$RUN" "$CAM" || { echo "FEHLER run_cam"; cleanup; exit 1; }
ledsa_env > /dev/null || { cleanup; exit 1; }
if [ "$TRACK" = "--track" ]; then
  (cd "$RUNS/$RUN/$D" && LEDSA_IMG_CACHE="$IMG_CACHE" "$PY" "$L/ledsa_h2_track.py") || { echo "FEHLER track"; cleanup; exit 1; }
fi
(cd "$L" && LEDSA_IMG_CACHE="$IMG_CACHE" "$PY" ledsa_h2_noise.py "$RUN" "$CAM") || { echo "FEHLER noise"; cleanup; exit 1; }
cleanup
echo "FERTIG prep $RUN $CAM"
