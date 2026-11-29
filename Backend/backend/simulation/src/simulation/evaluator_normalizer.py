"""
evaluator_normalizer.py - Normalization layer bridging backend IngestEventRequest /
PhasePlan events with scenario ChallengeEvaluator selector expectations.

Preserves the required ingestion envelope (`hostname` at top level, `host` and
`process_id` inside `data`) while resolving `host` reliably from `data.host` with
fallback to top-level `hostname` during selector matching and answer extraction.
"""

from __future__ import annotations
from typing import Any, Dict, Iterable, List, Optional


def _first_non_empty(*values: Any) -> Optional[Any]:
    """Return the first non-None, non-blank value from the candidate sequence."""
    for val in values:
        if val is None:
            continue
        if isinstance(val, str):
            stripped = val.strip()
            if stripped:
                return stripped
        else:
            return val
    return None


def normalize_event_for_evaluator(
    event: Dict[str, Any], default_host: Optional[str] = None
) -> Dict[str, Any]:
    """
    Flatten an IngestEventRequest or PhasePlan event for evaluator matching
    without mutating the caller's original dictionary.
    """
    data_part = event.get("data") if isinstance(event.get("data"), dict) else {}

    flat: Dict[str, Any] = dict(data_part)
    for key, value in event.items():
        if key == "data":
            continue
        if value is not None or key not in flat:
            flat[key] = value

    # Primary source: data.host -> fallback: top-level hostname -> top-level host -> default_host
    resolved_host = _first_non_empty(
        data_part.get("host"),
        event.get("hostname"),
        event.get("host"),
        data_part.get("hostname"),
        default_host,
    )
    if resolved_host is not None:
        flat["host"] = resolved_host

    existing_hostname = _first_non_empty(event.get("hostname"), data_part.get("hostname"))
    if existing_hostname is not None:
        flat["hostname"] = existing_hostname
    elif resolved_host is not None:
        flat["hostname"] = resolved_host

    if data_part.get("process_id") is not None and flat.get("process_id") is None:
        flat["process_id"] = data_part["process_id"]

    if flat.get("parent_process_id") is None and data_part.get("parent_process_id") is not None:
        flat["parent_process_id"] = str(data_part["parent_process_id"])
    elif flat.get("parent_process_id") is not None:
        flat["parent_process_id"] = str(flat["parent_process_id"])

    return flat


def normalize_events_for_evaluator(
    events: Iterable[Dict[str, Any]], default_host: Optional[str] = None
) -> List[Dict[str, Any]]:
    """Normalize an iterable of telemetry events for evaluator consumption."""
    return [normalize_event_for_evaluator(evt, default_host=default_host) for evt in events]
