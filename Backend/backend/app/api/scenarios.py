from fastapi import APIRouter, HTTPException

from app.core.paths import list_scenario_ids
from app.models.schemas import Scenario
from app.services.phase_intelligence_service import get_scenario_phases
from app.services.scenario_service import get_scenario

router = APIRouter(tags=["scenarios"])


@router.get("/scenarios")
def scenario_list() -> dict:
    scenario_ids = list_scenario_ids()
    return {
        "scenarios": scenario_ids,
        "count": len(scenario_ids),
    }


@router.get("/scenarios/{scenario_id}", response_model=Scenario)
def scenario_detail(scenario_id: str) -> dict:
    try:
        return get_scenario(scenario_id)
    except KeyError as error:
        available = ", ".join(list_scenario_ids()) or "none"
        raise HTTPException(
            status_code=404,
            detail=f"{error}. Available scenarios: {available}",
        ) from error


@router.get("/scenarios/{scenario_id}/phases")
def scenario_phases(scenario_id: str) -> dict:
    """Nagasai storyline + Pratiksha log-backed phase intelligence for ops/arena."""
    try:
        return get_scenario_phases(scenario_id)
    except KeyError as error:
        available = ", ".join(list_scenario_ids()) or "none"
        raise HTTPException(
            status_code=404,
            detail=f"{error}. Available scenarios: {available}",
        ) from error

