"""Publish and load questions, private answer keys, hints, and SIEM logs.

FastAPI is the only reader of answer_keys. Frontend never receives expected answers.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.core.config import DEFAULT_SCENARIO_ID, SCENARIOS_DIR
from app.db.client import get_supabase, supabase_enabled

logger = logging.getLogger("soc_arena")

_questions: dict[str, list[dict[str, Any]]] = {}
_answer_keys: dict[str, dict[str, dict[str, Any]]] = {}
_hints: dict[str, dict[str, list[str]]] = {}
_events: dict[str, list[dict[str, Any]]] = {}


def _read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def _scenario_ids() -> list[str]:
    if not SCENARIOS_DIR.is_dir():
        return [DEFAULT_SCENARIO_ID]
    return sorted(
        path.name
        for path in SCENARIOS_DIR.iterdir()
        if path.is_dir() and (path / "scenario.json").is_file()
    )


def _normalize_phase_id(value: Any) -> str | None:
    if isinstance(value, int):
        return f"PHASE-{value:02d}"
    if isinstance(value, str) and value.strip():
        phase_id = value.strip().upper()
        if phase_id.isdigit():
            return f"PHASE-{int(phase_id):02d}"
        if not phase_id.startswith("PHASE-"):
            return f"PHASE-{phase_id.lstrip('0') or phase_id}"
        return phase_id
    return None


def _answer_fields(selector: dict[str, Any], answer_row: dict[str, Any] | None) -> list[str]:
    names = selector.get("answer_fields") if isinstance(selector, dict) else None
    if isinstance(names, list) and names:
        return [str(name) for name in names if isinstance(name, str)]
    if answer_row and isinstance(answer_row.get("answer_field"), str):
        return [str(answer_row["answer_field"])]
    return []


def _question_rows(scenario_id: str) -> list[dict[str, Any]]:
    folder = SCENARIOS_DIR / scenario_id
    questions_path = folder / "questions.json"
    if not questions_path.is_file():
        return []
    questions = _read_json(questions_path)
    if not isinstance(questions, list):
        return []
    selectors: dict[str, dict[str, Any]] = {}
    selector_path = folder / "evidence_selectors.json"
    if selector_path.is_file():
        payload = _read_json(selector_path)
        if isinstance(payload, list):
            selectors = {
                str(item["question_id"]): item
                for item in payload
                if isinstance(item, dict) and item.get("question_id")
            }
    rows: list[dict[str, Any]] = []
    for index, item in enumerate(questions, start=1):
        if not isinstance(item, dict):
            continue
        question_id = str(item.get("question_id") or item.get("id") or f"Q{index:03d}")
        selector = selectors.get(question_id, {})
        question_type = str(
            item.get("answer_type") or item.get("question_type") or "string"
        )
        # Single-string questions always take one input even when their
        # derivation selector references multiple log fields (e.g. compose flags).
        fields = (
            []
            if question_type.strip().lower() == "string"
            else [
                {
                    "name": name,
                    "label": name.replace("_", " ").title(),
                    "type": "number" if name.endswith(("_id", "_pid", "_port")) else "text",
                    "required": True,
                }
                for name in _answer_fields(selector, None)
            ]
        )
        rows.append(
            {
                "scenario_id": scenario_id,
                "question_id": question_id,
                "phase_id": _normalize_phase_id(item.get("phase_id") or item.get("phase")),
                "question_text": str(
                    item.get("prompt") or item.get("question_text") or question_id
                ),
                "question_type": question_type,
                "points": int(item.get("points") or 10),
                "status": "published",
                "answer_fields": fields,
                "sort_order": int(item.get("order") or index),
                "description": str(item.get("description") or ""),
                "raw": item,
            }
        )
    return rows


def _answer_rows(scenario_id: str) -> list[dict[str, Any]]:
    folder = SCENARIOS_DIR / scenario_id
    answers_by_id: dict[str, dict[str, Any]] = {}
    answers_path = folder / "answers.json"
    if answers_path.is_file():
        payload = _read_json(answers_path)
        questions = payload.get("questions") if isinstance(payload, dict) else payload
        if isinstance(questions, list):
            for item in questions:
                if isinstance(item, dict) and item.get("question_id"):
                    answers_by_id[str(item["question_id"])] = item
    selectors: list[dict[str, Any]] = []
    selector_path = folder / "evidence_selectors.json"
    if selector_path.is_file():
        payload = _read_json(selector_path)
        if isinstance(payload, list):
            selectors = [item for item in payload if isinstance(item, dict)]
    question_ids = {
        str(row["question_id"])
        for row in _question_rows(scenario_id)
    }
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    for selector in selectors:
        question_id = str(selector.get("question_id") or "")
        if not question_id or question_id not in question_ids:
            continue
        answer = answers_by_id.get(question_id, {})
        expected = answer.get("expected_answer", selector.get("expected_answer"))
        rows.append(
            {
                "answer_key_id": f"AK-{scenario_id}-{question_id}",
                "scenario_id": scenario_id,
                "question_id": question_id,
                "expected_answer": expected,
                "accepted_variants": answer.get("accepted_variants") or [],
                "verification_type": "evidence_based",
                "evidence_refs": [],
                "points": int(answer.get("points") or 10),
                "evaluation_config": {
                    "evidence_selector": selector.get("evidence_selector") or {},
                    "secondary_selectors": selector.get("secondary_selectors") or {},
                    "derivation": selector.get("derivation") or {},
                    "answer_fields": _answer_fields(selector, answer),
                    "answer_type": selector.get("answer_type") or "string",
                    "phase_id": selector.get("phase_id") or answer.get("phase_id"),
                    "format_hint": answer.get("format_hint"),
                    "case_sensitive": bool(answer.get("case_sensitive")),
                },
            }
        )
        seen.add(question_id)
    for question_id, answer in answers_by_id.items():
        if question_id in seen or question_id not in question_ids:
            continue
        rows.append(
            {
                "answer_key_id": f"AK-{scenario_id}-{question_id}",
                "scenario_id": scenario_id,
                "question_id": question_id,
                "expected_answer": answer.get("expected_answer"),
                "accepted_variants": answer.get("accepted_variants") or [],
                "verification_type": "case_insensitive",
                "evidence_refs": [],
                "points": int(answer.get("points") or 10),
                "evaluation_config": {
                    "answer_fields": _answer_fields({}, answer),
                    "answer_type": "string",
                    "phase_id": answer.get("phase_id"),
                },
            }
        )
    return rows


def _hint_rows(scenario_id: str) -> list[dict[str, Any]]:
    path = SCENARIOS_DIR / scenario_id / "hints.json"
    if not path.is_file():
        return []
    payload = _read_json(path)
    if not isinstance(payload, dict):
        return []
    rows: list[dict[str, Any]] = []
    for question_id, texts in payload.items():
        if not isinstance(texts, list):
            continue
        for index, text in enumerate(texts, start=1):
            if not isinstance(text, str):
                continue
            rows.append(
                {
                    "scenario_id": scenario_id,
                    "question_id": str(question_id),
                    "hint_id": f"{question_id}-H{index:02d}",
                    "hint_text": text,
                    "sort_order": index,
                    "locked": False,
                }
            )
    return rows


def _parse_timestamp(value: Any) -> str:
    if isinstance(value, str) and value.strip():
        return value
    return datetime.now(timezone.utc).isoformat()


def event_to_row(scenario_id: str, event: dict[str, Any], sequence: int) -> dict[str, Any]:
    data = event.get("data") if isinstance(event.get("data"), dict) else {}
    event_id = str(event.get("event_id") or event.get("id") or f"{scenario_id}-{sequence}")
    return {
        "event_id": event_id,
        "scenario_id": scenario_id,
        "timestamp": _parse_timestamp(event.get("timestamp")),
        "event_type": event.get("event_type") or data.get("event_type"),
        "source_ip": event.get("source_ip") or data.get("source_ip"),
        "destination_ip": event.get("destination_ip") or data.get("destination_ip"),
        "host": event.get("host") or event.get("hostname") or data.get("host"),
        "username": event.get("username") or data.get("username"),
        "severity": event.get("severity") or data.get("severity"),
        "phase_id": event.get("phase_id") or data.get("phase_id"),
        "process_name": event.get("process_name") or data.get("process_name"),
        "parent_process_name": event.get("parent_process_name")
        or data.get("parent_process_name"),
        "parent_process_id": (
            str(event.get("parent_process_id") or data.get("parent_process_id"))
            if (event.get("parent_process_id") or data.get("parent_process_id")) is not None
            else None
        ),
        "message": event.get("message") or data.get("message"),
        "sequence": int(event.get("sequence") or sequence),
        "raw_event": event,
    }


def row_to_event(row: dict[str, Any]) -> dict[str, Any]:
    raw = row.get("raw_event")
    if isinstance(raw, dict) and raw:
        event = dict(raw)
    else:
        event = {
            "event_id": row.get("event_id"),
            "timestamp": row.get("timestamp"),
            "event_type": row.get("event_type"),
            "source_ip": row.get("source_ip"),
            "destination_ip": row.get("destination_ip"),
            "host": row.get("host"),
            "hostname": row.get("host"),
            "username": row.get("username"),
            "severity": row.get("severity"),
            "phase_id": row.get("phase_id"),
            "process_name": row.get("process_name"),
            "parent_process_name": row.get("parent_process_name"),
            "parent_process_id": row.get("parent_process_id"),
            "message": row.get("message"),
            "sequence": row.get("sequence"),
        }
    event.setdefault("id", event.get("event_id") or row.get("event_id"))
    return event


def publish_scenario(scenario_id: str, events: list[dict[str, Any]] | None = None) -> dict[str, int]:
    """Upsert one scenario's public questions, private keys, hints, and logs."""
    counts = {"questions": 0, "answer_keys": 0, "hints": 0, "events": 0}
    if not supabase_enabled():
        return counts
    client = get_supabase()
    assert client is not None

    from app.db.repository import arena_repository

    arena_repository.ensure_scenario(scenario_id)

    questions = _question_rows(scenario_id)
    if questions:
        client.table("questions").upsert(questions).execute()
        counts["questions"] = len(questions)

    keys = _answer_rows(scenario_id)
    if keys:
        client.table("answer_keys").upsert(keys, on_conflict="scenario_id,question_id").execute()
        counts["answer_keys"] = len(keys)

    hints = _hint_rows(scenario_id)
    if hints:
        client.table("hints").upsert(
            hints, on_conflict="scenario_id,question_id,hint_id"
        ).execute()
        counts["hints"] = len(hints)

    if events:
        rows = [
            event_to_row(scenario_id, event, index)
            for index, event in enumerate(events, start=1)
        ]
        # Chunk to stay under payload limits.
        for start in range(0, len(rows), 100):
            client.table("events").upsert(
                rows[start : start + 100], on_conflict="scenario_id,event_id"
            ).execute()
        counts["events"] = len(rows)
        _events[scenario_id] = [row_to_event(row) for row in rows]

    hydrate_scenario(scenario_id)
    return counts


def publish_all(events_by_scenario: dict[str, list[dict[str, Any]]] | None = None) -> dict[str, dict[str, int]]:
    report: dict[str, dict[str, int]] = {}
    if not supabase_enabled():
        return report
    for scenario_id in _scenario_ids():
        events = None if events_by_scenario is None else events_by_scenario.get(scenario_id)
        try:
            report[scenario_id] = publish_scenario(scenario_id, events)
        except Exception:
            logger.exception("Failed to publish catalog for %s", scenario_id)
    return report


def hydrate_scenario(scenario_id: str) -> None:
    if not supabase_enabled():
        return
    client = get_supabase()
    assert client is not None
    questions = (
        client.table("questions")
        .select("*")
        .eq("scenario_id", scenario_id)
        .order("sort_order")
        .execute()
        .data
        or []
    )
    _questions[scenario_id] = questions
    keys = (
        client.table("answer_keys")
        .select("*")
        .eq("scenario_id", scenario_id)
        .execute()
        .data
        or []
    )
    _answer_keys[scenario_id] = {
        str(row["question_id"]): row for row in keys if row.get("question_id")
    }
    hints = (
        client.table("hints")
        .select("*")
        .eq("scenario_id", scenario_id)
        .order("sort_order")
        .execute()
        .data
        or []
    )
    grouped: dict[str, list[str]] = {}
    for row in hints:
        grouped.setdefault(str(row.get("question_id")), []).append(str(row.get("hint_text") or ""))
    _hints[scenario_id] = grouped
    events = (
        client.table("events")
        .select("*")
        .eq("scenario_id", scenario_id)
        .order("sequence")
        .execute()
        .data
        or []
    )
    if events:
        _events[scenario_id] = [row_to_event(row) for row in events]


def hydrate_all() -> None:
    if not supabase_enabled():
        return
    for scenario_id in _scenario_ids():
        try:
            hydrate_scenario(scenario_id)
        except Exception:
            logger.exception("Failed to hydrate catalog for %s", scenario_id)


def db_questions(scenario_id: str) -> list[dict[str, Any]] | None:
    rows = _questions.get(scenario_id)
    if not rows:
        return None
    result: list[dict[str, Any]] = []
    for index, row in enumerate(rows, start=1):
        raw = row.get("raw") if isinstance(row.get("raw"), dict) else {}
        fields = row.get("answer_fields") if isinstance(row.get("answer_fields"), list) else []
        result.append(
            {
                "id": row.get("question_id"),
                "scenario_id": scenario_id,
                "prompt": row.get("question_text") or raw.get("prompt"),
                "answer_type": row.get("question_type") or raw.get("answer_type") or "string",
                "points": int(row.get("points") or 10),
                "completed": False,
                "order": int(row.get("sort_order") or index),
                "phase_id": row.get("phase_id"),
                "answer_fields": fields,
                "description": row.get("description") or raw.get("description") or "",
                "raw": raw or row,
            }
        )
    return result


def db_answer_key(scenario_id: str, question_id: str) -> dict[str, Any] | None:
    return (_answer_keys.get(scenario_id) or {}).get(question_id)


def db_hints(scenario_id: str, question_id: str) -> list[str] | None:
    grouped = _hints.get(scenario_id)
    if grouped is None:
        return None
    return list(grouped.get(question_id) or [])


def db_events(scenario_id: str) -> list[dict[str, Any]] | None:
    rows = _events.get(scenario_id)
    if not rows:
        return None
    return list(rows)


def _normalize_scalar(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return str(value).lower()
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return str(int(value)) if value.is_integer() else str(value).strip()
    cleaned = str(value).strip()
    if cleaned.endswith(".0") and cleaned[:-2].isdigit():
        return cleaned[:-2]
    return cleaned


def answers_match(
    submitted: Any,
    expected: Any,
    accepted_variants: Any = None,
    *,
    case_sensitive: bool = False,
) -> bool:
    candidates = [expected]
    if isinstance(accepted_variants, list):
        candidates.extend(accepted_variants)
    for candidate in candidates:
        if isinstance(candidate, dict) or isinstance(submitted, dict):
            if isinstance(submitted, dict) and isinstance(candidate, dict):
                if {
                    str(key): _normalize_scalar(value).lower()
                    for key, value in submitted.items()
                } == {
                    str(key): _normalize_scalar(value).lower()
                    for key, value in candidate.items()
                }:
                    return True
            continue
        sub = _normalize_scalar(submitted)
        exp = _normalize_scalar(candidate)
        if case_sensitive:
            if sub == exp:
                return True
        elif sub.lower() == exp.lower():
            return True
    return False
