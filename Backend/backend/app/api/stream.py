from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse

from app.core.config import DEFAULT_SCENARIO_ID
from app.services.scenario_service import scenario_directory
from app.services.simulation_service import simulation_status
from app.stream import event_stream

router = APIRouter(tags=["stream"])


@router.get("/stream")
async def stream(scenario_id: str = Query(DEFAULT_SCENARIO_ID)) -> StreamingResponse:
    scenario_directory(scenario_id)
    return StreamingResponse(
        event_stream(scenario_id, simulation_status(scenario_id)),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
