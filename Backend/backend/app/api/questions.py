from fastapi import APIRouter, HTTPException, Query

from app.core.config import DEFAULT_PARTICIPANT_ID, DEFAULT_SCENARIO_ID
from app.db import arena_repository
from app.models.schemas import Hint, Question, SubmissionResult, SubmitAnswerRequest
from app.services.grading_service import grade_answer
from app.services.ops_service import is_globally_locked, is_participant_blocked
from app.services.progress_service import get_progress
from app.services.scenario_service import (
    get_hints,
    get_questions,
    resolve_active_question_scenario,
    resolve_question_scenario,
)
from app.services.state import state
from app.stream import publish

router = APIRouter(tags=["questions"])


@router.get("/questions", response_model=list[Question])
def questions(
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
    participant_id: str = Query(DEFAULT_PARTICIPANT_ID),
) -> list[dict]:
    try:
        state.ensure_participant(
            participant_id,
            "Analyst 01" if participant_id == DEFAULT_PARTICIPANT_ID else None,
        )
        return get_questions(scenario_id, participant_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/questions/{question_id}/hints", response_model=list[Hint])
def question_hints(question_id: str) -> list[dict]:
    try:
        scenario_id = resolve_active_question_scenario(question_id)
        return get_hints(question_id, scenario_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post(
    "/questions/{question_id}/submit", response_model=SubmissionResult
)
async def submit(
    question_id: str, request: SubmitAnswerRequest
) -> dict:
    try:
        participant = arena_repository.upsert_participant(
            state, request.participant_id
        )
        if participant.status != "active":
            raise HTTPException(
                status_code=409, detail="This participant is terminated."
            )
        scenario_id = resolve_question_scenario(
            question_id, request.participant_id
        )
        if is_globally_locked(scenario_id):
            raise HTTPException(
                status_code=423,
                detail="Simulation is frozen by a global break lock.",
            )
        if is_participant_blocked(scenario_id, request.participant_id):
            raise HTTPException(
                status_code=403,
                detail="This participant is blocked by operations command.",
            )
        question = next(
            item
            for item in get_questions(scenario_id, request.participant_id)
            if item["id"] == question_id
        )
        correct, report = grade_answer(
            scenario_id, question_id, request.answer
        )
        completed = state.completed_for(scenario_id, request.participant_id)
        was_completed = question_id in completed
        points_awarded = question["points"] if correct and not was_completed else 0

        arena_repository.append_submission(
            state,
            scenario_id=scenario_id,
            participant_id=request.participant_id,
            question_id=question_id,
            correct=correct,
            points_awarded=points_awarded,
            answer=request.answer,
            report=report,
        )
        if correct and not was_completed:
            arena_repository.mark_completed(
                state,
                scenario_id=scenario_id,
                participant_id=request.participant_id,
                question_id=question_id,
                points_awarded=points_awarded,
            )

        progress = get_progress(scenario_id, request.participant_id)
        result = {
            "correct": correct,
            "points_awarded": points_awarded,
            "total_score": progress["total_score"],
            "question_completed": question_id
            in state.completed_for(scenario_id, request.participant_id),
            "message": (
                "Correct answer." if correct else "That answer is not correct yet."
            ),
            "raw": {
                **report,
                "already_completed": was_completed,
                "participant_id": request.participant_id,
            },
        }
        await publish(
            scenario_id,
            "progress",
            {
                "scenario_id": scenario_id,
                "participant_id": request.participant_id,
                "total_score": progress["total_score"],
            },
        )
        return result
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
