from typing import Any

from app.core.config import DEFAULT_SCENARIO_ID
from app.services.scenario_service import scenario_directory
from app.services.simulation_service import aligned_events_for_api, events_for_api


def list_events(
    scenario_id: str = DEFAULT_SCENARIO_ID, limit: int = 200, offset: int = 0
) -> dict[str, Any]:
    scenario_directory(scenario_id)
    events = events_for_api(scenario_id)
    safe_limit = max(1, min(limit, 500))
    safe_offset = max(0, offset)
    return {
        "events": events[safe_offset : safe_offset + safe_limit],
        "total": len(events),
        "limit": safe_limit,
        "offset": safe_offset,
    }


def list_aligned_events(
    scenario_id: str = DEFAULT_SCENARIO_ID,
    phase_id: str | None = None,
) -> dict[str, Any]:
    scenario_directory(scenario_id)
    events = aligned_events_for_api(scenario_id, phase_id)
    return {
        "scenario_id": scenario_id,
        "phase_id": phase_id,
        "timeline_aligned": scenario_id == "SOC-IDS-001",
        "total": len(events),
        "events": events,
    }


def get_event(event_id: str) -> dict[str, Any]:
    for scenario_id in (
        "SOC-IDS-001",
        "SOC-TEST-001",
        "SOC-AI-001",
        "SOC-WEB-001",
    ):
        try:
            events = events_for_api(scenario_id)
        except Exception:
            continue
        for event in events:
            if event.get("id") == event_id or event.get("event_id") == event_id:
                return event
    raise KeyError(f"Unknown event: {event_id}")
