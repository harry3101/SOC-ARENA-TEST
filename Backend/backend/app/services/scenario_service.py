import json
from pathlib import Path
from typing import Any

from app.core.cache import cache_delete_prefix, cached
from app.core.config import SCENARIOS_DIR
from app.services.state import state

POINTS_PER_QUESTION = 10


def scenario_directory(scenario_id: str) -> Path:
    directory = (SCENARIOS_DIR / scenario_id).resolve()
    if directory.parent != SCENARIOS_DIR.resolve() or not directory.is_dir():
        raise KeyError(f"Unknown scenario: {scenario_id}")
    return directory


def invalidate_scenario_caches(scenario_id: str | None = None) -> None:
    """Drop cached scenario/question/phase payloads after assemble or edits."""
    if scenario_id:
        cache_delete_prefix(f"scenario:{scenario_id}:")
        cache_delete_prefix(f"phases:{scenario_id}")
        cache_delete_prefix(f"simstatus:{scenario_id}")
    else:
        cache_delete_prefix("scenario:")
        cache_delete_prefix("phases:")
        cache_delete_prefix("simstatus:")


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8-sig") as file:
        return json.load(file)


def _scenario_data(scenario_id: str) -> dict[str, Any]:
    path = scenario_directory(scenario_id) / "scenario.json"
    mtime = path.stat().st_mtime_ns
    return cached(
        f"scenario:{scenario_id}:scenario.json:{mtime}",
        30.0,
        lambda: _read_json(path),
    )


def _questions_data(scenario_id: str) -> list[dict[str, Any]]:
    path = scenario_directory(scenario_id) / "questions.json"
    mtime = path.stat().st_mtime_ns

    def _load() -> list[dict[str, Any]]:
        data = _read_json(path)
        if not isinstance(data, list):
            raise ValueError(f"Invalid questions data for scenario {scenario_id}")
        return data

    return cached(f"scenario:{scenario_id}:questions.json:{mtime}", 30.0, _load)


def _selector_data(scenario_id: str) -> dict[str, dict[str, Any]]:
    selector_path = scenario_directory(scenario_id) / "evidence_selectors.json"
    if not selector_path.is_file():
        # Confidential selectors may be absent in public clones / Codespaces.
        return {}
    mtime = selector_path.stat().st_mtime_ns

    def _load() -> dict[str, dict[str, Any]]:
        entries = _read_json(selector_path)
        if not isinstance(entries, list):
            raise ValueError(f"Invalid evidence selector data for scenario {scenario_id}")
        return {
            entry["question_id"]: entry
            for entry in entries
            if isinstance(entry, dict) and isinstance(entry.get("question_id"), str)
        }

    return cached(
        f"scenario:{scenario_id}:evidence_selectors.json:{mtime}", 30.0, _load
    )


def question_definitions(scenario_id: str) -> list[dict[str, Any]]:
    """Return immutable-ish question templates (caller must copy before mutate)."""
    from app.db.catalog import db_questions
    from app.db.client import supabase_enabled

    if supabase_enabled():
        stored = db_questions(scenario_id)
        if stored:
            return [_score_row(row) for row in stored]

    questions = _questions_data(scenario_id)
    selectors = _selector_data(scenario_id)
    fingerprint = (
        f"{len(questions)}:{len(selectors)}:"
        f"{scenario_directory(scenario_id).stat().st_mtime_ns}"
    )

    def _build() -> list[dict[str, Any]]:
        result: list[dict[str, Any]] = []
        for index, question in enumerate(questions, start=1):
            question_id = question.get("question_id", f"Q{index:03d}")
            selector = selectors.get(question_id, {})
            answer_type = question.get(
                "answer_type", selector.get("answer_type", "string")
            )
            names = selector.get("answer_fields", [])
            fields = (
                []
                if str(answer_type).strip().lower() == "string"
                else [
                    {
                        "name": name,
                        "label": name.replace("_", " ").title(),
                        "type": (
                            "number"
                            if name.endswith(("_id", "_pid", "_port"))
                            else "text"
                        ),
                        "required": True,
                    }
                    for name in names
                    if isinstance(name, str)
                ]
            )
            phase_id = question.get("phase_id") or question.get("phase")
            if isinstance(phase_id, int):
                phase_id = f"PHASE-{phase_id:02d}"
            elif isinstance(phase_id, str) and phase_id.strip():
                phase_id = phase_id.strip().upper()
                if phase_id.isdigit():
                    phase_id = f"PHASE-{int(phase_id):02d}"
                elif not phase_id.startswith("PHASE-"):
                    phase_id = f"PHASE-{phase_id.lstrip('0') or phase_id}"
            else:
                phase_id = None

            result.append(
                {
                    "id": question_id,
                    "scenario_id": scenario_id,
                    "prompt": question.get(
                        "prompt", question.get("description", question_id)
                    ),
                    "answer_type": question.get(
                        "answer_type", selector.get("answer_type", "string")
                    ),
                    "points": int(question.get("points", POINTS_PER_QUESTION)),
                    "completed": False,
                    "order": int(question.get("order", index)),
                    "answer_fields": fields,
                    "phase_id": phase_id,
                    "raw": question,
                }
            )
        return result

    return [
        _score_row(row)
        for row in cached(
            f"scenario:{scenario_id}:question_definitions:{fingerprint}",
            30.0,
            _build,
        )
    ]


def _score_row(row: dict[str, Any]) -> dict[str, Any]:
    from app.services.question_scoring import apply_question_scoring

    return apply_question_scoring(row)


def get_scenario(scenario_id: str) -> dict[str, Any]:
    raw = _scenario_data(scenario_id)
    questions = question_definitions(scenario_id)
    state.active_scenario_id = scenario_id
    return {
        "id": scenario_id,
        "name": raw.get("title", raw.get("name", scenario_id)),
        "description": raw.get("description", ""),
        "status": "ready",
        "difficulty": raw.get("difficulty", "unspecified"),
        "category": raw.get("category")
        or {
            "SOC-AI-001": "AI Security",
            "SOC-WEB-001": "Web Security",
            "SOC-IDS-001": "IDS & Network Intrusion",
        }.get(scenario_id, "Endpoint Security"),
        "total_questions": len(questions),
        "total_points": sum(question["points"] for question in questions),
        "raw": raw,
    }


def get_questions(scenario_id: str, participant_id: str) -> list[dict[str, Any]]:
    scenario_directory(scenario_id)
    state.active_scenario_id = scenario_id
    state.question_context[participant_id] = scenario_id
    completed = state.completed_for(scenario_id, participant_id)
    definitions = question_definitions(scenario_id)
    refresh_optional_unlocks(scenario_id, participant_id, definitions, completed)
    unlocked = state.optional_unlocked_for(scenario_id, participant_id)
    # Shallow-copy rows so per-participant completed flags never mutate cache.
    rows: list[dict[str, Any]] = []
    for question in definitions:
        row = {
            **question,
            "answer_fields": list(question.get("answer_fields") or []),
            "completed": question["id"] in completed,
            "locked": False,
        }
        if question.get("optional") and question["id"] not in unlocked:
            from app.services.question_scoring import redact_locked_optional

            row = redact_locked_optional(row)
        rows.append(row)
    return rows


def refresh_optional_unlocks(
    scenario_id: str,
    participant_id: str,
    questions: list[dict[str, Any]] | None = None,
    completed: set[str] | None = None,
) -> None:
    """Unlock optional questions when required work is done with phase time left."""
    from app.services.ops_service import get_ops_state, phase_clock
    from app.services.question_scoring import phase_number_for_question

    definitions = questions if questions is not None else question_definitions(scenario_id)
    done = completed if completed is not None else state.completed_for(
        scenario_id, participant_id
    )
    unlocked = state.optional_unlocked_for(scenario_id, participant_id)
    grouped: dict[int | None, list[dict[str, Any]]] = {}
    for question in definitions:
        grouped.setdefault(phase_number_for_question(question), []).append(question)

    active_phase = int(get_ops_state(scenario_id).get("activePhase") or 1)
    for phase_number, items in grouped.items():
        optional_ids = [item["id"] for item in items if item.get("optional")]
        required = [item for item in items if not item.get("optional")]
        if not optional_ids or not required:
            continue
        if not all(item["id"] in done for item in required):
            continue
        clock_phase = phase_number if phase_number is not None else active_phase
        status, remaining = phase_clock(scenario_id, clock_phase)
        if status in {"RUNNING", "PAUSED"} and remaining > 0:
            unlocked.update(optional_ids)


def resolve_question_scenario(question_id: str, participant_id: str) -> str:
    preferred = state.question_context.get(
        participant_id, state.active_scenario_id
    )
    try:
        questions = question_definitions(preferred)
    except (KeyError, FileNotFoundError):
        questions = []
    if any(question["id"] == question_id for question in questions):
        return preferred
    for directory in sorted(SCENARIOS_DIR.iterdir()):
        if directory.is_dir():
            candidate = directory.name
            if any(
                question["id"] == question_id
                for question in question_definitions(candidate)
            ):
                return candidate
    raise KeyError(f"Unknown question: {question_id}")


def resolve_active_question_scenario(question_id: str) -> str:
    preferred = state.active_scenario_id
    try:
        if any(
            question["id"] == question_id
            for question in question_definitions(preferred)
        ):
            return preferred
    except (KeyError, FileNotFoundError):
        pass
    for directory in sorted(SCENARIOS_DIR.iterdir()):
        if directory.is_dir():
            candidate = directory.name
            if any(
                question["id"] == question_id
                for question in question_definitions(candidate)
            ):
                return candidate
    raise KeyError(f"Unknown question: {question_id}")


def get_hints(question_id: str, scenario_id: str) -> list[dict[str, Any]]:
    scenario_directory(scenario_id)
    from app.db.catalog import db_hints
    from app.db.client import supabase_enabled

    stored = db_hints(scenario_id, question_id) if supabase_enabled() else None
    if stored is not None:
        question_hints = stored
    else:
        hints = _read_json(scenario_directory(scenario_id) / "hints.json")
        question_hints = hints.get(question_id, []) if isinstance(hints, dict) else []
    if not isinstance(question_hints, list):
        return []
    return [
        {
            "id": f"{question_id}-H{index:02d}",
            "text": text,
            "order": index,
            "locked": False,
        }
        for index, text in enumerate(question_hints, start=1)
        if isinstance(text, str)
    ]
