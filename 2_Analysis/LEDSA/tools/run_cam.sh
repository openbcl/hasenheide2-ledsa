#!/bin/bash
# LEDSA-Kette je Kamera: config, -s1, edges, -s2, -coord, -s3_fast -rgb.  Aufruf: run_cam.sh <Lauf> <Kamera>
# Liegt eine Kopie der Serie unter IMG_CACHE, wird sie gegen das Inventar (inventory/files.csv.gz) geprueft und benutzt;
# sonst liest LEDSA direkt aus dem Bildarchiv (s3 ok, ~17 min fuer 650 Bilder). Vorher: ledsa_h2_s1scan.py und Eintraege in ledsa_h2_config.py
# (PIXEL_PERCENTILE, STRIP_WINDOWS, ggf. CAM_CHANNEL/CAM_ARRAYS, EDGE_SKIP, CLOCK_OFFSET_S, SINGLES/STACKS).
set -eo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
RUN=$1; CAM=$2
ledsa_env
cam_info "$RUN" "$CAM"
W="$RUNS/$RUN/$D"
cd "$L"
if [ -d "$IMG_CACHE/$RUN/$FW" ]; then
  export LEDSA_IMG_CACHE="$IMG_CACHE"
  "$PY" - "$RUN" "$CAM" <<'EOF'
import sys, os, pandas as pd
run, cam = sys.argv[1], sys.argv[2]
a = pd.read_csv("setup/ledsa_camera_assignment.csv", comment="#"); r = a[(a.run == run) & (a.cam == cam)].iloc[0]
d = os.path.join(os.environ["LEDSA_IMG_CACHE"], run, os.path.basename(r.folder_w))
fl = pd.read_csv("inventory/files.csv.gz"); fl = fl[fl.folder == r.folder.replace("/", "\\")]
loc = {f: os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)}
bad = [n for n, s in zip(fl.name, fl["size"]) if loc.get(n) != s]
print(f"Kopie {run} {cam}: Inventar {len(fl)}, lokal {len(loc)}, fehlend/falsch {len(bad)}")
sys.exit(1 if bad or len(loc) != len(fl) else 0)
EOF
else
  unset LEDSA_IMG_CACHE
  echo "Bilder direkt aus dem Bildarchiv (keine lokale Kopie unter $IMG_CACHE/$RUN/$FW)"
fi
"$PY" ledsa_h2_config.py config "$RUN" "$CAM" | tail -1
cd "$W" && "$PY" -m ledsa -s1 > s1_log.txt 2>&1; grep -E "Threshold|Found" s1_log.txt
cd "$L" && "$PY" ledsa_h2_config.py edges "$RUN" "$CAM"
cd "$W" && "$PY" -m ledsa -s2 > s2_log.txt 2>&1; grep -E "not matched|Generated" s2_log.txt
"$PY" -m ledsa -coord > coord_log.txt 2>&1; tail -1 coord_log.txt
"$PY" -m ledsa -s3_fast -rgb > s3_log.txt 2>&1; echo "s3: $(ls analysis/channel1 | wc -l) Bilder"
echo "FERTIG $RUN $CAM"
