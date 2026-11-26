#!/bin/bash
# Alle Profile/Vergleichstabellen aus den vorhandenen Inversionen neu (ledsa_h2_profiles fuer jeden Eintrag in
# ledsa_h2_config.STACKS), dann Belags-Abgleich, Rot/Gruen und Gesamttabelle. Nach Aenderungen an ledsa_h2_profiles,
# ledsa_h2_fouling, h2_meta (QC-Masken) oder Messdaten. Keine LEDSA-Rechnung, keine Bilder noetig.
# Die Laufliste der Belags-/Farb-Schritte ist der Stand 2026-10-16 (neue Laeufe hier ergaenzen).
# Achtung: Laeuft im Vordergrund oder als Hintergrund-Job; ein Abbruch des Elternprozesses beendet die Python-
# Kindprozesse unter Git-Bash nicht zuverlaessig -> ggf. per Prozessliste (Befehlszeile) pruefen.
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
cd "$L"
PYTHONPATH= "$VENV" - <<'PYEOF'
import subprocess, sys
import ledsa_h2_config as C
for run, room in C.STACKS:
    if not (C.RUNS / run).exists():
        continue
    p = subprocess.run([sys.executable, "ledsa_h2_profiles.py", run, room], capture_output=True, text=True, encoding="utf-8")
    bad = [l for l in (p.stdout + p.stderr).splitlines() if "Traceback" in l or "Error" in l or "keine LEM" in l]
    print(f"{run} {room}: {'ok' if p.returncode == 0 else 'FEHLER'} {' | '.join(bad)[:150]}", flush=True)
PYEOF
export PYTHONPATH=
F2="H2_uvcb_160_075_R1 H2_uvcb_220_300_R2 H2_nhep_220_300_R1 H2_nhep_220_600_R1 H2_nhep_220_600_R2 H2_b30_220_300_R2 H2_b30_220_300_R3"
"$VENV" ledsa_h2_fouling.py F2 $F2 --plot 2>&1 | grep -c "^=="
"$VENV" ledsa_h2_fouling.py F2 $F2 --ref farbg_sum_col_val --plot 2>&1 | grep -c "^=="
"$VENV" ledsa_h2_fouling.py F2K H2_b30_220_300_R1 H2_b30_220_300_R2 H2_b30_220_300_R3 H2_uvcb_220_300_R2 H2_nhep_220_600_R1 --ref farbg_sum_col_val --plot 2>&1 | grep -c "^=="
"$VENV" ledsa_h2_fouling.py F1 H2_uvcb_160_075_R1 H2_uvcb_220_300_R1 H2_uvcb_220_300_R2 H2_b30_220_300_R1 H2_nhep_220_300_R1 H2_b30_220_300_R2 H2_nhep_220_300_R2 --ref farbg_sum_col_val --plot 2>&1 | grep -c "^=="
"$VENV" ledsa_h2_fouling.py F3 H2_uvcb_160_075_R1 H2_uvcb_220_300_R1 H2_uvcb_220_300_R2 H2_nhep_220_300_R1 H2_b30_220_600_R2 --ref farbg_sum_col_val --plot 2>&1 | grep -c "^=="
"$VENV" ledsa_h2_colour.py H2_uvcb_220_300_R2 H2_nhep_220_600_R1 H2_b30_220_300_R2 H2_b30_220_300_R3 --plot 2>&1 | grep -E "Error" || echo "Rot/Gruen ok"
"$VENV" ledsa_h2_summary.py > /dev/null && echo "Gesamttabelle ok"
echo "ALLES FERTIG $(date +%H:%M)"
