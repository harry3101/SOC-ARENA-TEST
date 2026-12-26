"""Read-only v2.7 subphase SSE streaming service for SOC-IDS-001.

Loads canonical subphase files from SOC_ARENA_PHASES_DIR without ever
modifying source logs, aligns timestamps monotonically via v2.7's
PhaseSimulatorGuard (preserving original_timestamp and exact 163s travel
delta between EVT-1175 and EVT-1192), and supports full reconnect/resume
via the SSE Last-Event-ID header or `last_event_id` query parameter.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.core.config import (
    DEFAULT_SCENARIO_ID,
    SOC_ARENA_PHASES_DIR,
)
from evaluator.ai_simulator import PhaseSimulatorGuard

PHASE_ORDER = ("PHASE-01", "PHASE-02", "PHASE-03", "PHASE-04", "PHASE-05")
_SUBPHASE_ALIASES = {
    "INITIAL_ACCESS": "INITIAL_ACCESS",
    "INITIAL-ACCESS": "INITIAL_ACCESS",
    "INITIAL ACCESS": "INITIAL_ACCESS",
    "IA": "INITIAL_ACCESS",
    "RECON": "RECON",
    "RECONNAISSANCE": "RECON",
    "EXECUTION": "EXECUTION",
    "EXEC": "EXECUTION",
    "EXFILTRATION": "EXFILTRATION",
    "EXFIL": "EXFILTRATION",
}


def format_sse(
    payload: dict[str, Any],
    *,
    event: str = "message",
    event_id: str | None = None,
) -> str:
    lines: list[str] = []
    if event_id:
        lines.append(f"id: {event_id}")
    if event:
        lines.append(f"event: {event}")
    lines.append(f"data: {json.dumps(payload, ensure_ascii=False)}")
    return "\n".join(lines) + "\n\n"


def normalize_phase_id(phase_id: str) -> str:
    text = str(phase_id or "").strip().upper()
    if not text:
        return ""
    match = re.search(r"PHASE[-_\s]?0*(\d+)", text)
    if match:
        return f"PHASE-{int(match.group(1)):02d}"
    match = re.fullmatch(r"P0*(\d+)", text)
    if match:
        return f"PHASE-{int(match.group(1)):02d}"
    if text.isdigit():
        return f"PHASE-{int(text):02d}"
    return text


def normalize_subphase_id(subphase_id: str) -> str:
    text = str(subphase_id or "").strip().upper()
    return _SUBPHASE_ALIASES.get(text, text.replace("-", "_").replace(" ", "_"))


def _phase_number(norm_phase: str) -> int:
    match = re.search(r"0*(\d+)$", norm_phase)
    return int(match.group(1)) if match else 1


@lru_cache(maxsize=1)
def get_guard() -> PhaseSimulatorGuard:
    return PhaseSimulatorGuard()


def validate_stream_target(
    phase_id: str,
    subphase_id: str,
    scenario_id: str = DEFAULT_SCENARIO_ID,
) -> tuple[str, str]:
    """Validate & normalize (phase_id, subphase_id) before opening an SSE stream."""
    guard = get_guard()
    norm_phase = normalize_phase_id(phase_id)
    if norm_phase not in guard.phases:
        raise KeyError(
            f"Unknown phase_id: '{phase_id}'. Valid phases: {', '.join(PHASE_ORDER)}."
        )

    norm_subphase = normalize_subphase_id(subphase_id)
    valid_subphases = [
        sp["subphase_id"] for sp in guard.subphases.get(norm_phase, [])
    ]
    if norm_subphase not in valid_subphases:
        raise KeyError(
            f"Unknown subphase_id: '{subphase_id}' for {norm_phase}. "
            f"Valid subphases: {', '.join(valid_subphases)}."
        )

    # Respect Ops Command progression so participants can only stream phases
    # up to the active/started phase (PHASE-01 is always unlocked).
    target_num = _phase_number(norm_phase)
    if target_num > 1:
        from app.services.ops_service import get_ops_state

        ops = get_ops_state(scenario_id)
        active_num = int(ops.get("activePhase") or 1)
        runtime = (ops.get("phases") or {}).get(str(target_num)) or {}
        status = str(runtime.get("status") or "IDLE").upper()
        if target_num > active_num and status == "IDLE":
            prereq = guard.phases[norm_phase].get("requires_confirmed")
            raise PermissionError(
                f"{norm_phase} is locked until {prereq or f'PHASE-{target_num - 1:02d}'} "
                "is confirmed / started by Operations Command."
            )

    return norm_phase, norm_subphase


def _load_aligned_subphase_events(
    norm_phase: str,
    norm_subphase: str,
) -> list[dict[str, Any]]:
    """Read source JSON strictly read-only and align timestamps via v2.7 guard."""
    guard = get_guard()
    meta = next(
        (
            sp
            for sp in guard.subphases.get(norm_phase, [])
            if sp.get("subphase_id") == norm_subphase
        ),
        None,
    )
    if not meta or not guard.is_subphase_active(norm_phase, norm_subphase):
        return []

    source_file = SOC_ARENA_PHASES_DIR / str(meta["file"])
    if not source_file.is_file():
        return []

    parsed = json.loads(source_file.read_text(encoding="utf-8-sig"))
    raw_events = (
        parsed
        if isinstance(parsed, list)
        else (parsed.get("events") or parsed.get("logs") or [])
    )
    if not isinstance(raw_events, list) or not raw_events:
        return []

    # Compute monotonic phase-global sequence numbers across active subphases
    # so clients sorting by either timestamp or sequence see exact subphase order.
    phase_offset = 0
    for sp_meta in guard.get_active_subphases(norm_phase):
        sp_id = str(sp_meta.get("subphase_id") or "")
        if sp_id == norm_subphase:
            break
        sp_file = SOC_ARENA_PHASES_DIR / str(sp_meta["file"])
        if sp_file.is_file():
            try:
                sp_parsed = json.loads(sp_file.read_text(encoding="utf-8-sig"))
                sp_raw = (
                    sp_parsed
                    if isinstance(sp_parsed, list)
                    else (sp_parsed.get("events") or sp_parsed.get("logs") or [])
                )
                if isinstance(sp_raw, list):
                    phase_offset += len(sp_raw)
            except Exception:
                pass

    aligned = guard.align_subphase_events_timeline(
        norm_phase, norm_subphase, raw_events
    )
    normalized: list[dict[str, Any]] = []
    for index, ev in enumerate(aligned, start=1):
        if not isinstance(ev, dict):
            continue
        item = dict(ev)
        eid = str(
            item.get("event_id")
            or item.get("id")
            or f"{norm_phase}-{norm_subphase}-{index}"
        )
        item.setdefault("event_id", eid)
        item.setdefault("id", eid)
        item["phase_id"] = norm_phase
        item["subphase_id"] = norm_subphase
        item["subphase_title"] = meta.get("title") or norm_subphase
        item["sequence"] = phase_offset + index
        normalized.append(item)
    return normalized


def list_phase_subphases(
    phase_id: str,
    scenario_id: str = DEFAULT_SCENARIO_ID,
) -> dict[str, Any]:
    """Return ordered active subphases for a phase (matching v2.7 source order)."""
    guard = get_guard()
    norm_phase = normalize_phase_id(phase_id)
    if norm_phase not in guard.phases:
        raise KeyError(
            f"Unknown phase_id: '{phase_id}'. Valid phases: {', '.join(PHASE_ORDER)}."
        )

    subphases: list[dict[str, Any]] = []
    total_events = 0
    for order, meta in enumerate(guard.get_active_subphases(norm_phase), start=1):
        sp_id = str(meta["subphase_id"])
        events = _load_aligned_subphase_events(norm_phase, sp_id)
        if not events:
            continue
        total_events += len(events)
        subphases.append(
            {
                "order": order,
                "phase_id": norm_phase,
                "subphase_id": sp_id,
                "title": meta.get("title") or sp_id,
                "event_count": len(events),
                "start": events[0].get("timestamp"),
                "end": events[-1].get("timestamp"),
                "stream_url": f"/api/stream/{norm_phase}/{sp_id}",
            }
        )

    return {
        "scenario_id": scenario_id,
        "phase_id": norm_phase,
        "phases_dir": str(SOC_ARENA_PHASES_DIR),
        "total_events": total_events,
        "subphases": subphases,
    }


def prepare_subphase_stream(
    phase_id: str,
    subphase_id: str,
    last_event_id: str | None = None,
    *,
    scenario_id: str = DEFAULT_SCENARIO_ID,
) -> dict[str, Any]:
    """Prepare ordered SSE events with Last-Event-ID reconnect/resume support."""
    norm_phase, norm_subphase = validate_stream_target(
        phase_id, subphase_id, scenario_id
    )
    guard = get_guard()
    if not guard.is_subphase_active(norm_phase, norm_subphase):
        return {
            "phase_id": norm_phase,
            "subphase_id": norm_subphase,
            "skipped_empty_subphase": True,
            "resumed": False,
            "resumed_from": None,
            "last_event_id_found": False,
            "total_subphase_events": 0,
            "events_to_emit": [],
        }

    cached_events = _load_aligned_subphase_events(norm_phase, norm_subphase)
    cleaned_last_id = (
        last_event_id.strip()
        if isinstance(last_event_id, str) and last_event_id.strip()
        else None
    )

    resumed = False
    last_id_found = False
    events_to_emit = cached_events

    if cleaned_last_id is not None:
        idx = next(
            (
                i
                for i, ev in enumerate(cached_events)
                if str(ev.get("event_id") or ev.get("id") or "") == cleaned_last_id
            ),
            None,
        )
        if idx is not None:
            events_to_emit = cached_events[idx + 1 :]
            resumed = True
            last_id_found = True

    return {
        "phase_id": norm_phase,
        "subphase_id": norm_subphase,
        "skipped_empty_subphase": len(cached_events) == 0,
        "resumed": resumed,
        "resumed_from": cleaned_last_id if resumed else None,
        "last_event_id_found": last_id_found,
        "total_subphase_events": len(cached_events),
        "events_to_emit": events_to_emit,
    }
