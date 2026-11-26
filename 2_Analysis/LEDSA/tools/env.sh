#!/bin/bash
# Gemeinsame Umgebung der LEDSA-Kettenskripte (wird per "source" eingebunden, Git-Bash unter Windows).
# Ueberschreibbar per Umgebungsvariable:
#   LEDSA_EXPORT   LEDSA-Code (git archive v0.13.0, s. make_ledsa_export.sh), Standard <BASIS>/ledsa_v0130
#   H2_LEDSA_RUNS  Arbeitsordner der Laeufe, Standard 2_Analysis/LEDSA/runs (auch von den Python-Skripten gelesen)
#   IMG_CACHE      lokale Bildkopien <IMG_CACHE>/<Lauf>/<Serienordner>, Standard <BASIS>/ledsa_imgcache
#   LEDSA_PY       Python des Conda-Env "ledsa" (rawpy, exiv2), Standard %USERPROFILE%\.conda\envs\ledsa\python.exe
#   HH2_PY         Python mit env/requirements-analysis.txt (Profile, Figuren), Standard
#                  <BASIS>/hh2_analysis_venv/Scripts/python.exe
#   H2_IMAGES_ROOT Bildarchiv (Ordner mit <Lauf>/3_LEDSA/<Serienordner>), Windows-Schreibweise, fuer copy_cam
# <BASIS> = %LOCALAPPDATA% unter Windows, sonst $HOME.
TOOLS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
L="$(cd "$TOOLS/.." && pwd)"                                   # 2_Analysis/LEDSA
LAD="$( [ -n "$LOCALAPPDATA" ] && cygpath "$LOCALAPPDATA" || echo "$HOME" )"
LEDSA_EXPORT="${LEDSA_EXPORT:-$LAD/ledsa_v0130}"
RUNS="${H2_LEDSA_RUNS:+$(cygpath "$H2_LEDSA_RUNS")}"
RUNS="${RUNS:-$L/runs}"
IMG_CACHE="${IMG_CACHE:-$LAD/ledsa_imgcache}"
PY="${LEDSA_PY:-$(cygpath "$USERPROFILE")/.conda/envs/ledsa/python.exe}"
VENV="${HH2_PY:-$LAD/hh2_analysis_venv/Scripts/python.exe}"
# Bildarchiv (Ordner mit <Lauf>/3_LEDSA/<Serienordner>) fuer robocopy, Windows-Schreibweise
WR="${H2_IMAGES_ROOT:-<H2_IMAGES_ROOT>}"
export PYTHONIOENCODING=utf-8 PYTHONUTF8=1        # -as bricht sonst am "Delta" im Zeitabgleich-Bericht ab

# LEDSA aus dem Export laden (im Env liegt zusaetzlich ein aelteres, fest installiertes LEDSA, das ohne PYTHONPATH
# geladen wuerde) und pruefen; nach einem Export die Dateizeiten pruefen (Temp-/Speicherbereinigung loeschte frueher .py)
ledsa_env() {
  export PYTHONPATH="$LEDSA_EXPORT"
  "$PY" -c "import ledsa, sys; f = ledsa.__file__; print('LEDSA aus', f); sys.exit(0 if f.replace(chr(92), '/').startswith('$(cygpath -m "$LEDSA_EXPORT")') else 1)" \
    || { echo "FEHLER: LEDSA nicht aus $LEDSA_EXPORT geladen (make_ledsa_export.sh?)"; return 1; }
}

# Serienordner einer Kamera (letzter Teil von folder_w) und Arbeitsordner <PosID>_<Kamera>
cam_info() {   # cam_info <Lauf> <Kamera> -> setzt D (Arbeitsordner <PosID>_<Kamera>) und FW (Serienordner)
  local out pos
  out=$(cd "$L" && "$VENV" -c "import pandas as pd; a=pd.read_csv('setup/ledsa_camera_assignment.csv',comment='#'); r=a[(a.run=='$1')&(a.cam=='$2')].iloc[0]; print(r.position_id, r.folder_w.split('/')[-1])") || return 1
  out=${out//$'\r'/}                                   # Windows-Python schreibt CRLF -> CR sonst im Ordnernamen
  pos=${out%% *}; FW=${out#* }; D="${pos}_$2"
}

# Bildserie einer Kamera nach IMG_CACHE kopieren (robocopy, Rueckgabe >= 8 = Fehler)
copy_cam() {   # copy_cam <Lauf> <Serienordner>
  robocopy "$WR\\$1\\3_LEDSA\\$2" "$(cygpath -w "$IMG_CACHE")\\$1\\$2" //E //MT:4 //R:3 //W:10 //NP //NFL //NDL > /dev/null
  local rc=$?; [ $rc -ge 8 ] && { echo "FEHLER robocopy $1 $2 ($rc)"; return 1; }; return 0
}
