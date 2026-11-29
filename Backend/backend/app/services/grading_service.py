from typing import Any

from app.core.config import STORY_ROOT
from src.challenge_engine.evaluator import ChallengeEvaluator

from app.services.scenario_service import question_definitions
from app.services.simulation_service import evaluator_event_data

def grade_answer(
    scenario_id: str, question_id: str, answer: str | dict[str, Any]
) -> tuple[bool, dict[str, Any]]:
    # Always load from story team so selector updates apply without backend edits.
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
    }
    return bool(detail["correct"]), safe_report
