from fastapi import APIRouter, HTTPException, Query

from app.core.config import DEFAULT_PARTICIPANT_ID, DEFAULT_SCENARIO_ID
from app.models.schemas import Progress
from app.services.progress_service import get_progress
from app.services.scenario_service import scenario_directory

router = APIRouter(tags=["progress"])


@router.get("/progress", response_model=Progress)
def progress(
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
    participant_id: str = Query(DEFAULT_PARTICIPANT_ID),
) -> dict:
    try:
        scenario_directory(scenario_id)
        return get_progress(scenario_id, participant_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
