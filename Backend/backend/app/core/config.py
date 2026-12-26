from pathlib import Path
import os
import sys

try:
    from dotenv import load_dotenv
except ImportError:  # optional for bare local runs without python-dotenv
    load_dotenv = None  # type: ignore[assignment]

# backend package root (folder that contains app/, scenarios/, simulation/)
ROOT_DIR = Path(__file__).resolve().parents[2]

if load_dotenv is not None:
    load_dotenv(ROOT_DIR / ".env")


def _existing_dir(*candidates: Path) -> Path | None:
    for candidate in candidates:
        try:
            path = candidate.resolve()
        except OSError:
            continue
        if path.is_dir():
            return path
    return None


def _resolve_story_root() -> Path:
    """Prefer story team folder; fall back to bundled backend scenarios."""
    env = os.environ.get("SOC_STORY_ROOT")
    if env:
        return Path(env).resolve()

    # Prefer integrated backend scenarios (Nagasai+Pratiksha merge target).
    if (ROOT_DIR / "scenarios").is_dir():
        return ROOT_DIR

    # Nagasai authored scenarios (questions / story)
    nagasai = _existing_dir(
        ROOT_DIR.parent.parent / "SOC-ARENA-feature-nagasai-scenario",
        ROOT_DIR.parent / "SOC-ARENA-feature-nagasai-scenario",
    )
    if nagasai is not None and (nagasai / "scenarios").is_dir():
        return nagasai

    # Legacy monorepo story folder
    team_story = _existing_dir(
        ROOT_DIR.parent.parent / "soc_arena" / "soc arena",
        ROOT_DIR.parent / "soc_arena" / "soc arena",
    )
    if team_story is not None and (team_story / "scenarios").is_dir():
        return team_story

    return ROOT_DIR


def _is_usable_simulation_root(path: Path) -> bool:
    """True when path has importable simulation package at src/simulation."""
    package = path / "src" / "simulation"
    return package.is_dir() and (
        (package / "main.py").is_file() or (package / "__init__.py").is_file()
    )


def _simulation_layout_from(root: Path) -> tuple[Path, Path, Path, Path]:
    return (
        root,
        root / "output",
        root / "src",
        root / "scenarios" if (root / "scenarios").is_dir() else ROOT_DIR / "scenarios",
    )


def _resolve_simulation_layout() -> tuple[Path, Path, Path, Path]:
    """Return simulation_root, output_dir, source_dir, scenarios_dir."""
    env = (os.environ.get("SOC_SIMULATION_ROOT") or "").strip()
    if env:
        configured = Path(env).expanduser().resolve()
        if _is_usable_simulation_root(configured):
            return _simulation_layout_from(configured)
        print(
            f"[soc-arena] SOC_SIMULATION_ROOT={configured} has no src/simulation; "
            "falling back to auto-detect",
            flush=True,
        )

    candidates = (
        # Pratiksha logs / simulation package
        ROOT_DIR.parent.parent
        / "SOC-ARENA-feature-prathiksha-simulation"
        / "simulation",
        ROOT_DIR.parent / "SOC-ARENA-feature-prathiksha-simulation" / "simulation",
        ROOT_DIR.parent.parent / "soc-simulation" / "simulation",
        ROOT_DIR.parent / "soc-simulation" / "simulation",
        ROOT_DIR.parent / "simulation",
        ROOT_DIR / "simulation",
    )
    for candidate in candidates:
        resolved = _existing_dir(candidate)
        if resolved is not None and _is_usable_simulation_root(resolved):
            return _simulation_layout_from(resolved)

    return _simulation_layout_from(ROOT_DIR / "simulation")


STORY_ROOT = _resolve_story_root()
(
    SIMULATION_ROOT,
    OUTPUT_DIR,
    SIMULATION_SOURCE_DIR,
    SIMULATION_SCENARIOS_DIR,
) = _resolve_simulation_layout()

# run_pipeline expects config/, scenarios/, output/ under one base dir
PIPELINE_ROOT = (
    SIMULATION_ROOT
    if (SIMULATION_ROOT / "scenarios").is_dir() and (SIMULATION_ROOT / "config").is_dir()
    else ROOT_DIR
)

SCENARIOS_DIR = STORY_ROOT / "scenarios"
SCHEMAS_DIR = (
    STORY_ROOT / "schemas"
    if (STORY_ROOT / "schemas").is_dir()
    else ROOT_DIR / "schemas"
)
ATTACKER_SCENARIOS_DIR = ROOT_DIR / "attacker" / "scenarios"

# v2.7 simulator / evaluator canonical read-only paths for SOC-IDS-001.
# Source logs are never modified by the simulator or stream endpoints.
_DEFAULT_IDS_PHASES_DIR = (
    ROOT_DIR / "scenarios" / "SOC-IDS-001" / "sources" / "pratiksha" / "phases"
)
_DEFAULT_IDS_EVIDENCE_ROOT = (
    ROOT_DIR / "scenarios" / "SOC-IDS-001" / "sources" / "pratiksha" / "evidence"
)
SOC_ARENA_PHASES_DIR = Path(
    (os.environ.get("SOC_ARENA_PHASES_DIR") or "").strip()
    or _DEFAULT_IDS_PHASES_DIR
).expanduser().resolve()
SOC_ARENA_LOGS = Path(
    (os.environ.get("SOC_ARENA_LOGS") or "").strip()
    or SOC_ARENA_PHASES_DIR
).expanduser().resolve()
SOC_ARENA_EVIDENCE_ROOT = Path(
    (os.environ.get("SOC_ARENA_EVIDENCE_ROOT") or "").strip()
    or _DEFAULT_IDS_EVIDENCE_ROOT
).expanduser().resolve()

DEFAULT_SCENARIO_ID = (
    os.environ.get("SOC_DEFAULT_SCENARIO_ID") or "SOC-IDS-001"
).strip() or "SOC-IDS-001"
DEFAULT_PARTICIPANT_ID = "analyst-01"
# First two submissions per question are unmarked. Every later attempt
# deducts NEGATIVE_MARK_POINTS, including a late correct solve.
FREE_ATTEMPTS_PER_QUESTION = 2
NEGATIVE_MARK_POINTS = 2
API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000")
# When true (default), backend starts log/question simulation on boot.
AUTO_START_SIMULATION = (
    os.environ.get("SOC_AUTO_START_SIMULATION", "1").strip().lower()
    not in {"0", "false", "no", "off"}
)

# Supabase (optional). When both are set, arena scoring state persists in Postgres.
# Use the service_role key on the backend only — never ship it to the Frontend.
SUPABASE_URL = (
    os.environ.get("SUPABASE_URL")
    or os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
    or ""
).strip().rstrip("/")
# Service role / secret only. Never use the publishable/anon key here.
SUPABASE_SERVICE_ROLE_KEY = (
    os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    or os.environ.get("SUPABASE_SECRET_KEY")
    or ""
).strip()

for source_dir in (ROOT_DIR, STORY_ROOT, SIMULATION_SOURCE_DIR):
    source_path = str(source_dir)
    if source_path not in sys.path:
        sys.path.insert(0, source_path)
