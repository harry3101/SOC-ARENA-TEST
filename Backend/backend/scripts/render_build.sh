#!/usr/bin/env bash
# Render build: install deps + merge Nagasai/Pratiksha into runnable scenarios.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../../.." && pwd)"
BACKEND="$ROOT/Backend/backend"
PRATIKSHA="$ROOT/SOC-ARENA-feature-prathiksha-simulation/simulation"
NAGASAI="$ROOT/SOC-ARENA-feature-nagasai-scenario"

echo "[render-build] root=$ROOT"

python -m pip install --upgrade pip
python -m pip install -r "$BACKEND/requirements.txt"
if [[ -f "$PRATIKSHA/requirements.txt" ]]; then
  python -m pip install -r "$PRATIKSHA/requirements.txt"
fi

if [[ ! -d "$NAGASAI/scenarios" ]]; then
  echo "[render-build] ERROR: missing Nagasai package at $NAGASAI" >&2
  exit 1
fi
if [[ ! -d "$PRATIKSHA/src/simulation" ]]; then
  echo "[render-build] ERROR: missing Pratiksha simulation at $PRATIKSHA" >&2
  exit 1
fi

echo "[render-build] integrating Nagasai + Pratiksha packages..."
python "$BACKEND/scripts/integrate_team_packages.py"

IDS_EVENTS="$BACKEND/output/SOC-IDS-001/events.jsonl"
IDS_QUESTIONS="$BACKEND/scenarios/SOC-IDS-001/questions.json"
if [[ ! -f "$IDS_EVENTS" ]]; then
  echo "[render-build] ERROR: expected $IDS_EVENTS after integrate" >&2
  exit 1
fi
if [[ ! -f "$IDS_QUESTIONS" ]]; then
  echo "[render-build] ERROR: expected $IDS_QUESTIONS after integrate" >&2
  exit 1
fi

echo "[render-build] OK scenarios=$(ls "$BACKEND/scenarios")"
echo "[render-build] OK ids_events_bytes=$(wc -c < "$IDS_EVENTS")"
