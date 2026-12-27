from __future__ import annotations

from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

from app.api import (
    auth,
    events,
    leaderboard,
    ops,
    progress,
    questions,
    scenarios,
    simulation,
    stream,
    support,
)
from app.core.config import AUTO_START_SIMULATION, DEFAULT_SCENARIO_ID
from app.core.cors import cors_allow_origin_regex, cors_allow_origins
from app.core.paths import (
    available_api_paths,
    ensure_runtime_dirs,
    list_scenario_ids,
    runtime_status,
)

logger = logging.getLogger("soc_arena")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    ensure_runtime_dirs()
    status = runtime_status()
    from app.core.config import OUTPUT_DIR, SIMULATION_ROOT, STORY_ROOT

    logger.warning(
        "SOC Arena Backend ready | scenarios_dir=%s exists=%s scenarios=%s "
        "| story_root=%s sim_root=%s output_dir=%s",
        status["scenarios_dir"],
        status["scenarios_dir_exists"],
        status["scenarios"],
        STORY_ROOT,
        SIMULATION_ROOT,
        OUTPUT_DIR,
    )
    if not status["scenarios_dir_exists"] or not status["scenarios"]:
        logger.error(
            "No scenarios found. Put scenario folders under backend/scenarios "
            "or set SOC_STORY_ROOT to the story team folder."
        )
    try:
        from app.db import arena_repository
        from app.services.state import state

        arena_repository.hydrate(state)
    except Exception:
        logger.exception(
            "Failed to hydrate arena state from Supabase; continuing with memory state"
        )
    try:
        from app.db.client import supabase_enabled
        from app.services.ops_service import hydrate_ops_from_database

        if supabase_enabled():
            from app.db.catalog import hydrate_all, publish_all
            from app.services.simulation_service import ensure_event_data
            from app.core.paths import list_scenario_ids

            events_by_scenario = {}
            for scenario_id in list_scenario_ids():
                try:
                    events_by_scenario[scenario_id] = ensure_event_data(scenario_id)
                except Exception:
                    logger.exception("Could not load events for %s before DB publish", scenario_id)
            published = publish_all(events_by_scenario)
            hydrate_all()
            logger.warning("Published catalog to Supabase | %s", published)
            loaded_ops = hydrate_ops_from_database()
            logger.warning(
                "Hydrated ops state from Supabase | scenarios=%s", loaded_ops
            )
            try:
                from app.services.simulation_service import restore_visible_events_snapshot

                restored = restore_visible_events_snapshot(DEFAULT_SCENARIO_ID)
                if restored:
                    logger.warning(
                        "Restored visible telemetry snapshot | scenario=%s events=%s",
                        DEFAULT_SCENARIO_ID,
                        restored,
                    )
            except Exception:
                logger.exception("Failed to restore visible events snapshot")
        else:
            logger.warning(
                "Supabase not configured — ops uses in-memory state "
                "(set SUPABASE_URL + SUPABASE_SERVICE_ROLE_KEY in .env)"
            )
    except Exception:
        logger.exception(
            "Failed to hydrate ops state from Supabase; continuing with memory ops"
        )

    # Auto-start logs + question simulation inside this backend process
    # (no separate simulation terminal).
    if AUTO_START_SIMULATION and status.get("scenarios_dir_exists"):
        try:
            from app.services.simulation_service import start_simulation

            sim = await start_simulation(DEFAULT_SCENARIO_ID, "normal")
            logger.warning(
                "Auto-started simulation | scenario=%s status=%s",
                DEFAULT_SCENARIO_ID,
                sim.get("status"),
            )
        except Exception:
            logger.exception(
                "Failed to auto-start simulation for %s", DEFAULT_SCENARIO_ID
            )
    yield


app = FastAPI(title="SOC Arena API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_allow_origins(),
    # Render / tunnel HTTPS hosts. Override with CORS_ORIGIN_REGEX.
    allow_origin_regex=cors_allow_origin_regex(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    scenarios.router,
    simulation.router,
    events.router,
    questions.router,
    progress.router,
    leaderboard.router,
    support.router,
    ops.router,
    stream.router,
    auth.router,
):
    app.include_router(router, prefix="/api")


def _not_found_payload(request: Request, detail: str) -> dict[str, object]:
    return {
        "status": "error",
        "error": "not_found",
        "detail": detail,
        "path": str(request.url.path),
        "hint": (
            "Use a real Backend base URL in Frontend VITE_API_BASE_URL. "
            "Do not use placeholder text like YOUR_8000_URL. "
            "Example local value: http://localhost:8000"
        ),
        "try": [
            "/health",
            "/api",
            "/docs",
            f"/api/scenarios/{DEFAULT_SCENARIO_ID}",
            f"/api/questions?scenario_id={DEFAULT_SCENARIO_ID}",
        ],
        "available_endpoints": available_api_paths(),
        "scenarios": list_scenario_ids(),
    }


@app.exception_handler(404)
async def not_found_handler(request: Request, _exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=404,
        content=_not_found_payload(
            request,
            "This path was not found on the Backend API.",
        ),
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
    if exc.status_code != 404:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    detail = str(exc.detail) if exc.detail else "Resource not found"
    return JSONResponse(status_code=404, content=_not_found_payload(request, detail))


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "status": "error",
            "error": "validation_error",
            "detail": exc.errors(),
            "path": str(request.url.path),
            "hint": "Check query params and JSON body fields.",
        },
    )


@app.get("/")
def root() -> dict[str, object]:
    return runtime_status()


@app.get("/health")
@app.get("/api/health")
def health() -> dict[str, object]:
    from app.db.status import database_status
    from app.stream import subscriber_count

    status = runtime_status()
    database = database_status()
    healthy_scenarios = bool(status["scenarios_dir_exists"])
    live_subscribers = subscriber_count()
    overall = "ok"
    if not healthy_scenarios:
        overall = "degraded"
    elif database.get("mode") == "degraded":
        overall = "degraded"
    return {
        "status": overall,
        "service": "SOC Arena API",
        "default_scenario": DEFAULT_SCENARIO_ID,
        "scenarios": status["scenarios"],
        "scenarios_dir_exists": status["scenarios_dir_exists"],
        "database": database,
        "concurrency": {
            "sse_subscribers": live_subscribers,
            "target_participants": 500,
            "note": (
                "Run one asyncio worker with high concurrency "
                "(see scripts/run_hackathon.ps1). In-memory SSE does not "
                "shard across multiple uvicorn workers."
            ),
        },
        "ops": {
            "state": f"/api/ops/state?scenario_id={DEFAULT_SCENARIO_ID}",
            "persisted": bool(database.get("ops_persisted")),
        },
    }


@app.get("/api")
def api_index() -> dict[str, object]:
    return {
        "status": "ok",
        "message": "SOC Arena API index",
        "endpoints": available_api_paths(),
        "scenarios": list_scenario_ids(),
        "example": f"/api/scenarios/{DEFAULT_SCENARIO_ID}",
    }


@app.get("/favicon.ico")
def favicon() -> Response:
    return Response(status_code=204)
