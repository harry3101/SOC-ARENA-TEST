from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.core.config import DEFAULT_SCENARIO_ID
from app.services.finish_report_service import (
    list_finish_reports,
    resolve_finish_report_path,
)
from app.services.ops_service import (
    apply_phase_action,
    force_logout_all,
    get_ops_state,
    put_ops_state,
    reset_ops_state,
    set_finish_gate,
    set_global_lock,
    set_participant_block,
    set_welcome_gate,
)
from app.services.scenario_service import scenario_directory

router = APIRouter(tags=["ops"])


class OpsLockRequest(BaseModel):
    scenario_id: str = DEFAULT_SCENARIO_ID
    locked: bool


class OpsWelcomeRequest(BaseModel):
    scenario_id: str = DEFAULT_SCENARIO_ID
    enabled: bool
    starts_at_ms: int | None = None
    duration_minutes: float | None = Field(default=None, ge=0, le=1440)


class OpsFinishRequest(BaseModel):
    scenario_id: str = DEFAULT_SCENARIO_ID
    enabled: bool


class OpsPhaseRequest(BaseModel):
    scenario_id: str = DEFAULT_SCENARIO_ID
    phase_id: int = Field(ge=1, le=5)
    action: Literal["start", "pause", "resume", "restart", "complete"]


class OpsResetRequest(BaseModel):
    scenario_id: str = DEFAULT_SCENARIO_ID


class OpsBlockRequest(BaseModel):
    scenario_id: str = DEFAULT_SCENARIO_ID
    participant_id: str
    blocked: bool


class OpsPutRequest(BaseModel):
    scenario_id: str = DEFAULT_SCENARIO_ID
    state: dict[str, Any]


def _ensure_scenario(scenario_id: str) -> None:
    try:
        scenario_directory(scenario_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/ops/state")
def read_ops_state(
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
) -> dict[str, Any]:
    _ensure_scenario(scenario_id)
    return get_ops_state(scenario_id)


@router.post("/ops/lock")
async def lock_ops(request: OpsLockRequest) -> dict[str, Any]:
    _ensure_scenario(request.scenario_id)
    return await set_global_lock(request.scenario_id, request.locked)


@router.post("/ops/welcome")
async def welcome_ops(request: OpsWelcomeRequest) -> dict[str, Any]:
    _ensure_scenario(request.scenario_id)
    return await set_welcome_gate(
        request.scenario_id,
        request.enabled,
        starts_at_ms=request.starts_at_ms,
        duration_minutes=request.duration_minutes,
    )


@router.post("/ops/finish")
async def finish_ops(request: OpsFinishRequest) -> dict[str, Any]:
    _ensure_scenario(request.scenario_id)
    return await set_finish_gate(request.scenario_id, request.enabled)


@router.get("/ops/finish/reports")
def finish_reports(
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
) -> dict[str, Any]:
    _ensure_scenario(scenario_id)
    return {
        "scenario_id": scenario_id,
        "reports": list_finish_reports(scenario_id),
    }


@router.get("/ops/finish/download/{filename}")
def download_finish_report(filename: str) -> FileResponse:
    try:
        path = resolve_finish_report_path(filename)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    media_type = (
        "text/csv; charset=utf-8"
        if path.suffix.lower() == ".csv"
        else "application/json"
    )
    return FileResponse(
        path=path,
        filename=path.name,
        media_type=media_type,
    )


@router.post("/ops/phase")
async def phase_ops(request: OpsPhaseRequest) -> dict[str, Any]:
    _ensure_scenario(request.scenario_id)
    try:
        return await apply_phase_action(
            request.scenario_id, request.phase_id, request.action
        )
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post("/ops/logout-all")
async def logout_all_ops(request: OpsResetRequest) -> dict[str, Any]:
    _ensure_scenario(request.scenario_id)
    return await force_logout_all(request.scenario_id)


@router.post("/ops/reset")
async def reset_ops(request: OpsResetRequest) -> dict[str, Any]:
    _ensure_scenario(request.scenario_id)
    return await reset_ops_state(request.scenario_id)


@router.post("/ops/block")
async def block_ops(request: OpsBlockRequest) -> dict[str, Any]:
    _ensure_scenario(request.scenario_id)
    return await set_participant_block(
        request.scenario_id, request.participant_id, request.blocked
    )


@router.put("/ops/state")
async def replace_ops_state(request: OpsPutRequest) -> dict[str, Any]:
    _ensure_scenario(request.scenario_id)
    return await put_ops_state(request.scenario_id, request.state)
