from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import asyncio

from app.core.config import DEFAULT_PARTICIPANT_ID, DEFAULT_SCENARIO_ID


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_now() -> str:
    return utc_now().isoformat().replace("+00:00", "Z")


@dataclass
class Participant:
    participant_id: str
    display_name: str
    status: str = "active"
    created_at: str = field(default_factory=iso_now)
    terminated_at: str | None = None
    avatar_url: str | None = None


class ArenaState:
    def __init__(self) -> None:
        self.participants: dict[str, Participant] = {}
        self.submissions: dict[tuple[str, str], list[dict[str, Any]]] = {}
        self.completed: dict[tuple[str, str], set[str]] = {}
        self.events: dict[str, list[dict[str, Any]]] = {}
        self.visible_events: dict[str, list[dict[str, Any]]] = {}
        self.evaluator_events: dict[str, list[dict[str, Any]]] = {}
        self.event_arrivals: dict[str, list[str]] = {}
        self.question_context: dict[str, str] = {}
        self.optional_unlocked: dict[tuple[str, str], set[str]] = {}
        self.active_scenario_id = DEFAULT_SCENARIO_ID
        # SSE subscriber queues hold preformatted event frames (str).
        self.streams: dict[str, set[asyncio.Queue[str]]] = {}

    def ensure_participant(
        self, participant_id: str, display_name: str | None = None
    ) -> Participant:
        participant = self.participants.get(participant_id)
        if participant is None:
            participant = Participant(
                participant_id=participant_id,
                display_name=display_name or participant_id,
            )
            self.participants[participant_id] = participant
        elif display_name and participant.display_name == participant_id:
            participant.display_name = display_name
        return participant

    def submissions_for(self, scenario_id: str, participant_id: str) -> list[dict[str, Any]]:
        return self.submissions.setdefault((scenario_id, participant_id), [])

    def completed_for(self, scenario_id: str, participant_id: str) -> set[str]:
        return self.completed.setdefault((scenario_id, participant_id), set())

    def optional_unlocked_for(self, scenario_id: str, participant_id: str) -> set[str]:
        return self.optional_unlocked.setdefault((scenario_id, participant_id), set())


state = ArenaState()
state.ensure_participant(DEFAULT_PARTICIPANT_ID, "Analyst 01")
