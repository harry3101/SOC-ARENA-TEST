"""
timestamp_generator.py - Generates realistic sequential UTC ISO-8601 timestamps.
"""

from __future__ import annotations
from datetime import datetime, timedelta, timezone
import random


class TimestampGenerator:
    def __init__(self, start_iso: str = "2026-11-07T08:00:00Z"):
        # Parse UTC timestamp
        clean_iso = start_iso.replace("Z", "+00:00")
        self.current_dt = datetime.fromisoformat(clean_iso).astimezone(timezone.utc)

    def next_timestamp(self, min_seconds: int = 15, max_seconds: int = 90) -> str:
        """Advance time by a random delta and return ISO-8601 UTC string."""
        delta = random.randint(min_seconds, max_seconds)
        self.current_dt += timedelta(seconds=delta)
        return self.current_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    def current_timestamp(self) -> str:
        """Return the current timestamp without advancing."""
        return self.current_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
