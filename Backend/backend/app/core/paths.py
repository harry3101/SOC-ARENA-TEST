"""Path helpers that keep Backend usable in local and remote setups."""

from __future__ import annotations

from pathlib import Path

from app.core.config import (
    DEFAULT_SCENARIO_ID,
    OUTPUT_DIR,
    PIPELINE_ROOT,
    ROOT_DIR,
    SCENARIOS_DIR,
    SIMULATION_SOURCE_DIR,
    STORY_ROOT,
)


def list_scenario_ids() -> list[str]:
    if not SCENARIOS_DIR.is_dir():
        return []
    return sorted(path.name for path in SCENARIOS_DIR.iterdir() if path.is_dir())


def ensure_runtime_dirs() -> None:
    """Create folders Backend needs so missing dirs do not break startup."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT_DIR / "attacker" / "scenarios").mkdir(parents=True, exist_ok=True)
    for scenario_id in list_scenario_ids() or [DEFAULT_SCENARIO_ID]:
        (OUTPUT_DIR / scenario_id).mkdir(parents=True, exist_ok=True)


def runtime_status() -> dict[str, object]:
    scenario_ids = list_scenario_ids()
    return {
        "status": "ok",
        "service": "SOC Arena API",
        "root_dir": str(ROOT_DIR),
        "story_root": str(STORY_ROOT),
        "scenarios_dir": str(SCENARIOS_DIR),
        "scenarios_dir_exists": SCENARIOS_DIR.is_dir(),
        "scenarios": scenario_ids,
        "default_scenario": DEFAULT_SCENARIO_ID,
        "default_scenario_exists": (SCENARIOS_DIR / DEFAULT_SCENARIO_ID).is_dir(),
        "pipeline_root": str(PIPELINE_ROOT),
        "simulation_source_dir": str(SIMULATION_SOURCE_DIR),
        "simulation_source_exists": SIMULATION_SOURCE_DIR.is_dir(),
        "output_dir": str(OUTPUT_DIR),
        "output_dir_exists": OUTPUT_DIR.is_dir(),
        "docs": "/docs",
        "health": "/health",
        "api_index": "/api",
        "example": f"/api/scenarios/{DEFAULT_SCENARIO_ID}",
    }


def available_api_paths() -> list[str]:
    return [
        "GET /",
        "GET /health",
        "GET /api/health",
        "GET /api",
        "GET /api/scenarios",
        "GET /api/scenarios/{scenario_id}",
        "GET /api/questions",
        "GET /api/events",
        "GET /api/simulation/status",
        "POST /api/simulation/start",
        "POST /api/simulation/stop",
        "GET /api/progress",
        "GET /api/leaderboard",
        "GET /api/ops/state",
        "POST /api/ops/lock",
        "POST /api/ops/phase",
        "POST /api/ops/reset",
        "POST /api/ops/block",
        "GET /api/attacker/progress",
        "GET /api/support/overview",
        "GET /api/stream",
        "POST /api/auth/register",
        "POST /api/auth/login",
        "GET /docs",
    ]
