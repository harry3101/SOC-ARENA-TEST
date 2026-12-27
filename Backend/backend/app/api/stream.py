import asyncio

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from app.core.config import DEFAULT_SCENARIO_ID
from app.services.ops_service import is_globally_locked, phase_clock
from app.services.scenario_service import scenario_directory
from app.services.simulation_service import simulation_status
from app.services.subphase_stream_service import (
    format_sse,
    list_phase_subphases,
    prepare_subphase_stream,
)
from app.stream import event_stream
from evaluator.ai_simulator import SOCAISimulator

router = APIRouter(tags=["stream"])

_SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


@router.get("/stream")
async def stream(scenario_id: str = Query(DEFAULT_SCENARIO_ID)) -> StreamingResponse:
    scenario_directory(scenario_id)
    return StreamingResponse(
        event_stream(scenario_id, simulation_status(scenario_id)),
        media_type="text/event-stream",
        headers=_SSE_HEADERS,
    )


@router.get("/stream/{phase_id}/subphases")
def phase_subphases(
    phase_id: str,
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
) -> dict:
    try:
        return list_phase_subphases(phase_id, scenario_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/stream/{phase_id}/{subphase_id}")
async def stream_subphase(
    request: Request,
    phase_id: str,
    subphase_id: str,
    scenario_id: str = Query(DEFAULT_SCENARIO_ID),
    delay: float = Query(default=0.05, ge=0.0, le=15.0),
    last_event_id: str | None = Query(default=None),
) -> StreamingResponse:
    """v2.7 read-only subphase SSE stream with Last-Event-ID reconnect support."""
    resume_id = request.headers.get("last-event-id") or last_event_id
    try:
        plan = await asyncio.to_thread(
            prepare_subphase_stream,
            phase_id,
            subphase_id,
            resume_id,
            scenario_id=scenario_id,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    norm_phase = plan["phase_id"]
    norm_subphase = plan["subphase_id"]
    try:
        phase_num = int(str(norm_phase).upper().replace("PHASE-", ""))
    except ValueError:
        phase_num = None

    async def event_generator():
        if phase_num is not None and phase_clock(scenario_id, phase_num)[0] == "IDLE":
            yield format_sse(
                {
                    "phase_id": norm_phase,
                    "subphase_id": norm_subphase,
                    "skipped_idle_phase": True,
                    "emitted_count": 0,
                    "total_subphase_events": 0,
                },
                event="done",
            )
            return

        if plan["skipped_empty_subphase"]:
            yield format_sse(
                {
                    "phase_id": norm_phase,
                    "subphase_id": norm_subphase,
                    "skipped_empty_subphase": True,
                    "emitted_count": 0,
                    "total_subphase_events": 0,
                },
                event="done",
            )
            return

        emitted_count = 0
        for ev in plan["events_to_emit"]:
            if await request.is_disconnected():
                break
            while is_globally_locked(scenario_id):
                if await request.is_disconnected():
                    return
                await asyncio.sleep(0.5)
            if delay > 0:
                await asyncio.sleep(delay)
            emitted = SOCAISimulator.stamp_runtime_timestamp(dict(ev))
            emitted_count += 1
            eid = str(emitted.get("event_id") or emitted.get("id") or "")
            yield format_sse(
                {
                    "phase_id": norm_phase,
                    "subphase_id": norm_subphase,
                    "emitted_event": emitted,
                    "resumed": plan["resumed"],
                    "sequence": emitted.get("sequence"),
                    "total_subphase_events": plan["total_subphase_events"],
                },
                event="log",
                event_id=eid or None,
            )

        yield format_sse(
            {
                "phase_id": norm_phase,
                "subphase_id": norm_subphase,
                "skipped_empty_subphase": False,
                "resumed": plan["resumed"],
                "resumed_from": plan["resumed_from"],
                "last_event_id_found": plan["last_event_id_found"],
                "emitted_count": emitted_count,
                "total_subphase_events": plan["total_subphase_events"],
            },
            event="done",
        )

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers=_SSE_HEADERS,
    )
