"""Scenario phase intelligence from Nagasai story + Pratiksha log tags.

Ops/Arena should drive storyline UI from this payload — not hardcoded FIN-WS-04 copy.
"""

from __future__ import annotations

import re
from typing import Any

from app.core.config import DEFAULT_SCENARIO_ID
from app.services.scenario_service import (
    question_definitions,
    scenario_directory,
    _scenario_data,
)

# Default ops timers (seconds) — v2.3 pacing is 20 min/phase.
# Log replay spans 17–18 min (~10.6s per event for 100 events/phase).
_DEFAULT_DURATIONS = {1: 1200, 2: 1200, 3: 1200, 4: 1200, 5: 1200}
_DEFAULT_LOG_DELAY_MS = {1: 10600, 2: 10600, 3: 10600, 4: 10600, 5: 10600}

_MITRE_BY_KILL_CHAIN = {
    "exploitation": "TA0001 // INITIAL ACCESS",
    "defense evasion": "TA0005 // DEFENSE EVASION",
    "lateral movement": "TA0008 // LATERAL MOVEMENT",
    "collection": "TA0009 // COLLECTION",
    "actions on objectives": "TA0010 // EXFILTRATION",
    "command & control": "TA0011 // COMMAND & CONTROL",
    "privilege escalation": "TA0004 // PRIVILEGE ESCALATION",
}


def _phase_number(value: object) -> int | None:
    if isinstance(value, int) and value > 0:
        return value
    text = str(value or "").strip()
    if not text:
        return None
    # Prefer explicit PHASE-XX so SOC-IDS-001-PHASE-03 does not become 100103.
    # Keep '-' first in the class — '[_-\s]' is an invalid range in Python re.
    match = re.search(r"PHASE[-_\s]?0*(\d+)", text, flags=re.IGNORECASE)
    if match:
        number = int(match.group(1))
        return number if number > 0 else None
    match = re.match(r"P0*(\d+)(?:-|$)", text, flags=re.IGNORECASE)
    if match:
        number = int(match.group(1))
        return number if number > 0 else None
    return None


def _raw_phase_list(raw: dict[str, Any]) -> list[dict[str, Any]]:
    for key in ("raw_phases", "phases"):
        items = raw.get(key)
        if isinstance(items, list) and items:
            return [item for item in items if isinstance(item, dict)]
    return []


def _mitre_label(kill_chain: str | None, phase_num: int) -> str:
    if kill_chain:
        mapped = _MITRE_BY_KILL_CHAIN.get(kill_chain.strip().lower())
        if mapped:
            return mapped
        return f"KILL CHAIN // {kill_chain.upper()}"
    fallback = {
        1: "TA0001 // INITIAL ACCESS",
        2: "TA0005 // DEFENSE EVASION",
        3: "TA0008 // LATERAL MOVEMENT",
        4: "TA0009 // COLLECTION",
        5: "TA0010 // EXFILTRATION",
    }
    return fallback.get(phase_num, f"PHASE {phase_num:02d}")


def _milestones_from_events(
    scenario_id: str, phase_num: int, limit: int = 4
) -> list[dict[str, str]]:
    """Use already-loaded events only — never trigger artifact generation here."""
    try:
        from app.services.state import state

        events = state.events.get(scenario_id) or []
    except Exception:
        return []

    matched: list[dict[str, str]] = []
    for event in events:
        if _phase_number(event.get("phase_id")) != phase_num:
            continue
        message = str(event.get("message") or event.get("event_type") or "").strip()
        if not message or message == "<conceptual_placeholder>":
            continue
        stamp = str(event.get("timestamp") or "")
        time_label = stamp[11:19] if len(stamp) >= 19 else f"T+{len(matched) + 1}"
        matched.append({"time": time_label, "text": message[:160]})
        if len(matched) >= limit:
            break
    return matched


def _pratiksha_phase_meta(phase_num: int) -> dict[str, Any]:
    """Load Pratiksha phase-pack title/summary (matches SOC-IDS-001 PDF briefs)."""
    from pathlib import Path

    from app.core.config import SIMULATION_SCENARIOS_DIR

    path = (
        Path(SIMULATION_SCENARIOS_DIR)
        / "SOC-IDS-001"
        / "phases"
        / f"SOC-IDS-001-PHASE-{phase_num:02d}.json"
    )
    if not path.is_file():
        return {}
    try:
        import json

        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def _build_phase(
    *,
    phase_num: int,
    story: dict[str, Any] | None,
    questions: list[dict[str, Any]],
    scenario_id: str,
) -> dict[str, Any]:
    story = story or {}
    pratiksha = (
        _pratiksha_phase_meta(phase_num) if scenario_id == "SOC-IDS-001" else {}
    )
    # Prefer PDF / Pratiksha brief titles, then Nagasai storyline stage.
    name = (
        str(
            pratiksha.get("title")
            or story.get("storyline_stage")
            or pratiksha.get("phase_name")
            or story.get("phase_name")
            or story.get("name")
            or ""
        ).removeprefix(f"Phase {phase_num}: ")
        .removeprefix(f"Phase {phase_num}:")
        .strip()
        or f"Phase {phase_num:02d}"
    )
    kill_chain = str(
        story.get("kill_chain_mapping") or story.get("mitre") or ""
    ).strip() or None
    summary = str(
        pratiksha.get("description")
        or story.get("question_prompt")
        or story.get("description")
        or story.get("summary")
        or name
    )
    phase_questions = [
        question
        for question in questions
        if _phase_number(question.get("phase_id")) == phase_num
    ]
    objectives = [
        str(question.get("prompt") or question.get("id"))
        for question in phase_questions
    ]
    if not objectives and summary:
        objectives = [summary]

    duration = int(
        story.get("duration_seconds")
        or story.get("durationSeconds")
        or _DEFAULT_DURATIONS.get(phase_num, 900)
    )
    log_delay = int(
        story.get("log_delay_ms")
        or story.get("logDelayMs")
        or _DEFAULT_LOG_DELAY_MS.get(phase_num, 2000)
    )
    milestones = _milestones_from_events(scenario_id, phase_num)
    if not milestones and summary:
        milestones = [{"time": "00:00", "text": summary[:160]}]

    return {
        "id": phase_num,
        "code": f"PHASE {phase_num:02d}",
        "phase_id": f"PHASE-{phase_num:02d}",
        "name": name,
        "mitre": _mitre_label(kill_chain, phase_num),
        "duration_seconds": duration,
        "log_delay_ms": log_delay,
        "log_pace_label": f"1 event / {log_delay / 1000:.1f}s",
        "summary": summary,
        "objectives": objectives,
        "milestones": milestones,
        "question_ids": [question["id"] for question in phase_questions],
        "difficulty": story.get("difficulty"),
        "exit_gate": story.get("exit_gate"),
        "requires_phase_confirmed": story.get("requires_phase_confirmed"),
        "status": story.get("status"),
    }


def get_scenario_phases(scenario_id: str = DEFAULT_SCENARIO_ID) -> dict[str, Any]:
    """Authoritative phase intelligence for ops + arena storyline UI."""
    from app.core.cache import cached

    def _build() -> dict[str, Any]:
        scenario_directory(scenario_id)
        raw = _scenario_data(scenario_id)
        questions = question_definitions(scenario_id)
        story_phases = _raw_phase_list(raw)

        by_number: dict[int, dict[str, Any]] = {}
        for item in story_phases:
            number = _phase_number(
                item.get("phase") or item.get("phase_id") or item.get("id")
            )
            if number is None:
                continue
            by_number[number] = item

        # Also discover phases only present on questions (e.g. AI single-phase).
        for question in questions:
            number = _phase_number(question.get("phase_id"))
            if number is not None:
                by_number.setdefault(number, {})

        if not by_number:
            # Single-phase scenarios — invent PHASE-01 from scenario metadata.
            by_number[1] = {
                "storyline_stage": raw.get("title") or raw.get("name") or scenario_id,
                "question_prompt": raw.get("description") or "",
                "kill_chain_mapping": raw.get("category") or "Investigation",
                "phase_name": "Investigation",
            }

        phases = [
            _build_phase(
                phase_num=number,
                story=by_number.get(number),
                questions=questions,
                scenario_id=scenario_id,
            )
            for number in sorted(by_number)
        ]

        return {
            "scenario_id": scenario_id,
            "title": raw.get("title") or raw.get("name") or scenario_id,
            "execution_mode": raw.get("execution_mode"),
            "category": raw.get("category"),
            "phase_count": len(phases),
            "phases": phases,
            "source": "nagasai+pratiksha",
        }

    # Phase packs rarely change mid-event; cache collapses 500× poll storms.
    return cached(f"phases:{scenario_id}", 5.0, _build)


def active_phase_view(
    scenario_id: str, active_phase: int | None = None
) -> dict[str, Any] | None:
    """Resolve one phase for simulation_status / UI."""
    payload = get_scenario_phases(scenario_id)
    phases = payload.get("phases") or []
    if not phases:
        return None
    if active_phase is None:
        return phases[0]
    for phase in phases:
        if int(phase["id"]) == int(active_phase):
            return phase
    return phases[0]
