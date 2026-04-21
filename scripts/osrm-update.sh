#!/usr/bin/env bash
# ==============================================
# OSRM Update-Script — Re-Customization
# ==============================================
# Nur `osrm-customize` neu ausführen, wenn sich Weights geändert haben
# (z.B. neues car.lua-Profile oder Traffic-Updates).
#
# Für komplette OSM-Daten-Updates nutze stattdessen scripts/osrm-setup.sh
# (benötigt neues extract + partition + customize, dauert 30–60 min).
#
# Dauer: ~2–5 min (je nach Extract-Größe)
# RAM-Bedarf: ~4 GB
# ==============================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
DATA_DIR="${PROJECT_ROOT}/osrm-data"
OSRM_IMAGE="osrm/osrm-backend:latest"

TARGET_BASE="${1:-germany-latest}"

if [[ ! -f "${DATA_DIR}/${TARGET_BASE}.osrm" ]]; then
  echo "[osrm-update] ERROR: ${DATA_DIR}/${TARGET_BASE}.osrm nicht gefunden." >&2
  echo "[osrm-update] Führe zuerst scripts/osrm-setup.sh aus." >&2
  exit 1
fi

echo "[osrm-update] Re-Customization für ${TARGET_BASE} …"
docker run --rm -t -v "${DATA_DIR}:/data" "${OSRM_IMAGE}" \
  osrm-customize "/data/${TARGET_BASE}.osrm"

echo "[osrm-update] ✓ Fertig. OSRM-Container neu starten:"
echo "[osrm-update]   docker compose --profile routing restart osrm"
