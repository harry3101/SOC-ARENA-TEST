from __future__ import annotations

import asyncio
import json
import os
import shutil
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import (
    API_BASE_URL,
    ATTACKER_SCENARIOS_DIR,
    DEFAULT_SCENARIO_ID,
    OUTPUT_DIR,
    PIPELINE_ROOT,
    SCENARIOS_DIR,
    SIMULATION_SCENARIOS_DIR,
    SIMULATION_SOURCE_DIR,
)
from app.core.cache import cache_delete_prefix, cached
from app.services.ops_service import is_globally_locked
from app.services.scenario_service import (
    get_scenario,
    invalidate_scenario_caches,
    question_definitions,
    scenario_directory,
)
from app.services.state import iso_now, state
from app.stream import publish

DEMO_DURATION_SECONDS = 8
NORMAL_DURATION_SECONDS = 300
# Fan-out heavy simulation/attacker SSE frames at most this often during replay.
_STATUS_BROADCAST_MIN_INTERVAL_S = 1.0
_status_broadcast_at: dict[str, float] = {}


def _load_run_pipeline():
    """Import log generator lazily with a clear Codespaces path error."""
    try:
        from simulation.main import run_pipeline
    except ModuleNotFoundError as error:
        raise ModuleNotFoundError(
            "Cannot import simulation.main. "
            f"Expected package at {SIMULATION_SOURCE_DIR / 'simulation'}. "
            "In Codespaces either keep backend/simulation/src on the branch, "
            "or set SOC_SIMULATION_ROOT to the folder that contains src/simulation "
            "(example: export SOC_SIMULATION_ROOT=\"$WORKSPACE/backend/simulation\"). "
            "Unset a bad SOC_SIMULATION_ROOT with: unset SOC_SIMULATION_ROOT"
        ) from error
    return run_pipeline


@dataclass
class SimulationRuntime:
    scenario_id: str
    mode: str
    run_id: str
    started_at: str
    started_monotonic: float
    duration_seconds: int
    phase: dict[str, Any]
    status: str = "running"
    stopped_at: str | None = None
    stopped_elapsed: int | None = None
    task: asyncio.Task[None] | None = None
    phase_number: int | None = None
    paused: bool = False


_runtimes: dict[str, SimulationRuntime] = {}


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8-sig") as file:
        return json.load(file)


def _sync_story_into_simulation(scenario_id: str) -> None:
    """Keep logs-team scenario package aligned with story-team files.

    Story team owns: scenario.json, questions.json, hints.json, evidence_selectors.json
    Logs team owns: scenario_config.json (+ generator/output)
    """
    story_dir = SCENARIOS_DIR / scenario_id
    sim_dir = SIMULATION_SCENARIOS_DIR / scenario_id
    if not story_dir.is_dir():
        raise KeyError(f"Unknown scenario: {scenario_id}")
    # SOC-IDS-001 logs pack is authored in the simulation folder and only read.
    if scenario_id == "SOC-IDS-001":
        return
    sim_dir.mkdir(parents=True, exist_ok=True)
    for name in (
        "scenario.json",
        "questions.json",
        "hints.json",
        "evidence_selectors.json",
    ):
        source = story_dir / name
        target = sim_dir / name
        if not source.is_file():
            continue
        if target.is_file():
            try:
                if _read_json(source) == _read_json(target):
                    continue
            except (OSError, ValueError):
                pass
        shutil.copy2(source, target)


def _artifact_roots(scenario_id: str) -> list[Path]:
    """Prefer integrated backend/output, then Pratiksha simulation/output."""
    from app.core.config import ROOT_DIR

    candidates = [
        ROOT_DIR / "output" / scenario_id,
        OUTPUT_DIR / scenario_id,
        PIPELINE_ROOT / "output" / scenario_id,
    ]
    ordered: list[Path] = []
    seen: set[str] = set()
    for path in candidates:
        key = str(path.resolve()) if path.exists() else str(path)
        if key in seen:
            continue
        seen.add(key)
        ordered.append(path)
    return ordered


def _resolve_artifact_dir(scenario_id: str) -> Path:
    for path in _artifact_roots(scenario_id):
        if (
            (path / "events.jsonl").is_file()
            and (path / "evaluator_events.json").is_file()
            and (path / "phase-01.json").is_file()
        ):
            return path
    return _artifact_roots(scenario_id)[0]


def _ensure_artifacts(scenario_id: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    scenario_directory(scenario_id)
    _sync_story_into_simulation(scenario_id)
    output_dir = _resolve_artifact_dir(scenario_id)
    event_path = output_dir / "events.jsonl"
    evaluator_path = output_dir / "evaluator_events.json"
    phase_path = output_dir / "phase-01.json"
    if not event_path.exists() or not evaluator_path.exists() or not phase_path.exists():
        # SOC-IDS-001: dynamically re-merge Nagasai questions + Pratiksha phase packs.
        # Do not call Windows/AI/WEB run_pipeline (would wipe kill-chain telemetry).
        if scenario_id == "SOC-IDS-001":
            from app.services.ids_assemble_service import assemble_soc_ids

            assemble_soc_ids()
            output_dir = _resolve_artifact_dir(scenario_id)
            event_path = output_dir / "events.jsonl"
            evaluator_path = output_dir / "evaluator_events.json"
            phase_path = output_dir / "phase-01.json"
            if not event_path.exists():
                raise RuntimeError(
                    "SOC-IDS-001 assemble failed. Check Nagasai/Pratiksha folders."
                )
        else:
            result = _load_run_pipeline()(
                scenario_id=scenario_id, base_dir=PIPELINE_ROOT
            )
            if result != 0:
                raise RuntimeError(f"Event generation failed for {scenario_id}")
            output_dir = _resolve_artifact_dir(scenario_id)
            event_path = output_dir / "events.jsonl"
            evaluator_path = output_dir / "evaluator_events.json"
            phase_path = output_dir / "phase-01.json"

    events: list[dict[str, Any]] = []
    with event_path.open("r", encoding="utf-8-sig") as file:
        for line in file:
            if line.strip():
                item = json.loads(line)
                item.setdefault("id", item.get("event_id", f"{scenario_id}-{len(events) + 1}"))
                events.append(item)
    evaluator_events = _read_json(evaluator_path)
    phase = _read_json(phase_path)

    attacker_phase_path = ATTACKER_SCENARIOS_DIR / scenario_id / "phase-01.json"
    attacker_phase_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(phase_path, attacker_phase_path)
    phase = _read_json(attacker_phase_path)
    if not isinstance(evaluator_events, list) or not isinstance(phase.get("events"), list):
        raise ValueError(f"Invalid generated artifacts for {scenario_id}")
    state.events[scenario_id] = events
    state.evaluator_events[scenario_id] = evaluator_events
    state.visible_events.setdefault(scenario_id, [])
    state.event_arrivals.setdefault(scenario_id, [])
    return events, evaluator_events, phase


def ensure_event_data(scenario_id: str) -> list[dict[str, Any]]:
    if scenario_id not in state.events:
        from app.db.catalog import db_events, publish_scenario
        from app.db.client import supabase_enabled

        if supabase_enabled():
            stored = db_events(scenario_id)
            if stored:
                state.events[scenario_id] = stored
                state.evaluator_events.setdefault(scenario_id, stored)
                state.visible_events.setdefault(scenario_id, [])
                state.event_arrivals.setdefault(scenario_id, [])
                return stored
        events = _ensure_artifacts(scenario_id)[0]
        if supabase_enabled():
            try:
                publish_scenario(scenario_id, events)
            except Exception:
                pass
        return events
    return state.events[scenario_id]


def _normalize_eval_log(event: dict[str, Any]) -> dict[str, Any]:
    """Flatten nested data fields so evidence selectors can grade answers."""
    row = dict(event)
    data = row.get("data") if isinstance(row.get("data"), dict) else {}
    if row.get("hostname") and not row.get("host"):
        row["host"] = row["hostname"]
    if data.get("host") and not row.get("host"):
        row["host"] = data["host"]
    for key in (
        "username",
        "process_name",
        "parent_process_name",
        "parent_process_id",
        "source_ip",
        "destination_ip",
        "destination_port",
        "source_port",
        "command_line",
        "file_path",
        "query_text",
        "auth_package",
        "action",
    ):
        if row.get(key) is None and data.get(key) is not None:
            row[key] = data[key]
    # Keep nested data for selectors that check data_obj.
    merged = dict(data)
    for key, value in row.items():
        if key != "data" and value is not None:
            merged.setdefault(key, value)
    row["data"] = merged
    return row


def evaluator_event_data(scenario_id: str) -> list[dict[str, Any]]:
    """Return evaluation logs with fields required by evidence_selectors.

    Prefer the full events catalog — slim evaluator_events.json only carries
    ids/messages and cannot satisfy host/process/user answer extraction.
    """
    ensure_event_data(scenario_id)
    full = list(state.events.get(scenario_id) or [])
    if full:
        return [_normalize_eval_log(event) for event in full]
    slim = list(state.evaluator_events.get(scenario_id) or [])
    return [_normalize_eval_log(event) for event in slim]


def events_for_api(scenario_id: str) -> list[dict[str, Any]]:
    """Return only logs revealed by the live phase replay for the active ops phase.

    Participants see an empty SIEM until Ops Command starts a phase. Events then
    appear in kill-chain order (Initial Access → Recon → Execution → Exfil)
    as the attacker progression bar advances. Never mixes other phases' logs.
    """
    from app.services.ops_service import get_ops_state

    ensure_event_data(scenario_id)
    visible = list(state.visible_events.get(scenario_id) or [])
    active_phase = int(get_ops_state(scenario_id).get("activePhase") or 1)
    runtime = _runtimes.get(scenario_id)
    phase_number = (
        runtime.phase_number
        if runtime is not None and runtime.phase_number is not None
        else active_phase
    )
    return [
        event
        for event in visible
        if _event_belongs_to_phase(event, phase_number)
    ]


def _elapsed(runtime: SimulationRuntime) -> int:
    if runtime.status == "running":
        return min(
            runtime.duration_seconds,
            max(0, int(time.monotonic() - runtime.started_monotonic)),
        )
    if runtime.stopped_elapsed is not None:
        return runtime.stopped_elapsed
    return runtime.duration_seconds if runtime.status == "completed" else 0


ATTACKER_STAGES = (
    "Initial Access",
    "Recon",
    "Execution",
    "Exfiltration",
)

# Pratiksha Analyst Console kill-chain tags → progression bar index.
_SUBPHASE_INDEX = {
    "INITIAL_ACCESS": 0,
    "INITIAL ACCESS": 0,
    "RECON": 1,
    "RECONNAISSANCE": 1,
    "EXECUTION": 2,
    "EXFILTRATION": 3,
    "EXFIL": 3,
}


def _stage_for_percentage(percentage: float) -> tuple[int, str]:
    bounded = max(0.0, min(100.0, percentage))
    if bounded >= 75:
        return 3, ATTACKER_STAGES[3]
    if bounded >= 50:
        return 2, ATTACKER_STAGES[2]
    if bounded >= 25:
        return 1, ATTACKER_STAGES[1]
    return 0, ATTACKER_STAGES[0]


def _subphase_index(value: object) -> int | None:
    raw = str(value or "").strip().upper().replace("-", "_").replace(" ", "_")
    if not raw:
        return None
    if raw in _SUBPHASE_INDEX:
        return _SUBPHASE_INDEX[raw]
    for key, index in _SUBPHASE_INDEX.items():
        if key.replace(" ", "_") in raw or key in raw:
            return index
    return None


def _stage_from_visible_events(
    visible: list[dict[str, Any]],
    *,
    active_phase: int,
) -> tuple[int, str] | None:
    """Derive kill-chain stage from Pratiksha subphase tags on live events."""
    furthest = -1
    for event in visible:
        if not _event_belongs_to_phase(event, active_phase):
            continue
        sub = event.get("subphase_id") or event.get("subphase_title")
        if not sub and isinstance(event.get("data"), dict):
            sub = event["data"].get("subphase_id") or event["data"].get(
                "subphase_title"
            )
        index = _subphase_index(sub)
        if index is not None and index > furthest:
            furthest = index
    if furthest < 0:
        return None
    return furthest, ATTACKER_STAGES[furthest]


ROBOTIC_AVATAR_URL = "/robotic-avatar.svg"


def _resolve_avatar_url(participant_id: str | None) -> str:
    """Use the participant photo when set; otherwise the robotic default."""
    if not participant_id:
        return ROBOTIC_AVATAR_URL
    participant = state.participants.get(participant_id)
    if participant is None:
        return ROBOTIC_AVATAR_URL
    avatar = (participant.avatar_url or "").strip()
    if not avatar:
        return ROBOTIC_AVATAR_URL
    if avatar.startswith(("http://", "https://", "data:image/", "/")):
        return avatar
    return ROBOTIC_AVATAR_URL


def _phase_token_match(phase_id: object, phase_number: int) -> bool:
    """Strict PHASE-XX match — never treat PHASE-10 as PHASE-1."""
    import re

    text = str(phase_id or "").strip().upper()
    if not text:
        return False
    match = re.search(r"PHASE[-_\s]?0*(\d+)", text)
    if match:
        try:
            return int(match.group(1)) == phase_number
        except ValueError:
            return False
    return False


def _event_id_phase_number(event_id: object) -> int | None:
    """SOC-IDS-001 EVT ranges: 01xx→1, 10xx→2, 20xx→3, 30xx→4, 40xx→5."""
    import re

    text = str(event_id or "").upper()
    match = re.search(r"EVT-(\d+)", text)
    if not match:
        return None
    try:
        number = int(match.group(1))
    except ValueError:
        return None
    if 100 <= number < 200:
        return 1
    if 1000 <= number < 2000:
        return 2
    if 2000 <= number < 3000:
        return 3
    if 3000 <= number < 4000:
        return 4
    if 4000 <= number < 5000:
        return 5
    return None


def _event_belongs_to_phase(event: dict[str, Any], phase_number: int) -> bool:
    if _phase_token_match(event.get("phase_id"), phase_number):
        return True
    eid_phase = _event_id_phase_number(
        event.get("event_id") or event.get("id")
    )
    return eid_phase == phase_number


def _filter_phase_events(
    events: list[dict[str, Any]], phase_number: int
) -> list[dict[str, Any]]:
    """Return only events for this ops phase — never fall back to the full catalog."""
    return [
        event
        for event in events
        if _event_belongs_to_phase(event, phase_number)
    ]


def _event_subphase_value(event: dict[str, Any]) -> object:
    sub = event.get("subphase_id") or event.get("subphase_title")
    if not sub and isinstance(event.get("data"), dict):
        sub = event["data"].get("subphase_id") or event["data"].get(
            "subphase_title"
        )
    return sub


def _sort_kill_chain(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Initial Access → Recon → Execution → Exfiltration, then sequence."""

    def key(item: dict[str, Any]) -> tuple[int, int]:
        stage = _subphase_index(_event_subphase_value(item))
        seq = item.get("sequence")
        try:
            seq_n = int(seq) if seq is not None else 0
        except (TypeError, ValueError):
            seq_n = 0
        return (stage if stage is not None else 99, seq_n)

    return sorted(events, key=key)


def _assign_kill_chain_offsets(
    events: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Space logs into bar bands: IA 0-25%, Recon 25-50%, Exec 50-75%, Exfil 75-100%."""
    ordered = _sort_kill_chain(events)
    stage_count = len(ATTACKER_STAGES)
    buckets: list[list[dict[str, Any]]] = [[] for _ in range(stage_count)]
    leftovers: list[dict[str, Any]] = []
    for event in ordered:
        index = _subphase_index(_event_subphase_value(event))
        if index is None:
            leftovers.append(dict(event))
        else:
            buckets[index].append(dict(event))

    # Keep fixed 4 bar landmarks even when a subphase has 0 events.
    plan: list[dict[str, Any]] = []
    for stage_index, bucket in enumerate(buckets):
        if not bucket:
            continue
        start = stage_index / stage_count
        end = (stage_index + 1) / stage_count
        span = end - start
        count = len(bucket)
        for item_index, event in enumerate(bucket):
            if count <= 1:
                offset = start
            else:
                # Stay inside the band so the next stage does not start early.
                offset = start + span * (item_index / count)
            event["offset"] = round(min(end - 1e-6, max(start, offset)), 6)
            plan.append(event)

    if leftovers:
        # Untagged rows trail the last emitted stage band.
        base = plan[-1]["offset"] if plan else 0.0
        remain = max(1e-6, 1.0 - base)
        for item_index, event in enumerate(leftovers):
            event["offset"] = round(
                base + remain * ((item_index + 1) / (len(leftovers) + 1)),
                6,
            )
            plan.append(event)

    if not plan:
        return []
    # Ensure final event can reach the end of the replay window.
    plan[-1]["offset"] = 1.0
    return plan


def attacker_progress(
    scenario_id: str = DEFAULT_SCENARIO_ID,
    participant_id: str | None = None,
) -> dict[str, Any]:
    """Authoritative attacker progression for the UI progress bar.

    Starts at Initial Access / 0% until Ops reveals live events. Progress is
    derived only from emitted logs for the active ops phase (not the full
    catalog, ops clock, or completed-phase floors).
    """
    from app.services.ops_service import get_ops_state

    runtime = _runtimes.get(scenario_id)
    ops = get_ops_state(scenario_id)
    active_phase = int(ops.get("activePhase") or 1)
    visible_all = state.visible_events.get(scenario_id) or []
    visible = [
        event
        for event in visible_all
        if _phase_token_match(event.get("phase_id"), active_phase)
    ]

    planned_source: list[dict[str, Any]] = []
    if runtime is not None and isinstance(runtime.phase.get("events"), list):
        planned_source = list(runtime.phase.get("events") or [])
    else:
        try:
            _, _, phase = _ensure_artifacts(scenario_id)
            planned_source = _filter_phase_events(
                list(phase.get("events") or []), active_phase
            )
        except Exception:
            planned_source = []

    planned_source = _sort_kill_chain(
        _filter_phase_events(planned_source, active_phase)
    )

    planned_tasks: list[dict[str, Any]] = []
    completed_task_ids: set[str] = set()
    for index, item in enumerate(planned_source):
        event_id = str(item.get("event_id") or item.get("id") or f"task-{index + 1}")
        label = (
            item.get("message")
            or item.get("event_type")
            or item.get("description")
            or f"Attacker task {index + 1}"
        )
        planned_tasks.append(
            {
                "id": event_id,
                "label": str(label),
                "order": index + 1,
                "subphase_id": item.get("subphase_id"),
                "completed": False,
            }
        )

    for event in visible:
        event_id = str(event.get("event_id") or event.get("id") or "")
        if event_id:
            completed_task_ids.add(event_id)

    for task in planned_tasks:
        task["completed"] = task["id"] in completed_task_ids

    total_tasks = len(planned_tasks)
    completed_tasks = sum(1 for task in planned_tasks if task["completed"])

    # Idle / not started: pin to Initial Access at 0%.
    phase_runtime = (ops.get("phases") or {}).get(str(active_phase)) or {}
    phase_status = str(phase_runtime.get("status") or "IDLE")
    sim_running = bool(runtime and runtime.status == "running")
    if (
        completed_tasks == 0
        and not visible
        and phase_status in ("IDLE", "PAUSED")
        and not sim_running
    ):
        percentage = 0.0
        stage_index = 0
        stage_label = ATTACKER_STAGES[0]
    else:
        # Bar bands mirror emit bands: IA 0-25, Recon 25-50, Exec 50-75, Exfil 75-100.
        stage_count = len(ATTACKER_STAGES)
        planned_by_stage = [0] * stage_count
        done_by_stage = [0] * stage_count
        for task in planned_tasks:
            index = _subphase_index(task.get("subphase_id"))
            if index is None:
                continue
            planned_by_stage[index] += 1
            if task.get("completed"):
                done_by_stage[index] += 1

        furthest = -1
        for event in visible:
            index = _subphase_index(_event_subphase_value(event))
            if index is not None and index > furthest:
                furthest = index

        if furthest < 0:
            percentage = 0.0
            stage_index = 0
            stage_label = ATTACKER_STAGES[0]
        else:
            stage_index = furthest
            stage_label = ATTACKER_STAGES[stage_index]
            stage_span = 100.0 / stage_count
            stage_floor = stage_index * stage_span
            planned_here = max(1, planned_by_stage[stage_index])
            done_here = min(planned_here, done_by_stage[stage_index])
            within = done_here / planned_here
            percentage = stage_floor + stage_span * within

        if phase_status == "COMPLETED" and total_tasks and completed_tasks >= total_tasks:
            percentage = 100.0
            stage_index = len(ATTACKER_STAGES) - 1
            stage_label = ATTACKER_STAGES[stage_index]
        elif (
            runtime is not None
            and runtime.status == "completed"
            and completed_tasks >= total_tasks
            and total_tasks > 0
        ):
            percentage = 100.0
            stage_index = len(ATTACKER_STAGES) - 1
            stage_label = ATTACKER_STAGES[stage_index]

        percentage = round(max(0.0, min(100.0, percentage)), 2)

    avatar_url = _resolve_avatar_url(participant_id)
    return {
        "scenario_id": scenario_id,
        "participant_id": participant_id,
        "percentage": percentage,
        "avatar_position": percentage,
        "avatar_url": avatar_url,
        "avatar_source": (
            "participant" if avatar_url != ROBOTIC_AVATAR_URL else "robotic"
        ),
        "stage_index": stage_index,
        "stage_label": stage_label,
        "completed_tasks": completed_tasks,
        "total_tasks": total_tasks,
        "tasks": planned_tasks,
        "active_phase": active_phase,
        "status": (
            "locked"
            if ops.get("globalLocked")
            else (
                runtime.status
                if runtime is not None
                else ("idle" if completed_tasks == 0 else phase_status.lower())
            )
        ),
        "server_time": iso_now(),
    }


def _invalidate_simulation_status(scenario_id: str) -> None:
    cache_delete_prefix(f"simstatus:{scenario_id}")


def simulation_status(scenario_id: str = DEFAULT_SCENARIO_ID) -> dict[str, Any]:
    """Authoritative simulation snapshot.

    Short TTL cache collapses stampede polls from hundreds of arena tabs.
    """
    from app.services.ops_service import get_ops_state

    runtime = _runtimes.get(scenario_id)
    # Include run/status/elapsed/ops phase so the clock and phase stay fresh.
    elapsed_bucket = 0
    status_key = "idle"
    if runtime is not None:
        elapsed_bucket = _elapsed(runtime) // 1
        status_key = runtime.status
    active_phase = int(get_ops_state(scenario_id).get("activePhase") or 1)
    cache_key = (
        f"simstatus:{scenario_id}:{status_key}:{elapsed_bucket}:{active_phase}"
    )

    def _build() -> dict[str, Any]:
        return _simulation_status_uncached(scenario_id)

    return cached(cache_key, 0.75, _build)


def _simulation_status_uncached(scenario_id: str) -> dict[str, Any]:
    from app.services.ops_service import get_ops_state
    from app.services.phase_intelligence_service import (
        active_phase_view,
        get_scenario_phases,
    )

    scenario = get_scenario(scenario_id)
    runtime = _runtimes.get(scenario_id)
    questions = question_definitions(scenario_id)
    progress = attacker_progress(scenario_id)
    phase_plan = get_scenario_phases(scenario_id)
    phase_count = int(phase_plan.get("phase_count") or 1)
    ops = get_ops_state(scenario_id)
    active_id = int(ops.get("activePhase") or 1)
    intel = active_phase_view(scenario_id, active_id) or {}

    if runtime is None:
        return {
            "scenario_id": scenario_id,
            "scenario_name": scenario["name"],
            "status": "idle",
            "mode": "normal",
            "phase_count": phase_count,
            "question_count": len(questions),
            "total_points": scenario["total_points"],
            "current_phase": None,
            "next_phase": None,
            "phases": phase_plan.get("phases") or [],
            "elapsed_seconds": 0,
            "duration_seconds": 0,
            "progress_percentage": progress["percentage"],
            "attacker_progress": progress,
            "server_time": iso_now(),
            "raw": {"scenario_id": scenario_id, "status": "idle"},
        }
    elapsed = _elapsed(runtime)
    percent = min(100.0, elapsed * 100.0 / runtime.duration_seconds)
    phase_status = runtime.status
    current_phase = {
        "id": intel.get("phase_id")
        or runtime.phase.get("phase_id", f"PHASE-{active_id:02d}"),
        "name": intel.get("name")
        or runtime.phase.get("phase_name", f"Phase {active_id}"),
        "description": intel.get("summary")
        or runtime.phase.get("description", ""),
        "objectives": intel.get("objectives") or [],
        "question_ids": intel.get("question_ids")
        or [question["id"] for question in questions],
        "index": int(intel.get("id") or active_id),
        "total_phases": phase_count,
        "started_at": runtime.started_at,
        "duration_seconds": runtime.duration_seconds,
        "elapsed_seconds": elapsed,
        "remaining_seconds": max(0, runtime.duration_seconds - elapsed),
        "progress_percentage": percent,
        "status": phase_status,
        "mitre": intel.get("mitre"),
    }
    next_phase = None
    for phase in phase_plan.get("phases") or []:
        if int(phase.get("id") or 0) == active_id + 1:
            next_phase = {
                "id": str(phase.get("phase_id") or f"PHASE-{active_id + 1:02d}"),
                "name": str(phase.get("name") or f"Phase {active_id + 1}"),
                "description": str(phase.get("summary") or ""),
                "objectives": list(phase.get("objectives") or []),
                "question_ids": list(phase.get("question_ids") or []),
                "index": int(phase.get("id") or active_id + 1),
                "total_phases": phase_count,
                "duration_seconds": int(phase.get("duration_seconds") or 900),
            }
            break
    return {
        "scenario_id": scenario_id,
        "scenario_name": scenario["name"],
        "status": runtime.status,
        "mode": runtime.mode,
        "run_id": runtime.run_id,
        "started_at": runtime.started_at,
        "stopped_at": runtime.stopped_at,
        "phase_count": phase_count,
        "question_count": len(questions),
        "total_points": scenario["total_points"],
        "current_phase": current_phase,
        "next_phase": next_phase,
        "phases": phase_plan.get("phases") or [],
        "elapsed_seconds": elapsed,
        "duration_seconds": runtime.duration_seconds,
        "progress_percentage": progress["percentage"],
        "attacker_progress": progress,
        "server_time": iso_now(),
        "raw": {
            "scenario_id": scenario_id,
            "run_id": runtime.run_id,
            "status": runtime.status,
            "mode": runtime.mode,
            "event_count": len(state.visible_events.get(scenario_id, [])),
            "attacker_progress": progress,
            "active_phase": active_id,
        },
    }


async def _emit_simulation(scenario_id: str, *, force: bool = False) -> None:
    """Publish simulation + attacker snapshots, throttled under load."""
    now = time.monotonic()
    last = _status_broadcast_at.get(scenario_id, 0.0)
    if not force and (now - last) < _STATUS_BROADCAST_MIN_INTERVAL_S:
        return
    _status_broadcast_at[scenario_id] = now
    _invalidate_simulation_status(scenario_id)
    status = simulation_status(scenario_id)
    await publish(scenario_id, "simulation", status)
    attacker = status.get("attacker_progress")
    if isinstance(attacker, dict):
        await publish(scenario_id, "attacker", attacker)
    else:
        await publish(scenario_id, "attacker", attacker_progress(scenario_id))


def _build_phase_plan(
    scenario_id: str,
    *,
    phase_number: int | None = None,
) -> dict[str, Any]:
    """Build a kill-chain ordered replay plan for one ops phase (or all)."""
    event_records, _, base_phase = _ensure_artifacts(scenario_id)
    # Prefer full catalog (has reliable subphase tags) over chronological plan rows.
    if phase_number is not None:
        catalog = _filter_phase_events(list(event_records), phase_number)
        plan_rows = _filter_phase_events(
            list(base_phase.get("events") or []), phase_number
        )
        by_id = {
            str(item.get("event_id") or item.get("id")): item for item in catalog
        }
        source_events: list[dict[str, Any]] = []
        seen: set[str] = set()
        for item in catalog or plan_rows:
            event_id = str(item.get("event_id") or item.get("id") or "")
            full = by_id.get(event_id, item)
            merged = {**full, **item} if item is not full else dict(full)
            # Catalog wins for subphase tags so bar/log order stays correct.
            if full.get("subphase_id"):
                merged["subphase_id"] = full.get("subphase_id")
            if full.get("subphase_title"):
                merged["subphase_title"] = full.get("subphase_title")
            key = event_id or str(len(source_events))
            if key in seen:
                continue
            seen.add(key)
            source_events.append(merged)
    else:
        source_events = list(base_phase.get("events") or event_records)

    banded = _assign_kill_chain_offsets(source_events)
    plan_events: list[dict[str, Any]] = []
    for index, event in enumerate(banded):
        plan_events.append(
            {
                **event,
                "event_id": event.get("event_id")
                or event.get("id")
                or f"EVT-{index + 1:04d}",
                "phase_id": event.get("phase_id")
                or (
                    f"PHASE-{phase_number:02d}"
                    if phase_number is not None
                    else base_phase.get("phase_id", "PHASE-01")
                ),
                "subphase_id": event.get("subphase_id"),
                "subphase_title": event.get("subphase_title"),
                "sequence": index + 1,
            }
        )

    phase_id = (
        f"PHASE-{phase_number:02d}"
        if phase_number is not None
        else str(base_phase.get("phase_id") or "PHASE-01")
    )
    return {
        "scenario_id": scenario_id,
        "phase_id": phase_id,
        "phase_name": f"{phase_id} kill-chain replay",
        "description": (
            "Initial Access → Recon → Execution → Exfiltration logs for the "
            "active ops phase."
        ),
        "subphases": list(ATTACKER_STAGES),
        "events": plan_events,
    }


async def _replay(runtime: SimulationRuntime) -> None:
    scenario_id = runtime.scenario_id
    event_records, _, _ = _ensure_artifacts(scenario_id)
    records_by_event_id = {
        str(record.get("event_id") or record.get("id")): record
        for record in event_records
        if record.get("event_id") is not None or record.get("id") is not None
    }
    phase = runtime.phase
    phase_events = sorted(
        phase.get("events") or [],
        key=lambda item: float(item.get("offset", 0.0)),
    )
    # Fresh phase start: only show this phase's revealed logs.
    state.visible_events[scenario_id] = []
    state.event_arrivals[scenario_id] = []
    previous_offset = 0.0
    try:
        total = len(phase_events)
        for index, phase_event in enumerate(phase_events):
            offset = max(0.0, min(1.0, float(phase_event.get("offset", 0.0))))
            delay = max(0.0, (offset - previous_offset) * runtime.duration_seconds)
            if delay:
                await asyncio.sleep(delay)
            # Honor ops global break lock + explicit pause.
            while is_globally_locked(scenario_id) or runtime.paused:
                await asyncio.sleep(0.5)
            previous_offset = offset
            event_id = str(phase_event.get("event_id", ""))
            expected_phase = runtime.phase_number
            # Hard skip any plan row that belongs to another ops phase.
            if expected_phase is not None and not _event_belongs_to_phase(
                phase_event, expected_phase
            ):
                continue
            event = records_by_event_id.get(event_id)
            phase_token = (
                f"PHASE-{expected_phase:02d}"
                if expected_phase is not None
                else str(
                    phase_event.get("phase_id")
                    or phase.get("phase_id")
                    or "PHASE-01"
                )
            )
            if event is None:
                event = {
                    **phase_event,
                    "id": f"{scenario_id}-{runtime.run_id}-{index + 1}",
                    "scenario_id": scenario_id,
                    "phase_id": phase_token,
                    "timestamp": iso_now(),
                    "sequence": index + 1,
                }
            else:
                event = dict(event)
                event.setdefault("id", f"{scenario_id}-{runtime.run_id}-{index + 1}")
                # Always stamp the active ops phase — never keep a foreign phase_id.
                event["phase_id"] = phase_token
            if expected_phase is not None and not _event_belongs_to_phase(
                event, expected_phase
            ):
                continue
            # Keep kill-chain tags on the live feed row.
            if phase_event.get("subphase_id"):
                event["subphase_id"] = phase_event.get("subphase_id")
            if phase_event.get("subphase_title"):
                event["subphase_title"] = phase_event.get("subphase_title")
            event["timestamp"] = iso_now()
            event["sequence"] = index + 1
            state.visible_events[scenario_id].append(event)
            state.event_arrivals[scenario_id].append(iso_now())
            # Always stream the concrete log line; throttle bulky status frames.
            await publish(scenario_id, "event", event)
            is_last = index + 1 >= total
            await _emit_simulation(scenario_id, force=is_last)
            # Yield to the event loop so 500 SSE writes stay responsive.
            if index % 5 == 0:
                await asyncio.sleep(0)
        runtime.status = "completed"
        runtime.stopped_at = iso_now()
        runtime.stopped_elapsed = runtime.duration_seconds
        await _emit_simulation(scenario_id, force=True)
        await publish(scenario_id, "progress", {"scenario_id": scenario_id})
    except asyncio.CancelledError:
        raise


async def start_simulation(
    scenario_id: str = DEFAULT_SCENARIO_ID,
    mode: str = "normal",
    *,
    phase_number: int | None = None,
    duration_seconds: int | None = None,
    force_restart: bool = False,
) -> dict[str, Any]:
    scenario_directory(scenario_id)
    existing = _runtimes.get(scenario_id)
    if (
        existing
        and existing.status == "running"
        and not force_restart
        and phase_number is None
    ):
        return simulation_status(scenario_id)
    if existing and existing.status == "running" and (force_restart or phase_number is not None):
        await stop_simulation(scenario_id)

    # Always rebuild IDS from live Nagasai/Pratiksha folders before replay.
    if scenario_id == "SOC-IDS-001":
        from app.services.ids_assemble_service import assemble_soc_ids

        await asyncio.to_thread(assemble_soc_ids)
        invalidate_scenario_caches(scenario_id)

    if phase_number is not None:
        phase = await asyncio.to_thread(
            _build_phase_plan, scenario_id, phase_number=phase_number
        )
    else:
        _, _, phase = await asyncio.to_thread(_ensure_artifacts, scenario_id)

    _invalidate_simulation_status(scenario_id)
    if duration_seconds is not None and duration_seconds > 0:
        duration = int(duration_seconds)
    else:
        duration = (
            DEMO_DURATION_SECONDS if mode == "demo" else NORMAL_DURATION_SECONDS
        )
    runtime = SimulationRuntime(
        scenario_id=scenario_id,
        mode=mode,
        run_id=str(uuid.uuid4()),
        started_at=iso_now(),
        started_monotonic=time.monotonic(),
        duration_seconds=duration,
        phase=phase,
        phase_number=phase_number,
    )
    _runtimes[scenario_id] = runtime
    state.visible_events[scenario_id] = []
    state.event_arrivals[scenario_id] = []
    runtime.task = asyncio.create_task(_replay(runtime))
    await _emit_simulation(scenario_id)
    return simulation_status(scenario_id)


def _replay_duration_for_phase(
    scenario_id: str, phase_number: int, event_count: int
) -> int:
    """Pace logs to the PDF phase window (timestamp span), not the full ops timer.

    Ops competition clocks stay long; SIEM + attacker bar advance across the
    synthetic incident window so Initial Access → Recon → Execution → Exfil
    appear in sequence during the phase.
    """
    from datetime import datetime

    try:
        records, _, _ = _ensure_artifacts(scenario_id)
        phase_events = _filter_phase_events(list(records), phase_number)
        stamps: list[datetime] = []
        for event in phase_events:
            raw = str(event.get("timestamp") or "").replace("Z", "+00:00")
            if not raw:
                continue
            try:
                stamps.append(datetime.fromisoformat(raw))
            except ValueError:
                continue
        if len(stamps) >= 2:
            span = max(1, int((max(stamps) - min(stamps)).total_seconds()))
            # Keep a readable floor/ceiling for arena UX.
            return max(60, min(360, span))
    except Exception:
        pass

    from app.services.phase_intelligence_service import _DEFAULT_LOG_DELAY_MS

    delay_ms = int(_DEFAULT_LOG_DELAY_MS.get(phase_number, 2000))
    paced = max(1, event_count) * delay_ms // 1000
    return max(60, min(360, paced))


async def start_phase_simulation(
    scenario_id: str, phase_number: int
) -> dict[str, Any]:
    """Ops Command start: replay one phase from Initial Access at 0%."""
    plan = await asyncio.to_thread(
        _build_phase_plan, scenario_id, phase_number=phase_number
    )
    event_count = len(plan.get("events") or [])
    duration = _replay_duration_for_phase(scenario_id, phase_number, event_count)
    return await start_simulation(
        scenario_id,
        "normal",
        phase_number=phase_number,
        duration_seconds=duration,
        force_restart=True,
    )


def pause_phase_simulation(scenario_id: str = DEFAULT_SCENARIO_ID) -> None:
    runtime = _runtimes.get(scenario_id)
    if runtime and runtime.status == "running":
        runtime.paused = True


def resume_phase_simulation(scenario_id: str = DEFAULT_SCENARIO_ID) -> None:
    runtime = _runtimes.get(scenario_id)
    if runtime and runtime.status == "running":
        runtime.paused = False


def can_resume_phase_simulation(
    scenario_id: str, phase_number: int
) -> bool:
    runtime = _runtimes.get(scenario_id)
    return bool(
        runtime
        and runtime.status == "running"
        and runtime.paused
        and runtime.phase_number == phase_number
    )


async def clear_visible_events(scenario_id: str = DEFAULT_SCENARIO_ID) -> None:
    state.visible_events[scenario_id] = []
    state.event_arrivals[scenario_id] = []
    _invalidate_simulation_status(scenario_id)
    await _emit_simulation(scenario_id, force=True)


async def stop_simulation(scenario_id: str = DEFAULT_SCENARIO_ID) -> dict[str, Any]:
    scenario_directory(scenario_id)
    runtime = _runtimes.get(scenario_id)
    if runtime is not None and runtime.status == "running":
        runtime.stopped_elapsed = _elapsed(runtime)
        runtime.status = "stopped"
        runtime.stopped_at = iso_now()
        if runtime.task and not runtime.task.done():
            runtime.task.cancel()
            try:
                await runtime.task
            except asyncio.CancelledError:
                pass
        await _emit_simulation(scenario_id)
        await publish(scenario_id, "progress", {"scenario_id": scenario_id})
    return simulation_status(scenario_id)


def attacker_status(scenario_id: str) -> dict[str, Any]:
    runtime = _runtimes.get(scenario_id)
    running = bool(runtime and runtime.status == "running")
    output_path = OUTPUT_DIR / scenario_id / "events.jsonl"
    return {
        "status": "running" if running else (
            runtime.status if runtime else "idle"
        ),
        "running": running,
        "pid": os.getpid() if running else None,
        "started_at": runtime.started_at if runtime else None,
        "stopped_at": runtime.stopped_at if runtime else None,
        "last_exit_code": 0 if runtime and runtime.status == "completed" else None,
        "last_error": None,
        "log_path": str(output_path),
        "api_url": API_BASE_URL,
    }


def active_runtime(scenario_id: str) -> SimulationRuntime | None:
    return _runtimes.get(scenario_id)
