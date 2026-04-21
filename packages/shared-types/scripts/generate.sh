#!/usr/bin/env bash
# Generate TypeScript types from the OpenAPI spec.
#
# Source of truth: apps/api/openapi.yaml
# Output:          packages/shared-types/src/api.ts
#
# Usage:
#   pnpm --filter @touring-client/shared-types run generate
#   # oder
#   bash packages/shared-types/scripts/generate.sh
#
# Voraussetzung: pnpm install wurde ausgeführt (openapi-typescript als devDep).

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
REPO_ROOT="$(cd "${PACKAGE_DIR}/../.." && pwd)"

SPEC_FILE="${REPO_ROOT}/apps/api/openapi.yaml"
OUTPUT_FILE="${PACKAGE_DIR}/src/api.ts"

if [[ ! -f "${SPEC_FILE}" ]]; then
  echo "ERROR: OpenAPI-Spec nicht gefunden: ${SPEC_FILE}" >&2
  exit 1
fi

echo "→ Generiere TypeScript-Types aus ${SPEC_FILE}"
cd "${PACKAGE_DIR}"
pnpm exec openapi-typescript "${SPEC_FILE}" -o "${OUTPUT_FILE}"

echo "✓ Types geschrieben: ${OUTPUT_FILE}"
