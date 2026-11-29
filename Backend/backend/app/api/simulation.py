from fastapi import APIRouter, HTTPException, Query

from app.models.schemas import (
    Simulation,
    StartSimulationRequest,
    StopSimulationRequest,
)
from app.services.scenario_service import scenario_directory
from app.services.simulation_service import (
    attacker_progress,
    simulation_status,
    start_simulation,
    stop_simulation,
)
from app.core.config import DEFAULT_SCENARIO_ID

router = APIRouter(tags=["simulation"])


@router.post("/simulation/start", response_model=Simulation)
async def start(request: StartSimulationRequest) -> dict:
    try:
        return await start_simulation(request.scenario_id, request.mode)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.post("/simulation/stop", response_model=Simulation)
async def stop(request: StopSimulationRequest) -> dict:
    try:
        return await stop_simulation(request.scenario_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/simulation/status", response_model=Simulation)
def status(
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
) -> dict:
    try:
        scenario_directory(scenario_id)
        return simulation_status(scenario_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/attacker/progress")
def get_attacker_progress(
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
    participant_id: str | None = Query(None),
) -> dict:
    try:
        scenario_directory(scenario_id)
        return attacker_progress(scenario_id, participant_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
