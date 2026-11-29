#!/usr/bin/env bash
# Render static site build. Requires VITE_API_BASE_URL pointing at the API service.
set -euo pipefail

cd "$(dirname "$0")/.."

if [[ -z "${VITE_API_BASE_URL:-}" ]]; then
  echo "[render-frontend] ERROR: set VITE_API_BASE_URL to your Render API URL" >&2
  echo "  example: https://soc-arena-api.onrender.com" >&2
  exit 1
fi

# Normalize trailing slash
export VITE_API_BASE_URL="${VITE_API_BASE_URL%/}"
export VITE_SCENARIO_ID="${VITE_SCENARIO_ID:-SOC-IDS-001}"

echo "[render-frontend] VITE_API_BASE_URL=$VITE_API_BASE_URL"
echo "[render-frontend] VITE_SCENARIO_ID=$VITE_SCENARIO_ID"

npm ci
npm run build

test -f dist/index.html
echo "[render-frontend] OK publish=dist"
