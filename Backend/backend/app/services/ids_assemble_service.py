"""Dynamically assemble SOC-IDS-001 from live Nagasai + Pratiksha folders."""

from __future__ import annotations

import runpy
from pathlib import Path


def _platform_root() -> Path:
    # app/services -> app -> Backend/backend -> Backend -> soc-platform
    return Path(__file__).resolve().parents[4]


def _artifacts_ready(backend: Path) -> bool:
    ids = backend / "output" / "SOC-IDS-001"
    story = backend / "scenarios" / "SOC-IDS-001"
    return all(
        path.is_file()
        for path in (
            ids / "events.jsonl",
            ids / "evaluator_events.json",
            ids / "phase-01.json",
            story / "questions.json",
            story / "answers.json",
        )
    )


def assemble_soc_ids(*, force: bool = False) -> None:
    """Re-run the team-package merge script in-process and drop cached events.

    On deploy hosts, if Nagasai/Pratiksha are briefly unavailable but integrated
    artifacts already exist under Backend/backend, keep serving them (localhost
    parity for Ops Start / grading).
    """
    root = _platform_root()
    backend = root / "Backend" / "backend"
    nagasai = root / "SOC-ARENA-feature-nagasai-scenario" / "scenarios"
    pratiksha = (
        root
        / "SOC-ARENA-feature-prathiksha-simulation"
        / "simulation"
        / "src"
        / "simulation"
    )
    packages_ok = nagasai.is_dir() and pratiksha.is_dir()

    if not force and _artifacts_ready(backend):
        return

    if not packages_ok:
        if not force and _artifacts_ready(backend):
            print(
                "[assemble] Nagasai/Pratiksha packages missing — "
                "using existing Backend/backend SOC-IDS-001 artifacts",
                flush=True,
            )
            return
        missing = []
        if not nagasai.is_dir():
            missing.append(str(nagasai))
        if not pratiksha.is_dir():
            missing.append(str(pratiksha))
        raise FileNotFoundError(
            "SOC-IDS-001 assemble needs Nagasai + Pratiksha packages "
            f"(missing: {', '.join(missing)})"
        )

    script = backend / "scripts" / "integrate_team_packages.py"
    if not script.is_file():
        raise FileNotFoundError(f"Missing integrate script: {script}")
    runpy.run_path(str(script), run_name="__main__")
    try:
        from app.services.scenario_service import invalidate_scenario_caches
        from app.services.state import state

        state.events.pop("SOC-IDS-001", None)
        state.evaluator_events.pop("SOC-IDS-001", None)
        invalidate_scenario_caches("SOC-IDS-001")
    except Exception:
        pass
