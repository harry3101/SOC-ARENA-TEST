"""Database readiness checks for health + ops console."""

from __future__ import annotations

import logging
from typing import Any

from app.core.config import SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL
from app.db.client import get_supabase, supabase_enabled

logger = logging.getLogger("soc_arena")

_PLACEHOLDER_MARKERS = (
    "YOUR_PROJECT",
    "YOUR_SERVICE_ROLE_KEY",
    "changeme",
    "example",
)


def credentials_look_configured() -> bool:
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return False
    blob = f"{SUPABASE_URL} {SUPABASE_SERVICE_ROLE_KEY}".lower()
    return not any(marker.lower() in blob for marker in _PLACEHOLDER_MARKERS)


def database_status() -> dict[str, Any]:
    """Authoritative DB status for /health and ops UI."""
    if not credentials_look_configured():
        return {
            "enabled": False,
            "mode": "memory",
            "reachable": False,
            "ops_persisted": False,
            "participants_persisted": False,
            "detail": (
                "Supabase not configured. Set real SUPABASE_URL and "
                "SUPABASE_SERVICE_ROLE_KEY in Backend/backend/.env, apply "
                "supabase/migrations + seed.sql, then restart FastAPI."
            ),
        }

    if not supabase_enabled():
        return {
            "enabled": False,
            "mode": "memory",
            "reachable": False,
            "ops_persisted": False,
            "participants_persisted": False,
            "detail": "Supabase credentials missing.",
        }

    try:
        client = get_supabase()
        assert client is not None
        # Lightweight connectivity probe against core tables used by FE/ops.
        client.table("participants").select("participant_id").limit(1).execute()
        client.table("ops_state").select("scenario_id").limit(1).execute()
        questions = (
            client.table("questions").select("question_id", count="exact").limit(1).execute()
        )
        keys = (
            client.table("answer_keys").select("question_id", count="exact").limit(1).execute()
        )
        events = (
            client.table("events").select("event_id", count="exact").limit(1).execute()
        )
        client.table("leaderboard").select("participant_id").limit(1).execute()
        return {
            "enabled": True,
            "mode": "supabase",
            "reachable": True,
            "ops_persisted": True,
            "participants_persisted": True,
            "questions_persisted": True,
            "answers_persisted": True,
            "logs_persisted": True,
            "question_count": getattr(questions, "count", None),
            "answer_key_count": getattr(keys, "count", None),
            "event_count": getattr(events, "count", None),
            "url": SUPABASE_URL,
            "detail": (
                "Supabase reachable. Questions, answer keys, and logs persist. "
                "Grading reads expected answers from answer_keys."
            ),
        }
    except Exception as error:
        logger.exception("Supabase connectivity check failed")
        return {
            "enabled": True,
            "mode": "degraded",
            "reachable": False,
            "ops_persisted": False,
            "participants_persisted": False,
            "url": SUPABASE_URL,
            "detail": (
                "Supabase credentials are set but unreachable or schema missing. "
                f"Apply migrations then retry. Error: {error}"
            ),
        }
