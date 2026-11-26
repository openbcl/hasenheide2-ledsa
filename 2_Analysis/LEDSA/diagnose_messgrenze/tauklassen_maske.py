# Testlauf Messgrenze (2026-11-25): tauklassen.py mit der Saettigungsmaske einer gesicherten Variante statt der im Repo.
# Aufruf: python tauklassen_maske.py <sicherung> <ausgabeordner>; <sicherung> enthaelt runs/<Lauf>/plots_h2/saturation_*.csv.gz
# (z. B. Kette mit H2_LEDSA_TAU_MAX=5.5 gerechnet und runs/*/plots_h2 dorthin kopiert). Das Repo bleibt unberuehrt.
import runpy
import sys
from pathlib import Path

L = Path(__file__).resolve().parents[1]                      # 2_Analysis/LEDSA
sys.path.insert(0, str(L))
import ledsa_h2_profiles as P  # noqa: E402

snap, out = Path(sys.argv[1]), sys.argv[2]
orig = P.apply_saturation


def patched(base, room, sub, arr, grid, prof, ref="sum_col_val"):
    return orig(snap / "runs" / base.name, room, sub, arr, grid, prof, ref)


P.apply_saturation = patched
sys.argv = [str(L / "diagnose_messgrenze" / "tauklassen.py"), out]
runpy.run_path(sys.argv[0], run_name="__main__")
