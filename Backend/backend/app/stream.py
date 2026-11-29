"""SSE fan-out tuned for hundreds of concurrent arena clients.

Design notes for ~500 participants on one asyncio process:
- Format each frame once, then enqueue the same string to every subscriber.
- Bounded queues drop the oldest frame for slow clients instead of blocking publish.
- Keep-alives stay cheap; heavy simulation status payloads are throttled by callers.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

from app.services.state import state

# Enough headroom for a burst of events + ops/attacker/simulation frames.
_QUEUE_MAXSIZE = 512


def subscriber_count(scenario_id: str | None = None) -> int:
    if scenario_id:
        return len(state.streams.get(scenario_id, set()))
    return sum(len(queues) for queues in state.streams.values())


def subscribe(scenario_id: str) -> asyncio.Queue[str]:
    queue: asyncio.Queue[str] = asyncio.Queue(maxsize=_QUEUE_MAXSIZE)
    state.streams.setdefault(scenario_id, set()).add(queue)
    return queue


def unsubscribe(scenario_id: str, queue: asyncio.Queue[str]) -> None:
    buckets = state.streams.get(scenario_id)
    if not buckets:
        return
    buckets.discard(queue)
    if not buckets:
        state.streams.pop(scenario_id, None)


async def publish(
    scenario_id: str, event_name: str, payload: dict[str, Any]
) -> None:
    subscribers = tuple(state.streams.get(scenario_id, set()))
    if not subscribers:
        return
    frame = _format_event(event_name, payload)
    for queue in subscribers:
        if queue.full():
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        try:
            queue.put_nowait(frame)
        except asyncio.QueueFull:
            # Slow consumer — skip this frame rather than stall the simulator.
            continue


async def event_stream(
    scenario_id: str, initial_simulation: dict[str, Any]
) -> AsyncIterator[str]:
    from app.services.ops_service import get_ops_state
    from app.services.simulation_service import attacker_progress

    queue = subscribe(scenario_id)
    try:
        yield _format_event("simulation", initial_simulation)
        yield _format_event("ops", get_ops_state(scenario_id))
        yield _format_event("attacker", attacker_progress(scenario_id))
        while True:
            try:
                frame = await asyncio.wait_for(queue.get(), timeout=20)
            except TimeoutError:
                yield ": keep-alive\n\n"
                continue
            yield frame
    finally:
        unsubscribe(scenario_id, queue)


def _format_event(event_name: str, payload: dict[str, Any]) -> str:
    return (
        f"event: {event_name}\n"
        f"data: {json.dumps(payload, separators=(',', ':'), default=str)}\n\n"
    )
