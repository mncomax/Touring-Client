#!/usr/bin/env bash
# ==============================================
# OSRM Setup-Script — DACH-Region
# ==============================================
# Lädt OSM-Extracts von Geofabrik herunter und führt das OSRM-Preprocessing
# (extract → partition → customize) für den MLD-Algorithmus via Docker aus.
#
# Hardware-Anforderungen (für Deutschland-Extract):
#   - RAM: mind. 8 GB (16 GB empfohlen; OSRM-extract lädt den kompletten Graph in den RAM)
#   - Disk: ~15 GB freier Speicher (OSM-PBF ~4 GB, OSRM-Dateien ~10 GB)
#   - CPU: 4+ Cores empfohlen
#   - Dauer: 30–60 Minuten auf M1/M2-MacBook bzw. moderner x86-Workstation
#
# Für DACH (DE+AT+CH) Dauer: ~60–90 min, RAM-Bedarf: ~12 GB.
#
# Usage:
#   ./scripts/osrm-setup.sh            # Default: nur Germany
#   ./scripts/osrm-setup.sh --dach     # DE + AT + CH (benötigt osmium-tool)
# ==============================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
DATA_DIR="${PROJECT_ROOT}/osrm-data"
OSRM_IMAGE="osrm/osrm-backend:latest"
PROFILE="/opt/car.lua"

MODE="de"
if [[ "${1:-}" == "--dach" ]]; then
  MODE="dach"
fi

mkdir -p "${DATA_DIR}"
cd "${DATA_DIR}"

echo "[osrm-setup] Data-Directory: ${DATA_DIR}"
echo "[osrm-setup] Mode: ${MODE}"

# ----------------------------------------------
# 1. OSM-Extracts herunterladen (Geofabrik)
# ----------------------------------------------
download_if_missing() {
  local url="$1"
  local filename
  filename="$(basename "${url}")"
  if [[ -f "${filename}" ]]; then
    echo "[osrm-setup] ${filename} existiert bereits, skip download"
  else
    echo "[osrm-setup] Lade ${url} …"
    curl -fL --retry 3 -o "${filename}" "${url}"
  fi
}

download_if_missing "https://download.geofabrik.de/europe/germany-latest.osm.pbf"

if [[ "${MODE}" == "dach" ]]; then
  download_if_missing "https://download.geofabrik.de/europe/austria-latest.osm.pbf"
  download_if_missing "https://download.geofabrik.de/europe/switzerland-latest.osm.pbf"

  if ! command -v osmium >/dev/null 2>&1; then
    echo "[osrm-setup] ERROR: osmium-tool nicht gefunden. Installiere z.B. via 'brew install osmium-tool'." >&2
    exit 1
  fi

  echo "[osrm-setup] Merge DE+AT+CH zu dach-latest.osm.pbf …"
  osmium merge \
    germany-latest.osm.pbf \
    austria-latest.osm.pbf \
    switzerland-latest.osm.pbf \
    -o dach-latest.osm.pbf \
    --overwrite
  TARGET_PBF="dach-latest.osm.pbf"
  TARGET_BASE="dach-latest"
else
  TARGET_PBF="germany-latest.osm.pbf"
  TARGET_BASE="germany-latest"
fi

# ----------------------------------------------
# 2. OSRM-Preprocessing via Docker (MLD-Algorithmus)
# ----------------------------------------------
# Wir nutzen MLD (Multi-Level Dijkstra) statt CH (Contraction Hierarchies):
# - MLD erlaubt Runtime-Weight-Changes (z.B. Fahrzeit-Penalties)
# - Preprocessing ist zwar länger, aber wir brauchen nur partition + customize zum Update
echo "[osrm-setup] osrm-extract …"
docker run --rm -t -v "${DATA_DIR}:/data" "${OSRM_IMAGE}" \
  osrm-extract -p "${PROFILE}" "/data/${TARGET_PBF}"

echo "[osrm-setup] osrm-partition …"
docker run --rm -t -v "${DATA_DIR}:/data" "${OSRM_IMAGE}" \
  osrm-partition "/data/${TARGET_BASE}.osrm"

echo "[osrm-setup] osrm-customize …"
docker run --rm -t -v "${DATA_DIR}:/data" "${OSRM_IMAGE}" \
  osrm-customize "/data/${TARGET_BASE}.osrm"

echo "[osrm-setup] ✓ Fertig. OSRM-Dateien liegen in: ${DATA_DIR}"
echo "[osrm-setup] Start den Service mit: docker compose --profile routing up osrm"
echo "[osrm-setup] Tipp: Bereinige *.osm.pbf wenn Du Platz brauchst (~4 GB)."
