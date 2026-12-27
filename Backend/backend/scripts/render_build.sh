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

echo "[render-build] integrating logs while preserving v2.3 40Q SOC-IDS-001 package..."
python "$BACKEND/scripts/integrate_team_packages.py"

IDS_EVENTS="$BACKEND/output/SOC-IDS-001/events.jsonl"
IDS_QUESTIONS="$BACKEND/scenarios/SOC-IDS-001/questions.json"
IDS_ANSWERS="$BACKEND/scenarios/SOC-IDS-001/answers.json"
if [[ ! -f "$IDS_EVENTS" ]]; then
  echo "[render-build] ERROR: expected $IDS_EVENTS after integrate" >&2
  exit 1
fi
if [[ ! -f "$IDS_QUESTIONS" ]]; then
  echo "[render-build] ERROR: expected $IDS_QUESTIONS after integrate" >&2
  exit 1
fi
if [[ ! -f "$IDS_ANSWERS" ]]; then
  echo "[render-build] ERROR: expected $IDS_ANSWERS after integrate" >&2
  exit 1
fi
Q_COUNT="$(python -c "import json,pathlib; print(len(json.loads(pathlib.Path('$IDS_QUESTIONS').read_text(encoding='utf-8-sig'))))")"
A_COUNT="$(python -c "import json,pathlib; d=json.loads(pathlib.Path('$IDS_ANSWERS').read_text(encoding='utf-8-sig')); print(len(d.get('questions', d)))")"
if [[ "$Q_COUNT" -lt 40 || "$A_COUNT" -lt 40 ]]; then
  echo "[render-build] ERROR: expected 40 SOC-IDS-001 questions/answers, got q=$Q_COUNT a=$A_COUNT" >&2
  exit 1
fi

echo "[render-build] OK scenarios=$(ls "$BACKEND/scenarios") q=$Q_COUNT a=$A_COUNT"
echo "[render-build] OK ids_events_bytes=$(wc -c < "$IDS_EVENTS")"
