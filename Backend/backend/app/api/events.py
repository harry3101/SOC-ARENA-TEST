from fastapi import APIRouter, HTTPException, Query

from app.core.config import DEFAULT_SCENARIO_ID
from app.models.schemas import EventPage, EventRecord
from app.services.event_service import get_event, list_aligned_events, list_events

router = APIRouter(tags=["events"])


@router.get("/events", response_model=EventPage)
def events(
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
    limit: int = Query(200, ge=1, le=500),
    offset: int = Query(0, ge=0),
) -> dict:
    try:
        return list_events(scenario_id, limit, offset)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/events/aligned")
@router.get("/logs/aligned")
def aligned_events(
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
    phase_id: str | None = Query(None),
) -> dict:
    try:
        return list_aligned_events(scenario_id, phase_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error


@router.get("/events/{event_id}", response_model=EventRecord)
def event_detail(event_id: str) -> dict:
    try:
        return get_event(event_id)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
