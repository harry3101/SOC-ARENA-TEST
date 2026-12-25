from fastapi import APIRouter, HTTPException, Query, Request

from app.core.config import (
    DEFAULT_PARTICIPANT_ID,
    DEFAULT_SCENARIO_ID,
    FREE_ATTEMPTS_PER_QUESTION,
)
from app.services.auth_service import decode_token
from app.services.question_scoring import negative_mark_points
from app.db import arena_repository
from app.models.schemas import Hint, Question, SubmissionResult, SubmitAnswerRequest
from app.services.grading_service import grade_answer
from app.services.ops_service import is_globally_locked, is_participant_blocked
from app.services.progress_service import get_progress
from app.services.scenario_service import (
    get_hints,
    get_questions,
    refresh_optional_unlocks,
    resolve_active_question_scenario,
    resolve_question_scenario,
)
from app.services.state import state
from app.stream import publish

router = APIRouter(tags=["questions"])


def _submission_message(
    *,
    correct: bool,
    was_completed: bool,
    attempt_number: int,
    negative_marking: bool,
    penalty: int,
) -> str:
    if was_completed:
        return "This question is already complete."
    remaining_free = max(0, FREE_ATTEMPTS_PER_QUESTION - attempt_number)
    if correct and negative_marking:
        return (
            f"Correct answer. Attempt {attempt_number} is past the "
            f"{FREE_ATTEMPTS_PER_QUESTION} free attempts, so "
            f"{penalty} points were deducted."
        )
    if correct:
        return "Correct answer."
    if negative_marking:
        return (
            f"That answer is not correct. Attempt {attempt_number} incurred "
            f"a {penalty}-point penalty."
        )
    if remaining_free:
        noun = "attempt" if remaining_free == 1 else "attempts"
        return (
            f"That answer is not correct yet. {remaining_free} free {noun} left."
        )
    if penalty <= 0:
        return "That answer is not correct yet."
    return (
        "That answer is not correct yet. Further attempts incur negative marking."
    )


def _resolve_participant_id(
    http_request: Request, fallback_participant_id: str
) -> str:
    auth_header = http_request.headers.get("authorization") or ""
    if auth_header.lower().startswith("bearer "):
        token = auth_header[7:].strip()
        if not token:
            raise HTTPException(
                status_code=401, detail="Invalid or expired session token."
            )
        claims = decode_token(token)
        token_pid = str((claims or {}).get("participant_id") or "").strip()
        if not token_pid:
            raise HTTPException(
                status_code=401, detail="Invalid or expired session token."
            )
        return token_pid
    return fallback_participant_id


@router.get("/questions", response_model=list[Question])
def questions(
    http_request: Request,
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
    participant_id: str = Query(DEFAULT_PARTICIPANT_ID),
) -> list[dict]:
    try:
        effective_participant_id = _resolve_participant_id(
            http_request, participant_id
        )
        state.ensure_participant(
            effective_participant_id,
            "Analyst 01" if effective_participant_id == DEFAULT_PARTICIPANT_ID else None,
        )
        return get_questions(scenario_id, effective_participant_id)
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
    question_id: str, request: SubmitAnswerRequest, http_request: Request
) -> dict:
    try:
        participant_id = _resolve_participant_id(
            http_request, request.participant_id
        )
        participant = arena_repository.upsert_participant(
            state, participant_id
        )
        if participant.status != "active":
            raise HTTPException(
                status_code=409, detail="This participant is terminated."
            )
        scenario_id = resolve_question_scenario(
            question_id, participant_id
        )
        if is_globally_locked(scenario_id):
            raise HTTPException(
                status_code=423,
                detail="Simulation is frozen by a global break lock.",
            )
        if is_participant_blocked(scenario_id, participant_id):
            raise HTTPException(
                status_code=403,
                detail="This participant is blocked by operations command.",
            )
        question = next(
            item
            for item in get_questions(scenario_id, participant_id)
            if item["id"] == question_id
        )
        if question.get("locked"):
            raise HTTPException(
                status_code=423,
                detail=(
                    "Optional question is locked. Solve every other question "
                    "in this phase while time remains to unlock it."
                ),
            )
        correct, report = grade_answer(
            scenario_id, question_id, request.answer
        )
        completed = state.completed_for(scenario_id, participant_id)
        was_completed = question_id in completed
        prior_attempts = sum(
            1
            for item in state.submissions_for(scenario_id, participant_id)
            if item.get("question_id") == question_id
        )
        attempt_number = prior_attempts + 1
        penalty = negative_mark_points(question)
        negative_marking = (
            not was_completed
            and attempt_number > FREE_ATTEMPTS_PER_QUESTION
            and penalty > 0
        )
        if was_completed:
            points_awarded = 0
        else:
            points_awarded = int(question["points"]) if correct else 0
            if negative_marking:
                points_awarded -= penalty

        arena_repository.append_submission(
            state,
            scenario_id=scenario_id,
            participant_id=participant_id,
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
                participant_id=participant_id,
                question_id=question_id,
                points_awarded=points_awarded,
            )
            refresh_optional_unlocks(scenario_id, participant_id)

        progress = get_progress(scenario_id, participant_id)
        result = {
            "correct": correct,
            "points_awarded": points_awarded,
            "total_score": progress["total_score"],
            "question_completed": question_id
            in state.completed_for(scenario_id, participant_id),
            "message": _submission_message(
                correct=correct,
                was_completed=was_completed,
                attempt_number=attempt_number,
                negative_marking=negative_marking,
                penalty=penalty,
            ),
            "raw": {
                **report,
                "already_completed": was_completed,
                "participant_id": participant_id,
                "attempt_number": attempt_number,
                "free_attempts": FREE_ATTEMPTS_PER_QUESTION,
                "negative_marking": negative_marking,
                "negative_mark_points": penalty if negative_marking else 0,
            },
        }
        await publish(
            scenario_id,
            "progress",
            {
                "scenario_id": scenario_id,
                "participant_id": participant_id,
                "total_score": progress["total_score"],
            },
        )
        return result
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=500, detail=str(error)) from error
