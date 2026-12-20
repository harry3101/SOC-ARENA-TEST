"""Per-slot marks, optional questions, and negative-mark rules."""

from __future__ import annotations

import re
from typing import Any

from app.core.config import FREE_ATTEMPTS_PER_QUESTION, NEGATIVE_MARK_POINTS

# Q1–Q5 marks inside each phase (or scenario order when unphased).
QUESTION_POINTS_BY_SLOT = {1: 2, 2: 3, 3: 4, 4: 5, 5: 10}
OPTIONAL_SLOT = 6
OPTIONAL_DEFAULT_POINTS = 10
LOCKED_OPTIONAL_PROMPT = (
    "Optional question. It unlocks after every other question in this phase "
    "is solved while phase time remains."
)

_SLOT_RE = re.compile(r"Q0*(\d+)\s*$", re.IGNORECASE)
_PHASE_RE = re.compile(r"(?:PHASE[-_\s]?|P)0*(\d+)", re.IGNORECASE)


def question_slot(question_id: str, order: int | None = None) -> int:
    match = _SLOT_RE.search(str(question_id or "").strip())
    if match:
        return int(match.group(1))
    if order and order > 0:
        return int(order)
    return 1


def is_optional_question(question: dict[str, Any]) -> bool:
    raw = question.get("raw") if isinstance(question.get("raw"), dict) else {}
    if question.get("optional") is True or raw.get("optional") is True:
        return True
    slot = question_slot(str(question.get("id") or ""), question.get("order"))
    return slot >= OPTIONAL_SLOT


def points_for_question(question: dict[str, Any]) -> int:
    if is_optional_question(question):
        try:
            explicit = int(question.get("points") or 0)
        except (TypeError, ValueError):
            explicit = 0
        return explicit if explicit > 0 else OPTIONAL_DEFAULT_POINTS
    slot = question_slot(str(question.get("id") or ""), question.get("order"))
    if slot in QUESTION_POINTS_BY_SLOT:
        return QUESTION_POINTS_BY_SLOT[slot]
    try:
        return int(question.get("points") or QUESTION_POINTS_BY_SLOT[5])
    except (TypeError, ValueError):
        return QUESTION_POINTS_BY_SLOT[5]


def negative_mark_points(question: dict[str, Any]) -> int:
    if is_optional_question(question):
        return 0
    return NEGATIVE_MARK_POINTS


def phase_number_for_question(question: dict[str, Any]) -> int | None:
    for value in (question.get("phase_id"), question.get("id")):
        if value is None:
            continue
        match = _PHASE_RE.search(str(value))
        if match:
            number = int(match.group(1))
            if number > 0:
                return number
    return None


def apply_question_scoring(question: dict[str, Any]) -> dict[str, Any]:
    decorated = dict(question)
    optional = is_optional_question(decorated)
    decorated["optional"] = optional
    decorated["points"] = points_for_question(decorated)
    decorated["negative_mark_points"] = negative_mark_points(decorated)
    decorated["free_attempts"] = FREE_ATTEMPTS_PER_QUESTION
    decorated["locked"] = bool(decorated.get("locked"))
    return decorated


def redact_locked_optional(question: dict[str, Any]) -> dict[str, Any]:
    redacted = dict(question)
    redacted["locked"] = True
    redacted["prompt"] = LOCKED_OPTIONAL_PROMPT
    redacted["answer_fields"] = []
    raw = dict(redacted.get("raw") or {}) if isinstance(redacted.get("raw"), dict) else {}
    raw["prompt"] = LOCKED_OPTIONAL_PROMPT
    raw["locked"] = True
    raw.pop("description", None)
    redacted["raw"] = raw
    redacted["description"] = LOCKED_OPTIONAL_PROMPT
    return redacted
