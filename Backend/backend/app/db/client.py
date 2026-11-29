from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

from app.core.config import SUPABASE_SERVICE_ROLE_KEY, SUPABASE_URL

logger = logging.getLogger("soc_arena")

_PLACEHOLDER_MARKERS = (
    "YOUR_PROJECT",
    "YOUR_SERVICE_ROLE_KEY",
    "changeme",
)


def supabase_enabled() -> bool:
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        return False
    blob = f"{SUPABASE_URL} {SUPABASE_SERVICE_ROLE_KEY}".lower()
    if any(marker.lower() in blob for marker in _PLACEHOLDER_MARKERS):
        return False
    return True


@lru_cache(maxsize=1)
def get_supabase() -> Any | None:
    if not supabase_enabled():
        return None
    try:
        from supabase import create_client
    except ImportError as error:
        logger.error(
            "supabase package is not installed. Run: pip install -r requirements.txt"
        )
        raise RuntimeError("supabase package missing") from error
    client = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
    logger.warning("Supabase persistence enabled | url=%s", SUPABASE_URL)
    return client
