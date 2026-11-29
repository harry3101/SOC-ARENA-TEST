"""CORS origin helpers for local + Render deployments."""

from __future__ import annotations

import os
import re

LOCAL_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:3001",
    "http://127.0.0.1:3001",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

# Any HTTPS front door (Render static, ngrok, Codespaces, etc.).
DEFAULT_ORIGIN_REGEX = r"https://.*"


def cors_allow_origins() -> list[str]:
    origins = list(LOCAL_ORIGINS)
    extra = (os.environ.get("CORS_ORIGINS") or "").strip()
    if not extra:
        return origins
    for part in extra.split(","):
        origin = part.strip().rstrip("/")
        if origin and origin not in origins:
            origins.append(origin)
    return origins


def cors_allow_origin_regex() -> str | None:
    configured = (os.environ.get("CORS_ORIGIN_REGEX") or "").strip()
    if configured:
        # Validate early so a bad deploy env fails at boot, not on first request.
        re.compile(configured)
        return configured
    return DEFAULT_ORIGIN_REGEX
