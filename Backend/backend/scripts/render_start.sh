#!/usr/bin/env bash
# Render start: single-worker uvicorn (required for in-memory SSE/ops state).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
BACKEND="$ROOT/Backend/backend"
PORT="${PORT:-8000}"

export SOC_STORY_ROOT="${SOC_STORY_ROOT:-$BACKEND}"
export SOC_SIMULATION_ROOT="${SOC_SIMULATION_ROOT:-$ROOT/SOC-ARENA-feature-prathiksha-simulation/simulation}"
export SOC_DEFAULT_SCENARIO_ID="${SOC_DEFAULT_SCENARIO_ID:-SOC-IDS-001}"
export SOC_AUTO_START_SIMULATION="${SOC_AUTO_START_SIMULATION:-0}"
export PYTHONPATH="${BACKEND}:${SOC_SIMULATION_ROOT}/src:${PYTHONPATH:-}"

cd "$BACKEND"

# Rebuild artifacts if the slug somehow lacks them (ephemeral disk / partial deploy).
IDS_EVENTS="$BACKEND/output/SOC-IDS-001/events.jsonl"
if [[ ! -f "$IDS_EVENTS" ]]; then
  echo "[render-start] missing IDS artifacts — running integrate..."
  python "$BACKEND/scripts/integrate_team_packages.py"
fi

echo "[render-start] story=$SOC_STORY_ROOT sim=$SOC_SIMULATION_ROOT port=$PORT"
exec python -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT" --workers 1
