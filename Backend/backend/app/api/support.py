from fastapi import APIRouter, HTTPException, Query

from app.core.config import DEFAULT_SCENARIO_ID
from app.models.schemas import (
    RegisterParticipantRequest,
    ResetParticipantRequest,
    SetParticipantAvatarRequest,
    SupportLogs,
    SupportOverview,
    SupportRunRequest,
    SupportRunResult,
    SupportStopRequest,
    SupportStopResult,
)
from app.services.scenario_service import scenario_directory
from app.services.support_service import (
    get_support_logs,
    get_support_overview,
    register_participant,
    reset_participant,
    run_support,
    set_participant_avatar,
    set_participant_status,
    stop_support,
)
from app.services.state import state
from app.stream import publish

router = APIRouter(tags=["support"])


@router.get("/support/overview", response_model=SupportOverview)
def overview(
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
) -> dict:
    try:
        scenario_directory(scenario_id)
        return get_support_overview(scenario_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/support/logs", response_model=SupportLogs)
def logs(
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
    lines: int = Query(200, ge=1, le=1000),
) -> dict:
    try:
        scenario_directory(scenario_id)
        return get_support_logs(scenario_id, lines)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post("/support/run", response_model=SupportRunResult)
async def run(request: SupportRunRequest) -> dict:
    try:
        return await run_support(request.scenario_id, request.mode)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post("/support/stop", response_model=SupportStopResult)
async def stop(request: SupportStopRequest) -> dict:
    try:
        return await stop_support(request.scenario_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post("/support/participants")
async def create_participant(request: RegisterParticipantRequest) -> dict:
    try:
        scenario_directory(request.scenario_id)
        result = register_participant(
            request.participant_id,
            request.display_name,
            request.scenario_id,
            request.avatar_url,
        )
        await publish(
            request.scenario_id,
            "progress",
            {"scenario_id": request.scenario_id},
        )
        if result.get("attacker_progress"):
            await publish(
                request.scenario_id,
                "attacker",
                result["attacker_progress"],
            )
        return result
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@router.post("/support/participants/{participant_id}/terminate")
async def terminate_participant(participant_id: str) -> dict:
    result = set_participant_status(participant_id, "terminated")
    for scenario_id in state.streams:
        await publish(scenario_id, "progress", {"scenario_id": scenario_id})
    return result


@router.post("/support/participants/{participant_id}/reinstate")
async def reinstate_participant(participant_id: str) -> dict:
    result = set_participant_status(participant_id, "active")
    for scenario_id in state.streams:
        await publish(scenario_id, "progress", {"scenario_id": scenario_id})
    return result


@router.post("/support/participants/{participant_id}/reset")
async def reset_participant_progress(
    participant_id: str, request: ResetParticipantRequest | None = None
) -> dict:
    scenario_id = request.scenario_id if request else DEFAULT_SCENARIO_ID
    try:
        scenario_directory(scenario_id)
        result = reset_participant(participant_id, scenario_id)
        await publish(
            scenario_id,
            "progress",
            {"scenario_id": scenario_id, "participant_id": participant_id},
        )
        return result
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.put("/support/participants/{participant_id}/avatar")
async def update_participant_avatar(
    participant_id: str, request: SetParticipantAvatarRequest
) -> dict:
    try:
        scenario_directory(request.scenario_id)
        result = set_participant_avatar(
            participant_id, request.avatar_url, request.scenario_id
        )
        await publish(
            request.scenario_id,
            "attacker",
            result["attacker_progress"],
        )
        await publish(
            request.scenario_id,
            "progress",
            {
                "scenario_id": request.scenario_id,
                "participant_id": participant_id,
            },
        )
        return result
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
