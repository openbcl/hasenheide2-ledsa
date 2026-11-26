#!/bin/bash
# LEDSA-Code fuer die H2-Auswertung bereitstellen: Release v0.13.0 (FireDynamics/LEDSmokeAnalysis) per git archive
# nach LEDSA_EXPORT.
# Aufruf: make_ledsa_export.sh <Klon> [<Commit/Tag>]   (Standard-Tag v0.13.0). Der Klon muss den Tag kennen
# (git fetch --tags). Danach Dateizeiten auf jetzt setzen (manche Speicherbereinigungen loeschen Dateien mit altem
# Datum). Pruefung gegen den Tag: python env/ledsa_tree_hash.py <LEDSA_EXPORT> (Wert in env/README.md).
set -eo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
FORK="${1:?Aufruf: make_ledsa_export.sh <Klon von LEDSmokeAnalysis> [<Tag>]}"
REV="${2:-v0.13.0}"
[ -e "$LEDSA_EXPORT" ] && { echo "FEHLER: $LEDSA_EXPORT existiert schon (erst entfernen)"; exit 1; }
mkdir -p "$LEDSA_EXPORT"
git -C "$FORK" archive "$REV" | tar -x -C "$LEDSA_EXPORT"
find "$LEDSA_EXPORT" -type f -exec touch {} +
ledsa_env
echo "[ok] LEDSA $REV aus $FORK nach $LEDSA_EXPORT"
