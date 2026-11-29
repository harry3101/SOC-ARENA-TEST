from collections import Counter
from datetime import datetime, timezone
from typing import Any

from app.core.config import (
    API_BASE_URL,
    DEFAULT_PARTICIPANT_ID,
    DEFAULT_SCENARIO_ID,
    OUTPUT_DIR,
)
from app.db.repository import arena_repository
from app.services.leaderboard_service import get_leaderboard
from app.services.progress_service import get_progress
from app.services.scenario_service import get_scenario
from app.services.simulation_service import (
    active_runtime,
    attacker_progress,
    attacker_status,
    ensure_event_data,
    simulation_status,
    start_simulation,
    stop_simulation,
)
from app.services.state import iso_now, state

ROBOTIC_AVATAR_URL = "/robotic-avatar.svg"
_MAX_DATA_AVATAR_CHARS = 350_000


def _validate_avatar_url(avatar_url: str | None) -> str | None:
    if avatar_url is None:
        return None
    value = avatar_url.strip()
    if not value:
        return None
    if value.startswith(("http://", "https://", "/")):
        return value
    if value.startswith("data:image/"):
        if len(value) > _MAX_DATA_AVATAR_CHARS:
            raise ValueError("Avatar image is too large. Use a smaller photo.")
        return value
    raise ValueError(
        "Avatar must be an http(s) URL, site path, or data:image upload."
    )


def _event_summary(scenario_id: str) -> dict[str, Any]:
    runtime = active_runtime(scenario_id)
    if runtime and runtime.status == "running":
        events = state.visible_events.get(scenario_id, [])
    else:
        events = state.visible_events.get(scenario_id) or state.events.get(scenario_id, [])
    severities = Counter(str(event.get("severity", "unknown")) for event in events)
    types = Counter(str(event.get("event_type", "unknown")) for event in events)
    arrivals = state.event_arrivals.get(scenario_id, [])
    cutoff = datetime.now(timezone.utc).timestamp() - 60
    recent = 0
    for arrival in arrivals:
        try:
            timestamp = datetime.fromisoformat(arrival.replace("Z", "+00:00"))
            recent += int(timestamp.timestamp() >= cutoff)
        except ValueError:
            continue
    return {
        "total": len(events),
        "by_severity": dict(severities),
        "by_type": dict(types),
        "last_event_at": (
            arrivals[-1]
            if arrivals
            else events[-1].get("timestamp") if events else None
        ),
        "events_last_minute": recent,
    }


def get_support_overview(scenario_id: str = DEFAULT_SCENARIO_ID) -> dict[str, Any]:
    scenario = get_scenario(scenario_id)
    ensure_event_data(scenario_id)
    state.ensure_participant(
        DEFAULT_PARTICIPANT_ID, "Analyst 01"
    )
    leaderboard = get_leaderboard(scenario_id, DEFAULT_PARTICIPANT_ID)
    participant_entries = []
    for entry in leaderboard["entries"]:
        participant = state.participants[entry["participant_id"]]
        participant_entries.append(
            {
                "rank": entry["rank"],
                "participant_id": participant.participant_id,
                "display_name": participant.display_name,
                "status": participant.status,
                "score": entry["score"],
                "completed_questions": entry["completed_questions"],
                "total_questions": entry["total_questions"],
                "completion_percentage": entry["completion_percentage"],
                "last_submission_at": entry["last_submission_at"],
                "created_at": participant.created_at,
                "terminated_at": participant.terminated_at,
                "is_default": participant.participant_id == DEFAULT_PARTICIPANT_ID,
                "avatar_url": participant.avatar_url,
            }
        )
    event_summary = _event_summary(scenario_id)
    total_submissions = sum(
        len(items)
        for (record_scenario, _), items in state.submissions.items()
        if record_scenario == scenario_id
    )
    total_score = sum(
        sum(int(item["points_awarded"]) for item in items)
        for (record_scenario, _), items in state.submissions.items()
        if record_scenario == scenario_id
    )
    runtime = active_runtime(scenario_id)
    simulation = simulation_status(scenario_id) if runtime else None
    attacker = attacker_status(scenario_id)
    from app.db.status import database_status

    database = database_status()
    if database.get("reachable"):
        db_subsystem = {
            "key": "database",
            "label": "Supabase DB",
            "status": "ready",
            "detail": str(database.get("detail") or "Connected."),
        }
    elif database.get("enabled"):
        db_subsystem = {
            "key": "database",
            "label": "Supabase DB",
            "status": "error",
            "detail": str(database.get("detail") or "Unreachable."),
        }
    else:
        db_subsystem = {
            "key": "database",
            "label": "Supabase DB",
            "status": "degraded",
            "detail": str(
                database.get("detail")
                or "Using in-memory state until .env credentials are set."
            ),
        }
    overview = {
        "scenario_id": scenario_id,
        "scenario_name": scenario["name"],
        "scenario_description": scenario["description"],
        "server_time": iso_now(),
        "simulation": simulation,
        "attacker": attacker,
        "database": database,
        "participants": participant_entries,
        "event_summary": event_summary,
        "subsystems": [
            {"key": "api", "label": "FastAPI", "status": "ready", "detail": "API is accepting requests."},
            db_subsystem,
            {
                "key": "ops",
                "label": "Ops command",
                "status": "ready",
                "detail": (
                    "Lock/phase/block persist in Supabase."
                    if database.get("ops_persisted")
                    else "Lock/phase/block via /api/ops/* (in-memory until DB is connected)."
                ),
            },
            {"key": "simulation", "label": "Simulation", "status": "running" if attacker["running"] else "ready", "detail": "In-process phase replay."},
            {"key": "grading", "label": "Challenge evaluator", "status": "ready", "detail": "Evidence-based answer grading is available."},
            {"key": "stream", "label": "Live stream", "status": "ready", "detail": "Server-Sent Events are available."},
        ],
        "totals": {
            "participants": len(participant_entries),
            "active_participants": sum(item["status"] == "active" for item in participant_entries),
            "terminated_participants": sum(item["status"] == "terminated" for item in participant_entries),
            "total_events": event_summary["total"],
            "total_submissions": total_submissions,
            "total_score_awarded": total_score,
        },
        "raw": {"scenario_id": scenario_id},
    }
    return overview


def get_support_logs(
    scenario_id: str = DEFAULT_SCENARIO_ID, lines: int = 200
) -> dict[str, Any]:
    log_path = OUTPUT_DIR / scenario_id / "events.jsonl"
    existing = log_path.exists()
    content = log_path.read_text(encoding="utf-8-sig").splitlines() if existing else []
    selected = content[-max(1, min(lines, 1000)) :]
    updated_at = (
        datetime.fromtimestamp(log_path.stat().st_mtime, timezone.utc)
        .isoformat()
        .replace("+00:00", "Z")
        if existing
        else None
    )
    return {
        "available": existing,
        "log_path": str(log_path),
        "lines": selected,
        "updated_at": updated_at,
        "attacker": attacker_status(scenario_id),
        "raw": {"scenario_id": scenario_id, "line_count": len(selected)},
    }


async def run_support(scenario_id: str, mode: str) -> dict[str, Any]:
    was_running = bool(
        (runtime := active_runtime(scenario_id)) and runtime.status == "running"
    )
    simulation = await start_simulation(scenario_id, mode)
    return {
        "message": "Simulation and attacker replay are running.",
        "started_simulation": not was_running,
        "started_attacker": not was_running,
        "overview": get_support_overview(scenario_id),
        "raw": {"scenario_id": scenario_id, "run_id": simulation.get("run_id")},
    }


async def stop_support(scenario_id: str) -> dict[str, Any]:
    was_running = bool(
        (runtime := active_runtime(scenario_id)) and runtime.status == "running"
    )
    await stop_simulation(scenario_id)
    return {
        "message": "Simulation and attacker replay stopped.",
        "stopped_simulation": was_running,
        "stopped_attacker": was_running,
        "overview": get_support_overview(scenario_id),
        "raw": {"scenario_id": scenario_id},
    }


def register_participant(
    participant_id: str,
    display_name: str | None,
    scenario_id: str,
    avatar_url: str | None = None,
) -> dict[str, Any]:
    validated_avatar = _validate_avatar_url(avatar_url)
    participant = arena_repository.upsert_participant(
        state,
        participant_id,
        display_name,
        avatar_url=validated_avatar,
    )
    progress = get_progress(scenario_id, participant_id)
    return {
        "participant": {
            "participant_id": participant.participant_id,
            "display_name": participant.display_name,
            "status": participant.status,
            "created_at": participant.created_at,
            "avatar_url": participant.avatar_url,
            "score": progress["total_score"],
        },
        "scenario_id": scenario_id,
        "attacker_progress": attacker_progress(scenario_id, participant_id),
    }


def set_participant_status(participant_id: str, status: str) -> dict[str, Any]:
    participant = arena_repository.set_participant_status(
        state, participant_id, status
    )
    return {
        "participant_id": participant_id,
        "display_name": participant.display_name,
        "status": participant.status,
        "terminated_at": participant.terminated_at,
        "avatar_url": participant.avatar_url,
    }


def set_participant_avatar(
    participant_id: str, avatar_url: str | None, scenario_id: str
) -> dict[str, Any]:
    validated = _validate_avatar_url(avatar_url)
    participant = arena_repository.set_participant_avatar(
        state, participant_id, validated
    )
    from app.services.simulation_service import attacker_progress

    return {
        "participant_id": participant.participant_id,
        "display_name": participant.display_name,
        "avatar_url": participant.avatar_url or ROBOTIC_AVATAR_URL,
        "avatar_source": "participant" if participant.avatar_url else "robotic",
        "attacker_progress": attacker_progress(scenario_id, participant_id),
        "scenario_id": scenario_id,
    }


def reset_participant(participant_id: str, scenario_id: str) -> dict[str, Any]:
    arena_repository.upsert_participant(state, participant_id)
    state.submissions[(scenario_id, participant_id)] = []
    state.completed[(scenario_id, participant_id)] = set()
    try:
        from app.db.client import get_supabase, supabase_enabled

        if supabase_enabled():
            client = get_supabase()
            assert client is not None
            client.table("submissions").delete().eq(
                "scenario_id", scenario_id
            ).eq("participant_id", participant_id).execute()
            client.table("completed_questions").delete().eq(
                "scenario_id", scenario_id
            ).eq("participant_id", participant_id).execute()
    except Exception:
        pass
    return {
        "participant_id": participant_id,
        "scenario_id": scenario_id,
        "progress": get_progress(scenario_id, participant_id),
    }
