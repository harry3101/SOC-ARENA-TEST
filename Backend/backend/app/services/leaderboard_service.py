from typing import Any

from app.core.config import DEFAULT_PARTICIPANT_ID, DEFAULT_SCENARIO_ID
from app.services.progress_service import get_progress
from app.services.state import iso_now, state


def get_leaderboard(
    scenario_id: str = DEFAULT_SCENARIO_ID,
    participant_id: str = DEFAULT_PARTICIPANT_ID,
) -> dict[str, Any]:
    state.ensure_participant(
        participant_id,
        "Analyst 01" if participant_id == DEFAULT_PARTICIPANT_ID else None,
    )
    ranked = []
    for participant in state.participants.values():
        progress = get_progress(scenario_id, participant.participant_id)
        history = progress["submissions"]
        ranked.append(
            {
                "participant_id": participant.participant_id,
                "display_name": participant.display_name,
                "status": participant.status,
                "score": progress["total_score"],
                "completed_questions": progress["completed_questions"],
                "total_questions": progress["total_questions"],
                "completion_percentage": progress["completion_percentage"],
                "last_submission_at": (
                    history[-1]["submitted_at"] if history else None
                ),
                "is_current_participant": participant.participant_id == participant_id,
            }
        )
    ranked.sort(
        key=lambda item: (
            -item["score"],
            -item["completed_questions"],
            item["display_name"].casefold(),
            item["participant_id"],
        )
    )
    for rank, entry in enumerate(ranked, start=1):
        entry["rank"] = rank
    return {
        "scenario_id": scenario_id,
        "entries": ranked,
        "generated_at": iso_now(),
        "participant_count": len(ranked),
    }
