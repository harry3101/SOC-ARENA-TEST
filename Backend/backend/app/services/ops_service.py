"""Authoritative ops orchestration: global lock + five-phase runtimes.

Frontend Ops Command and Arena both read/write this state. Changes are
published on the SSE `ops` channel so every console stays in sync across
ports/browsers.
"""

from __future__ import annotations

import copy
import time
from typing import Any, Literal

from app.core.config import DEFAULT_SCENARIO_ID
from app.db.client import get_supabase, supabase_enabled
from app.stream import publish

PhaseStatus = Literal["IDLE", "RUNNING", "PAUSED", "COMPLETED"]
PhaseAction = Literal["start", "pause", "resume", "restart", "complete"]

PHASE_DURATIONS: dict[int, int] = {
    1: 1200,
    2: 1200,
    3: 1200,
    4: 1200,
    5: 1200,
}
PHASE_IDS = tuple(PHASE_DURATIONS.keys())


def _now_ms() -> int:
    return int(time.time() * 1000)


def _default_phases(now: int | None = None) -> dict[str, dict[str, Any]]:
    stamp = now if now is not None else _now_ms()
    return {
        str(phase_id): {
            "status": "IDLE",
            "remainingSeconds": duration,
            "updatedAt": stamp,
        }
        for phase_id, duration in PHASE_DURATIONS.items()
    }


def _default_welcome_gate() -> dict[str, Any]:
    return {
        "enabled": False,
        "startsAt": None,
    }


def _default_finish_gate() -> dict[str, Any]:
    return {
        "enabled": False,
        "finishedAt": None,
        "reportFile": None,
        "participantCount": 0,
    }


def _normalize_finish_gate(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        return _default_finish_gate()
    enabled = raw.get("enabled") is True
    finished_raw = raw.get("finishedAt", raw.get("finished_at"))
    finished_at: int | None = None
    if finished_raw is not None:
        try:
            parsed = int(float(finished_raw))
            if parsed > 0:
                finished_at = parsed
        except (TypeError, ValueError):
            finished_at = None
    report_raw = raw.get("reportFile", raw.get("report_file"))
    report_file = str(report_raw).strip() if isinstance(report_raw, str) and str(report_raw).strip() else None
    count_raw = raw.get("participantCount", raw.get("participant_count", 0))
    try:
        participant_count = max(0, int(count_raw or 0))
    except (TypeError, ValueError):
        participant_count = 0
    return {
        "enabled": enabled,
        "finishedAt": finished_at,
        "reportFile": report_file,
        "participantCount": participant_count,
    }


def _normalize_welcome_gate(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        return _default_welcome_gate()
    enabled = raw.get("enabled") is True
    starts_at_raw = raw.get("startsAt", raw.get("starts_at"))
    starts_at: int | None = None
    if starts_at_raw is not None:
        try:
            parsed = int(float(starts_at_raw))
            if parsed > 0:
                starts_at = parsed
        except (TypeError, ValueError):
            starts_at = None
    return {
        "enabled": enabled,
        "startsAt": starts_at,
    }


def _default_state(now: int | None = None) -> dict[str, Any]:
    stamp = now if now is not None else _now_ms()
    return {
        "version": 1,
        "revision": 1,
        "updatedAt": stamp,
        "activePhase": 1,
        "globalLocked": False,
        "lockedPhase": None,
        "welcomeGate": _default_welcome_gate(),
        "finishGate": _default_finish_gate(),
        "sessionEpoch": 2,
        "phases": _default_phases(stamp),
        "participantOverrides": {},
    }


_states: dict[str, dict[str, Any]] = {}


def _clone(state: dict[str, Any]) -> dict[str, Any]:
    return copy.deepcopy(state)


def _remaining_at(runtime: dict[str, Any], now: int) -> float:
    remaining = float(runtime.get("remainingSeconds") or 0)
    if runtime.get("status") != "RUNNING":
        return max(0.0, remaining)
    updated_at = int(runtime.get("updatedAt") or now)
    return max(0.0, remaining - (now - updated_at) / 1000.0)


def _normalize_loaded(payload: dict[str, Any] | None) -> dict[str, Any]:
    base = _default_state()
    if not payload:
        return base

    phases_raw = payload.get("phases")
    phases = _default_phases()
    if isinstance(phases_raw, dict):
        for phase_id in PHASE_IDS:
            key = str(phase_id)
            item = phases_raw.get(key) or phases_raw.get(phase_id)
            if not isinstance(item, dict):
                continue
            status = item.get("status")
            if status not in ("IDLE", "RUNNING", "PAUSED", "COMPLETED"):
                status = phases[key]["status"]
            remaining = item.get("remainingSeconds", phases[key]["remainingSeconds"])
            try:
                remaining_value = max(0, int(float(remaining)))
            except (TypeError, ValueError):
                remaining_value = phases[key]["remainingSeconds"]
            updated_at = item.get("updatedAt", phases[key]["updatedAt"])
            try:
                updated_value = int(float(updated_at))
            except (TypeError, ValueError):
                updated_value = phases[key]["updatedAt"]
            phases[key] = {
                "status": status,
                "remainingSeconds": remaining_value,
                "updatedAt": updated_value,
            }
    elif isinstance(phases_raw, list):
        # Supabase seed shape compatibility
        for item in phases_raw:
            if not isinstance(item, dict):
                continue
            phase_id = item.get("id") or item.get("phase_id")
            if phase_id is None:
                continue
            key = str(phase_id).replace("PHASE-", "").lstrip("0") or str(phase_id)
            if key not in phases:
                continue
            status = item.get("status", phases[key]["status"])
            if status not in ("IDLE", "RUNNING", "PAUSED", "COMPLETED"):
                status = phases[key]["status"]
            phases[key] = {
                "status": status,
                "remainingSeconds": int(
                    item.get("remainingSeconds", phases[key]["remainingSeconds"])
                ),
                "updatedAt": int(item.get("updatedAt", phases[key]["updatedAt"])),
            }

    overrides: dict[str, Any] = {}
    raw_overrides = payload.get("participantOverrides") or {}
    if isinstance(raw_overrides, dict):
        overrides = copy.deepcopy(raw_overrides)

    blocked = payload.get("blocked_participant_ids") or payload.get(
        "blockedParticipantIds"
    )
    if isinstance(blocked, list):
        for participant_id in blocked:
            if not isinstance(participant_id, str) or not participant_id:
                continue
            existing = overrides.get(participant_id) or {}
            overrides[participant_id] = {
                **existing,
                "accountStatus": "BLOCKED",
            }

    active_phase = payload.get("activePhase", 1)
    try:
        active_phase_value = int(active_phase)
    except (TypeError, ValueError):
        active_phase_value = 1
    if active_phase_value not in PHASE_IDS:
        active_phase_value = 1

    locked_phase = payload.get("lockedPhase")
    locked_phase_value: int | None
    try:
        locked_phase_value = (
            int(locked_phase) if locked_phase is not None else None
        )
    except (TypeError, ValueError):
        locked_phase_value = None
    if locked_phase_value not in PHASE_IDS:
        locked_phase_value = None

    revision = payload.get("revision", 1)
    try:
        revision_value = max(1, int(revision))
    except (TypeError, ValueError):
        revision_value = 1

    updated_at = payload.get("updatedAt") or payload.get("updated_at")
    try:
        updated_value = int(float(updated_at)) if updated_at is not None else _now_ms()
    except (TypeError, ValueError):
        updated_value = _now_ms()

    global_locked = bool(
        payload.get("globalLocked", payload.get("global_lock", False))
    )

    raw_epoch = payload.get("sessionEpoch", payload.get("session_epoch", 2))
    try:
        session_epoch_value = max(2, int(raw_epoch or 2))
    except (TypeError, ValueError):
        session_epoch_value = 2

    return {
        "version": 1,
        "revision": revision_value,
        "updatedAt": updated_value,
        "activePhase": active_phase_value,
        "globalLocked": global_locked,
        "lockedPhase": locked_phase_value,
        "welcomeGate": _normalize_welcome_gate(
            payload.get("welcomeGate") or payload.get("welcome_gate")
        ),
        "finishGate": _normalize_finish_gate(
            payload.get("finishGate") or payload.get("finish_gate")
        ),
        "sessionEpoch": session_epoch_value,
        "phases": phases,
        "participantOverrides": overrides,
    }


def _load_from_supabase(scenario_id: str) -> dict[str, Any] | None:
    if not supabase_enabled():
        return None
    try:
        client = get_supabase()
        assert client is not None
        rows = (
            client.table("ops_state")
            .select("*")
            .eq("scenario_id", scenario_id)
            .limit(1)
            .execute()
            .data
            or []
        )
        if not rows:
            return None
        row = rows[0]
        # Prefer dedicated full-state JSON column when present.
        state_blob = row.get("state")
        if isinstance(state_blob, dict) and state_blob.get("phases"):
            return _normalize_loaded(state_blob)

        phases_value = row.get("phases")
        if isinstance(phases_value, dict) and "globalLocked" in phases_value:
            return _normalize_loaded(phases_value)
        if isinstance(phases_value, dict) and "phases" in phases_value:
            return _normalize_loaded(phases_value)

        payload = {
            "globalLocked": bool(row.get("global_lock")),
            "phases": phases_value or [],
            "blocked_participant_ids": row.get("blocked_participant_ids") or [],
            "updatedAt": row.get("updated_at"),
            "revision": row.get("revision") or 1,
            "activePhase": row.get("active_phase") or 1,
            "lockedPhase": row.get("locked_phase"),
            "participantOverrides": {},
        }
        return _normalize_loaded(payload)
    except Exception:
        return None


def _sync_blocked_participants(state: dict[str, Any]) -> None:
    """Mirror ops block flags onto the participants table when DB is enabled."""
    if not supabase_enabled():
        return
    try:
        from app.services.state import state as arena_state

        overrides = state.get("participantOverrides") or {}
        blocked_ids: list[str] = []
        active_ids: list[str] = []
        for participant_id, meta in overrides.items():
            if not isinstance(participant_id, str) or not participant_id:
                continue
            if not isinstance(meta, dict):
                continue
            status = meta.get("accountStatus")
            if status == "BLOCKED":
                blocked_ids.append(participant_id)
                participant = arena_state.ensure_participant(participant_id)
                participant.status = "blocked"
            elif status == "ACTIVE":
                current = arena_state.participants.get(participant_id)
                if current and current.status == "blocked":
                    active_ids.append(participant_id)
                    current.status = "active"
        client = get_supabase()
        if client is None:
            return
        if blocked_ids:
            client.table("participants").update({"status": "blocked"}).in_(
                "participant_id", blocked_ids
            ).execute()
        if active_ids:
            client.table("participants").update({"status": "active"}).in_(
                "participant_id", active_ids
            ).execute()
    except Exception:
        pass


def _persist_supabase(
    scenario_id: str,
    state: dict[str, Any],
    *,
    action: str | None = None,
    detail: dict[str, Any] | None = None,
) -> None:
    if not supabase_enabled():
        return
    try:
        from app.db.repository import arena_repository

        client = get_supabase()
        assert client is not None
        arena_repository.ensure_scenario(scenario_id)
        blocked = [
            participant_id
            for participant_id, meta in (state.get("participantOverrides") or {}).items()
            if isinstance(meta, dict) and meta.get("accountStatus") == "BLOCKED"
        ]
        client.table("ops_state").upsert(
            {
                "scenario_id": scenario_id,
                "global_lock": bool(state.get("globalLocked")),
                "phases": state.get("phases") or {},
                "state": state,
                "blocked_participant_ids": blocked,
                "revision": int(state.get("revision") or 1),
                "active_phase": int(state.get("activePhase") or 1),
                "locked_phase": state.get("lockedPhase"),
            }
        ).execute()
        _sync_blocked_participants(state)
        if action:
            try:
                client.table("ops_commands").insert(
                    {
                        "scenario_id": scenario_id,
                        "action": action,
                        "actor_id": "ops-command",
                        "detail": detail or {},
                    }
                ).execute()
            except Exception:
                # Older schemas without ops_commands still accept audit_logs.
                client.table("audit_logs").insert(
                    {
                        "actor_type": "admin",
                        "actor_id": "ops-command",
                        "action": action,
                        "scenario_id": scenario_id,
                        "detail": detail or {},
                    }
                ).execute()
    except Exception:
        # Persistence is best-effort; in-memory + SSE remain authoritative for the run.
        pass


def _state_from_ops_row(row: dict[str, Any]) -> dict[str, Any] | None:
    """Normalize one ops_state row without a second round-trip."""
    state_blob = row.get("state")
    if isinstance(state_blob, dict) and state_blob.get("phases"):
        return _normalize_loaded(state_blob)

    phases_value = row.get("phases")
    if isinstance(phases_value, dict) and "globalLocked" in phases_value:
        return _normalize_loaded(phases_value)
    if isinstance(phases_value, dict) and "phases" in phases_value:
        return _normalize_loaded(phases_value)

    payload = {
        "globalLocked": bool(row.get("global_lock")),
        "phases": phases_value or [],
        "blocked_participant_ids": row.get("blocked_participant_ids") or [],
        "updatedAt": row.get("updated_at"),
        "revision": row.get("revision") or 1,
        "activePhase": row.get("active_phase") or 1,
        "lockedPhase": row.get("locked_phase"),
        "participantOverrides": {},
    }
    return _normalize_loaded(payload)


def hydrate_ops_from_database() -> int:
    """Load all ops_state rows in one query (no per-scenario N+1)."""
    if not supabase_enabled():
        return 0
    try:
        client = get_supabase()
        assert client is not None
        rows = client.table("ops_state").select("*").execute().data or []
        loaded = 0
        for row in rows:
            if not isinstance(row, dict):
                continue
            scenario_id = row.get("scenario_id")
            if not isinstance(scenario_id, str) or not scenario_id:
                continue
            state = _state_from_ops_row(row)
            if state is None:
                continue
            _states[scenario_id] = state
            loaded += 1
        return loaded
    except Exception:
        return 0


def get_ops_state(scenario_id: str = DEFAULT_SCENARIO_ID) -> dict[str, Any]:
    cached = _states.get(scenario_id)
    if cached is not None:
        return _clone(cached)

    loaded = _load_from_supabase(scenario_id)
    state = loaded if loaded is not None else _default_state()
    _states[scenario_id] = state
    return _clone(state)


def phase_clock(
    scenario_id: str, phase_id: int
) -> tuple[str, float]:
    """Live phase status and remaining seconds for unlock checks."""
    state = get_ops_state(scenario_id)
    runtime = (state.get("phases") or {}).get(str(phase_id)) or {}
    status = str(runtime.get("status") or "IDLE")
    return status, _remaining_at(runtime, _now_ms())


def is_globally_locked(scenario_id: str = DEFAULT_SCENARIO_ID) -> bool:
    return bool(get_ops_state(scenario_id).get("globalLocked"))


def welcome_gate_status(scenario_id: str = DEFAULT_SCENARIO_ID) -> dict[str, Any]:
    """Return authoritative welcome-gate state & whether login is blocked."""
    state = get_ops_state(scenario_id)
    gate = _normalize_welcome_gate(state.get("welcomeGate"))
    enabled = bool(gate["enabled"])
    starts_at = gate["startsAt"]
    now = _now_ms()
    if enabled and starts_at is not None and now >= starts_at:
        # Countdown elapsed — gate automatically opens.
        return {
            "enabled": False,
            "active": False,
            "startsAt": starts_at,
            "remainingSeconds": 0,
        }
    remaining_seconds = (
        max(0, int((starts_at - now + 999) // 1000))
        if enabled and starts_at is not None
        else None
    )
    return {
        "enabled": enabled,
        "active": enabled,
        "startsAt": starts_at,
        "remainingSeconds": remaining_seconds,
    }


def is_welcome_gate_active(scenario_id: str = DEFAULT_SCENARIO_ID) -> bool:
    return bool(welcome_gate_status(scenario_id)["active"])


async def force_logout_all(scenario_id: str) -> dict[str, Any]:
    """Bump sessionEpoch so every open participant browser logs out immediately."""

    def updater(current: dict[str, Any]) -> dict[str, Any]:
        current_epoch = max(2, int(current.get("sessionEpoch") or 2))
        return {
            **current,
            "sessionEpoch": current_epoch + 1,
        }

    return await _commit(
        scenario_id,
        updater,
        action="ops.logout_all",
        detail={},
    )


def is_finish_gate_active(scenario_id: str = DEFAULT_SCENARIO_ID) -> bool:
    gate = _normalize_finish_gate(get_ops_state(scenario_id).get("finishGate"))
    return bool(gate["enabled"])


async def set_finish_gate(
    scenario_id: str,
    enabled: bool,
) -> dict[str, Any]:
    report_meta: dict[str, Any] | None = None
    if enabled:
        # Record distinct timestamped rankings file at the moment admin clicks Finish.
        from app.services.finish_report_service import record_final_standings

        try:
            report_meta = record_final_standings(scenario_id)
        except Exception:
            report_meta = None

    def updater(current: dict[str, Any]) -> dict[str, Any]:
        now = _now_ms()
        existing_finish = _normalize_finish_gate(current.get("finishGate"))
        if not enabled:
            return {
                **current,
                "finishGate": {
                    **existing_finish,
                    "enabled": False,
                },
            }

        phases = copy.deepcopy(current["phases"])
        for phase_id in PHASE_IDS:
            key = str(phase_id)
            runtime = phases[key]
            if runtime.get("status") == "RUNNING":
                phases[key] = {
                    "status": "PAUSED",
                    "remainingSeconds": int(
                        max(0, round(_remaining_at(runtime, now)))
                    ),
                    "updatedAt": now,
                }

        return {
            **current,
            "phases": phases,
            "welcomeGate": {"enabled": False, "startsAt": None},
            "finishGate": {
                "enabled": True,
                "finishedAt": now,
                "reportFile": (
                    report_meta["reportFile"]
                    if report_meta
                    else existing_finish["reportFile"]
                ),
                "participantCount": (
                    report_meta["participantCount"]
                    if report_meta
                    else existing_finish["participantCount"]
                ),
            },
        }

    result = await _commit(
        scenario_id,
        updater,
        action="ops.finish.enable" if enabled else "ops.finish.reopen",
        detail={
            "enabled": enabled,
            "reportFile": report_meta["reportFile"] if report_meta else None,
            "participantCount": (
                report_meta["participantCount"] if report_meta else None
            ),
        },
    )

    if enabled:
        try:
            from app.services.simulation_service import stop_simulation

            await stop_simulation(scenario_id)
        except Exception:
            pass

    return result


async def set_welcome_gate(
    scenario_id: str,
    enabled: bool,
    *,
    starts_at_ms: int | None = None,
    duration_minutes: float | None = None,
) -> dict[str, Any]:
    def updater(current: dict[str, Any]) -> dict[str, Any]:
        if not enabled:
            return {
                **current,
                "welcomeGate": {"enabled": False, "startsAt": None},
            }
        now = _now_ms()
        resolved_starts_at: int | None = None
        if starts_at_ms is not None and starts_at_ms > now:
            resolved_starts_at = int(starts_at_ms)
        elif duration_minutes is not None and duration_minutes > 0:
            resolved_starts_at = int(now + round(duration_minutes * 60_000))
        return {
            **current,
            "welcomeGate": {
                "enabled": True,
                "startsAt": resolved_starts_at,
            },
        }

    return await _commit(
        scenario_id,
        updater,
        action="ops.welcome.open" if enabled else "ops.welcome.close",
        detail={
            "enabled": enabled,
            "startsAt": starts_at_ms,
            "durationMinutes": duration_minutes,
        },
    )


def is_participant_blocked(
    scenario_id: str, participant_id: str
) -> bool:
    state = get_ops_state(scenario_id)
    overrides = state.get("participantOverrides") or {}
    meta = overrides.get(participant_id) or {}
    return isinstance(meta, dict) and meta.get("accountStatus") == "BLOCKED"


async def _commit(
    scenario_id: str,
    updater,
    *,
    action: str | None = None,
    detail: dict[str, Any] | None = None,
) -> dict[str, Any]:
    current = get_ops_state(scenario_id)
    updated = updater(_clone(current))
    if updated is current:
        return _clone(current)

    now = _now_ms()
    next_state = {
        **updated,
        "version": 1,
        "revision": int(current.get("revision") or 0) + 1,
        "updatedAt": now,
    }
    _states[scenario_id] = next_state
    _persist_supabase(
        scenario_id,
        next_state,
        action=action,
        detail=detail,
    )
    await publish(scenario_id, "ops", _clone(next_state))
    # Keep attacker progression bar authoritative with ops phase changes.
    try:
        from app.core.cache import cache_delete_prefix
        from app.services.simulation_service import attacker_progress

        cache_delete_prefix(f"simstatus:{scenario_id}")
        await publish(scenario_id, "attacker", attacker_progress(scenario_id))
    except Exception:
        pass
    return _clone(next_state)


def _set_phase_running(
    phases: dict[str, dict[str, Any]],
    phase_id: int,
    now: int,
    *,
    restart: bool = False,
) -> None:
    key = str(phase_id)
    runtime = phases.get(key) or {
        "status": "IDLE",
        "remainingSeconds": PHASE_DURATIONS[phase_id],
        "updatedAt": now,
    }
    remaining = _remaining_at(runtime, now)
    if restart or runtime.get("status") == "COMPLETED" or remaining <= 0:
        remaining = PHASE_DURATIONS[phase_id]
    phases[key] = {
        "status": "RUNNING",
        "remainingSeconds": int(max(0, round(remaining))),
        "updatedAt": now,
    }


async def set_global_lock(
    scenario_id: str, locked: bool
) -> dict[str, Any]:
    def updater(current: dict[str, Any]) -> dict[str, Any]:
        if bool(current.get("globalLocked")) == locked:
            return current
        now = _now_ms()
        phases = copy.deepcopy(current["phases"])

        if locked:
            running_id = None
            for phase_id in PHASE_IDS:
                key = str(phase_id)
                runtime = phases[key]
                if runtime.get("status") == "RUNNING":
                    running_id = phase_id
                    phases[key] = {
                        "status": "PAUSED",
                        "remainingSeconds": int(
                            max(0, round(_remaining_at(runtime, now)))
                        ),
                        "updatedAt": now,
                    }
            return {
                **current,
                "globalLocked": True,
                "lockedPhase": running_id,
                "phases": phases,
            }

        resume_id = current.get("lockedPhase")
        if isinstance(resume_id, int) and resume_id in PHASE_IDS:
            key = str(resume_id)
            runtime = phases[key]
            remaining = int(runtime.get("remainingSeconds") or 0)
            phases[key] = {
                "status": "RUNNING",
                "remainingSeconds": remaining
                if remaining > 0
                else PHASE_DURATIONS[resume_id],
                "updatedAt": now,
            }
            return {
                **current,
                "globalLocked": False,
                "lockedPhase": None,
                "phases": phases,
                "activePhase": resume_id,
            }

        return {
            **current,
            "globalLocked": False,
            "lockedPhase": None,
            "phases": phases,
        }

    return await _commit(
        scenario_id,
        updater,
        action="ops.lock" if locked else "ops.unlock",
        detail={"locked": locked},
    )


async def apply_phase_action(
    scenario_id: str, phase_id: int, action: PhaseAction
) -> dict[str, Any]:
    if phase_id not in PHASE_IDS:
        raise KeyError(f"Unknown phase_id: {phase_id}")

    def updater(current: dict[str, Any]) -> dict[str, Any]:
        now = _now_ms()
        phases = copy.deepcopy(current["phases"])
        key = str(phase_id)
        runtime = phases[key]

        if action in ("start", "resume"):
            for other_id in PHASE_IDS:
                other_key = str(other_id)
                other = phases[other_key]
                if other_id != phase_id and other.get("status") == "RUNNING":
                    phases[other_key] = {
                        "status": "PAUSED",
                        "remainingSeconds": int(
                            max(0, round(_remaining_at(other, now)))
                        ),
                        "updatedAt": now,
                    }
            _set_phase_running(phases, phase_id, now, restart=False)
            return {
                **current,
                "activePhase": phase_id,
                "phases": phases,
                "lockedPhase": phase_id if current.get("globalLocked") else None,
            }

        if action == "restart":
            # Reset phase clock to full duration and return to IDLE so the
            # operator explicitly clicks Start to begin streaming again.
            phases[key] = {
                "status": "IDLE",
                "remainingSeconds": PHASE_DURATIONS[phase_id],
                "updatedAt": now,
            }
            return {
                **current,
                "activePhase": phase_id,
                "lockedPhase": None
                if current.get("lockedPhase") == phase_id
                else current.get("lockedPhase"),
                "phases": phases,
            }

        if action == "pause":
            if runtime.get("status") != "RUNNING":
                return current
            return {
                **current,
                "lockedPhase": None
                if current.get("lockedPhase") == phase_id
                else current.get("lockedPhase"),
                "phases": {
                    **phases,
                    key: {
                        "status": "PAUSED",
                        "remainingSeconds": int(
                            max(0, round(_remaining_at(runtime, now)))
                        ),
                        "updatedAt": now,
                    },
                },
            }

        # complete
        return {
            **current,
            "lockedPhase": None
            if current.get("lockedPhase") == phase_id
            else current.get("lockedPhase"),
            "phases": {
                **phases,
                key: {
                    "status": "COMPLETED",
                    "remainingSeconds": 0,
                    "updatedAt": now,
                },
            },
        }

    result = await _commit(
        scenario_id,
        updater,
        action=f"ops.phase.{action}",
        detail={"phase_id": phase_id, "action": action},
    )

    # Drive SIEM + attacker bar from Ops Command phase controls.
    try:
        from app.services.simulation_service import (
            can_resume_phase_simulation,
            clear_visible_events,
            pause_phase_simulation,
            resume_phase_simulation,
            start_phase_simulation,
            stop_simulation,
        )

        if action == "start":
            await start_phase_simulation(scenario_id, phase_id)
        elif action == "restart":
            try:
                await stop_simulation(scenario_id)
            finally:
                await clear_visible_events(scenario_id)
            # Save the current leaderboard snapshot BEFORE clearing answers so
            # admins can download it anytime from Manage Team.
            from app.db.repository import arena_repository
            from app.services.finish_report_service import record_final_standings
            from app.services.question_scoring import phase_number_for_question
            from app.services.scenario_service import question_definitions
            from app.services.state import state as arena_state

            snapshot_file: str | None = None
            try:
                snap = record_final_standings(
                    scenario_id,
                    reason="reset",
                    label=f"PHASE-{phase_id:02d}",
                )
                snapshot_file = snap.get("reportFile")
            except Exception:
                snapshot_file = None

            phase_qids = [
                str(q["id"])
                for q in question_definitions(scenario_id)
                if phase_number_for_question(q) == phase_id
                or str(q.get("id") or "").upper().startswith(f"P{phase_id:02d}-")
            ]
            if phase_qids:
                arena_repository.reset_phase_progress(
                    arena_state, scenario_id, phase_qids
                )
            await publish(
                scenario_id,
                "progress",
                {
                    "scenario_id": scenario_id,
                    "phase_id": phase_id,
                    "action": "phase_reset",
                    "cleared_questions": len(phase_qids),
                    "snapshot_file": snapshot_file,
                },
            )
        elif action == "resume":
            if can_resume_phase_simulation(scenario_id, phase_id):
                resume_phase_simulation(scenario_id)
            else:
                await start_phase_simulation(scenario_id, phase_id)
        elif action == "pause":
            pause_phase_simulation(scenario_id)
        elif action == "complete":
            await stop_simulation(scenario_id)
    except Exception:
        # Ops state already committed; sim failures must not roll it back.
        pass

    return result


async def reset_ops_state(scenario_id: str) -> dict[str, Any]:
    def updater(_current: dict[str, Any]) -> dict[str, Any]:
        return _default_state()

    result = await _commit(
        scenario_id,
        updater,
        action="ops.reset",
        detail={},
    )
    try:
        from app.db.repository import arena_repository
        from app.services.finish_report_service import record_final_standings
        from app.services.simulation_service import (
            clear_visible_events,
            stop_simulation,
        )
        from app.services.state import state as arena_state

        try:
            record_final_standings(scenario_id, reason="reset", label="ALL")
        except Exception:
            pass
        await stop_simulation(scenario_id)
        await clear_visible_events(scenario_id)
        arena_repository.reset_all_progress(arena_state, scenario_id)
        await publish(
            scenario_id,
            "progress",
            {"scenario_id": scenario_id, "action": "full_reset"},
        )
    except Exception:
        pass
    return result


async def set_participant_block(
    scenario_id: str, participant_id: str, blocked: bool
) -> dict[str, Any]:
    def updater(current: dict[str, Any]) -> dict[str, Any]:
        overrides = copy.deepcopy(current.get("participantOverrides") or {})
        existing = overrides.get(participant_id) or {}
        overrides[participant_id] = {
            **existing,
            "accountStatus": "BLOCKED" if blocked else "ACTIVE",
            "addedAt": existing.get("addedAt")
            or time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        return {**current, "participantOverrides": overrides}

    return await _commit(
        scenario_id,
        updater,
        action="ops.block" if blocked else "ops.unblock",
        detail={"participant_id": participant_id, "blocked": blocked},
    )


async def put_ops_state(
    scenario_id: str, payload: dict[str, Any]
) -> dict[str, Any]:
    """Replace ops state from a trusted client snapshot (optional sync path)."""
    normalized = _normalize_loaded(payload)

    def updater(_current: dict[str, Any]) -> dict[str, Any]:
        return normalized

    return await _commit(
        scenario_id,
        updater,
        action="ops.put",
        detail={"revision": normalized.get("revision")},
    )
