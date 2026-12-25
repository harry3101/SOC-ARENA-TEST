from typing import Any

from app.core.config import STORY_ROOT
from src.challenge_engine.evaluator import ChallengeEvaluator

from app.db.catalog import answers_match, db_answer_key, hydrate_scenario, publish_scenario
from app.db.client import supabase_enabled
from app.services.scenario_service import question_definitions
from app.services.simulation_service import ensure_event_data, evaluator_event_data


def _submitted_value(answer: str | dict[str, Any], answer_fields: list[str]) -> Any:
    if isinstance(answer, dict):
        if len(answer_fields) == 1 and answer_fields[0] in answer:
            return answer[answer_fields[0]]
        if len(answer) == 1:
            return next(iter(answer.values()))
        return {key: str(value) for key, value in answer.items()}
    return answer


def _grade_from_database(
    scenario_id: str, question_id: str, answer: str | dict[str, Any]
) -> tuple[bool, dict[str, Any]] | None:
    key = db_answer_key(scenario_id, question_id)
    if key is None:
        hydrate_scenario(scenario_id)
        key = db_answer_key(scenario_id, question_id)
    if key is None or key.get("expected_answer") is None:
        return None
    config = key.get("evaluation_config") if isinstance(key.get("evaluation_config"), dict) else {}
    fields = config.get("answer_fields") if isinstance(config.get("answer_fields"), list) else []
    submitted = _submitted_value(answer, [str(item) for item in fields])
    correct = answers_match(
        submitted,
        key.get("expected_answer"),
        key.get("accepted_variants"),
        case_sensitive=bool(config.get("case_sensitive")),
    )
    return correct, {
        "score": 100.0 if correct else 0.0,
        "passed": correct,
        "question_id": question_id,
        "correct": correct,
        "source": "database",
    }


def grade_answer(
    scenario_id: str, question_id: str, answer: str | dict[str, Any]
) -> tuple[bool, dict[str, Any]]:
    if supabase_enabled():
        graded = _grade_from_database(scenario_id, question_id, answer)
        if graded is not None:
            return graded
        # Keys missing: publish from files once, then grade from DB.
        try:
            publish_scenario(scenario_id, ensure_event_data(scenario_id))
        except Exception:
            pass
        graded = _grade_from_database(scenario_id, question_id, answer)
        if graded is not None:
            return graded
        raise ValueError(
            f"No database answer key found for {question_id} in {scenario_id}."
        )

    # Local demo without Supabase: keep file/log evaluator.
    evaluator = ChallengeEvaluator(scenario_id, str(STORY_ROOT))
    normalized_answer: str | dict[str, str]
    if isinstance(answer, dict):
        normalized_answer = {key: str(value) for key, value in answer.items()}
    else:
        normalized_answer = answer

    logs = evaluator_event_data(scenario_id)
    report = evaluator.evaluate_submission({question_id: normalized_answer}, logs)
    detail = report["details"].get(question_id)
    if detail is None:
        available = {question["id"] for question in question_definitions(scenario_id)}
        if question_id not in available:
            raise KeyError(f"Unknown question: {question_id}")
        raise ValueError(
            f"The challenge evaluator could not find evidence for {question_id}."
        )
    safe_report = {
        "score": report["score"],
        "passed": report["passed"],
        "question_id": question_id,
        "correct": bool(detail["correct"]),
        "source": "files",
    }
    return bool(detail["correct"]), safe_report
