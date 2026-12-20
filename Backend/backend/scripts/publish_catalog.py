"""Publish questions, private answer keys, hints, and logs into Supabase.

Run from Backend/backend after SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY are set:
  python scripts/publish_catalog.py
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.core.paths import list_scenario_ids
from app.db.catalog import publish_all
from app.db.client import supabase_enabled
from app.services.simulation_service import ensure_event_data


def main() -> None:
    if not supabase_enabled():
        raise SystemExit(
            "Supabase is not configured. Set SUPABASE_URL and "
            "SUPABASE_SERVICE_ROLE_KEY in Backend/backend/.env"
        )
    events_by_scenario = {}
    for scenario_id in list_scenario_ids():
        events_by_scenario[scenario_id] = ensure_event_data(scenario_id)
    report = publish_all(events_by_scenario)
    for scenario_id, counts in report.items():
        print(f"[ok] {scenario_id} {counts}")


if __name__ == "__main__":
    main()
