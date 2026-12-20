"""Generate supabase/seed.sql from live Backend scenario files.

Public question text only — never writes expected answers.
"""

from __future__ import annotations

import json
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
SCENARIOS = BACKEND / "scenarios"
OUT = BACKEND / "supabase" / "seed.sql"


def _read_json(path: Path):
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def _sql_str(value: object) -> str:
    return "'" + str(value).replace("'", "''") + "'"


def _sql_json(value: object) -> str:
    return "'" + json.dumps(value, ensure_ascii=False).replace("'", "''") + "'::jsonb"


QUESTION_POINTS_BY_SLOT = {1: 2, 2: 3, 3: 4, 4: 5, 5: 10}


def _question_slot(question_id: str, order: int) -> int:
    tail = question_id.upper().rsplit("Q", 1)
    if len(tail) == 2 and tail[1].isdigit():
        return int(tail[1])
    return order


def question_points(item: dict, order: int) -> int:
    question_id = str(item.get("question_id") or item.get("id") or f"Q{order:03d}")
    slot = _question_slot(question_id, order)
    if item.get("optional") is True or slot >= 6:
        try:
            explicit = int(item.get("points") or 0)
        except (TypeError, ValueError):
            explicit = 0
        return explicit if explicit > 0 else 10
    if slot in QUESTION_POINTS_BY_SLOT:
        return QUESTION_POINTS_BY_SLOT[slot]
    try:
        return int(item.get("points") or 10)
    except (TypeError, ValueError):
        return 10


def scenario_points(questions: list[dict]) -> int:
    total = 0
    for index, item in enumerate(questions, start=1):
        if isinstance(item, dict):
            total += question_points(item, index)
    return total


def main() -> None:
    scenario_ids = sorted(
        path.name for path in SCENARIOS.iterdir() if path.is_dir() and (path / "scenario.json").is_file()
    )
    if not scenario_ids:
        raise SystemExit(f"No scenarios found under {SCENARIOS}")

    lines: list[str] = [
        "-- SOC Arena seed data (generated from Backend/backend/scenarios)",
        "-- Run AFTER supabase/schema.sql",
        "-- Public metadata only. ChallengeEvaluator + answers.json remain the live grader.",
        "",
        "-- ---------------------------------------------------------------------------",
        "-- Scenarios",
        "-- ---------------------------------------------------------------------------",
        "insert into public.scenarios (",
        "  scenario_id, scenario_name, description, difficulty, status, category,",
        "  total_points, total_questions, version, raw",
        ") values",
    ]

    scenario_rows: list[str] = []
    question_rows: list[str] = []
    ops_rows: list[str] = []

    for scenario_id in scenario_ids:
        folder = SCENARIOS / scenario_id
        meta = _read_json(folder / "scenario.json")
        questions = _read_json(folder / "questions.json") if (folder / "questions.json").is_file() else []
        if not isinstance(questions, list):
            questions = []
        name = meta.get("title") or meta.get("scenario_name") or scenario_id
        description = meta.get("description") or ""
        difficulty = meta.get("difficulty") or "medium"
        category = meta.get("category") or "Endpoint Security"
        version = str(meta.get("version") or "1.0")
        raw = {
            "template_type": meta.get("template_type"),
            "execution_mode": meta.get("execution_mode"),
        }
        scenario_rows.append(
            "  (\n"
            f"    {_sql_str(scenario_id)},\n"
            f"    {_sql_str(name)},\n"
            f"    {_sql_str(description)},\n"
            f"    {_sql_str(difficulty)},\n"
            "    'published',\n"
            f"    {_sql_str(category)},\n"
            f"    {scenario_points(questions)},\n"
            f"    {len(questions)},\n"
            f"    {_sql_str(version)},\n"
            f"    {_sql_json(raw)}\n"
            "  )"
        )
        ops_rows.append(f"  ({_sql_str(scenario_id)}, false, '[]'::jsonb, '{{}}')")

        for index, item in enumerate(questions, start=1):
            if not isinstance(item, dict):
                continue
            qid = str(item.get("question_id") or item.get("id") or f"Q{index:03d}")
            prompt = str(item.get("prompt") or item.get("question_text") or qid)
            description_q = str(item.get("description") or "")
            qtype = str(item.get("answer_type") or item.get("question_type") or "string")
            phase_id = item.get("phase_id")
            order = int(item.get("order") or index)
            points = question_points(item, order)
            difficulty_q = item.get("difficulty") or ""
            phase_sql = _sql_str(phase_id) if phase_id else "null"
            question_rows.append(
                "  (\n"
                f"    {_sql_str(scenario_id)}, {_sql_str(qid)}, {phase_sql},\n"
                f"    {_sql_str(prompt)},\n"
                f"    {_sql_str(qtype)}, {points}, '[]'::jsonb, 'published',\n"
                "    '[]'::jsonb,\n"
                f"    {order},\n"
                f"    {_sql_str(description_q)},\n"
                f"    {_sql_json({'difficulty': difficulty_q})}\n"
                "  )"
            )

    lines.append(",\n".join(scenario_rows))
    lines += [
        "on conflict (scenario_id) do update set",
        "  scenario_name = excluded.scenario_name,",
        "  description = excluded.description,",
        "  difficulty = excluded.difficulty,",
        "  status = excluded.status,",
        "  category = excluded.category,",
        "  total_points = excluded.total_points,",
        "  total_questions = excluded.total_questions,",
        "  version = excluded.version,",
        "  raw = excluded.raw;",
        "",
        "-- ---------------------------------------------------------------------------",
        "-- Public questions (no expected answers)",
        "-- ---------------------------------------------------------------------------",
        "insert into public.questions (",
        "  scenario_id, question_id, phase_id, question_text, question_type, points,",
        "  evidence_refs, status, answer_fields, sort_order, description, raw",
        ") values",
        ",\n".join(question_rows),
        "on conflict (scenario_id, question_id) do update set",
        "  phase_id = excluded.phase_id,",
        "  question_text = excluded.question_text,",
        "  question_type = excluded.question_type,",
        "  points = excluded.points,",
        "  sort_order = excluded.sort_order,",
        "  description = excluded.description,",
        "  status = excluded.status,",
        "  raw = excluded.raw;",
        "",
        "-- ---------------------------------------------------------------------------",
        "-- Default participant + ops rows",
        "-- ---------------------------------------------------------------------------",
        "insert into public.participants (",
        "  participant_id, display_name, username, team_name, status, last_active_at",
        ") values (",
        "  'analyst-01', 'Analyst 01', 'analyst_01', 'Blue Team Alpha', 'active',",
        "  timezone('utc', now())",
        ")",
        "on conflict (participant_id) do update set",
        "  display_name = excluded.display_name,",
        "  username = coalesce(public.participants.username, excluded.username),",
        "  team_name = coalesce(public.participants.team_name, excluded.team_name),",
        "  status = 'active',",
        "  terminated_at = null,",
        "  last_active_at = excluded.last_active_at;",
        "",
        "insert into public.ops_state (scenario_id, global_lock, phases, blocked_participant_ids)",
        "values",
        ",\n".join(ops_rows),
        "on conflict (scenario_id) do nothing;",
        "",
        "insert into public.scores (participant_id, scenario_id, total_points, correct_answers, incorrect_answers)",
        "values ('analyst-01', 'SOC-IDS-001', 0, 0, 0)",
        "on conflict (participant_id, scenario_id) do nothing;",
        "",
        "insert into public.audit_logs (actor_type, actor_id, action, scenario_id, detail)",
        "values (",
        "  'system',",
        "  'seed',",
        "  'database_seeded',",
        "  'SOC-IDS-001',",
        "  '{\"source\":\"backend/supabase/seed.sql\"}'::jsonb",
        ");",
        "",
    ]

    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUT} | scenarios={len(scenario_ids)} questions={len(question_rows)}")


if __name__ == "__main__":
    main()
