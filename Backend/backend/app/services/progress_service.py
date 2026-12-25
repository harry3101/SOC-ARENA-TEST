from typing import Any

from app.core.config import DEFAULT_PARTICIPANT_ID, DEFAULT_SCENARIO_ID
from app.services.scenario_service import get_scenario, question_definitions
from app.services.state import state


def get_progress(
    scenario_id: str = DEFAULT_SCENARIO_ID,
    participant_id: str = DEFAULT_PARTICIPANT_ID,
) -> dict[str, Any]:
    participant = state.ensure_participant(
        participant_id,
        "Analyst 01" if participant_id == DEFAULT_PARTICIPANT_ID else None,
    )
    questions = question_definitions(scenario_id)
    completed = state.completed_for(scenario_id, participant_id)
    submissions = state.submissions_for(scenario_id, participant_id)
    score = max(0, sum(int(item["points_awarded"]) for item in submissions))
    available = get_scenario(scenario_id)["total_points"]
    total_questions = len(questions)
    completed_questions = len(completed)
    return {
        "participant_id": participant_id,
        "participant_name": participant.display_name,
        "participant_status": participant.status,
        "total_score": score,
        "total_available_points": available,
        "completed_questions": completed_questions,
        "total_questions": total_questions,
        "remaining_questions": max(0, total_questions - completed_questions),
        "completion_percentage": (
            round(completed_questions * 100 / total_questions, 2)
            if total_questions
            else 0.0
        ),
        "submissions": list(submissions),
    }
