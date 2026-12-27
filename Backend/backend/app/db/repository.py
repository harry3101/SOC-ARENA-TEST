from __future__ import annotations

import logging
from typing import Any

from app.core.config import DEFAULT_PARTICIPANT_ID, SCENARIOS_DIR
from app.db.client import get_supabase, supabase_enabled
from app.services.state import Participant, iso_now

logger = logging.getLogger("soc_arena")


class ArenaRepository:
    """Write-through persistence for participants, submissions, and simulation runs."""

    def ensure_scenario(
        self,
        scenario_id: str,
        *,
        scenario_name: str | None = None,
        description: str = "",
        difficulty: str = "medium",
        total_points: int = 0,
        total_questions: int = 0,
    ) -> None:
        """Upsert a minimal scenarios row so FKs succeed before full seed/publish."""
        if not supabase_enabled():
            return
        client = get_supabase()
        assert client is not None
        if total_questions <= 0 or total_points <= 0:
            loaded_points, loaded_count = self._question_totals(scenario_id)
            total_points = total_points or loaded_points
            total_questions = total_questions or loaded_count
        client.table("scenarios").upsert(
            {
                "scenario_id": scenario_id,
                "scenario_name": scenario_name or scenario_id,
                "description": description,
                "difficulty": difficulty,
                "status": "published",
                "total_points": total_points,
                "total_questions": total_questions,
            }
        ).execute()
        self.ensure_questions(scenario_id)

    def _question_totals(self, scenario_id: str) -> tuple[int, int]:
        path = SCENARIOS_DIR / scenario_id / "questions.json"
        if not path.is_file():
            return 0, 0
        try:
            import json

            payload = json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception:
            return 0, 0
        if not isinstance(payload, list):
            return 0, 0
        points = 0
        count = 0
        for item in payload:
            if not isinstance(item, dict):
                continue
            count += 1
            try:
                points += int(item.get("points") or 10)
            except (TypeError, ValueError):
                points += 10
        return points, count

    def ensure_questions(self, scenario_id: str) -> None:
        """Batch-upsert public question rows so submission FKs succeed."""
        if not supabase_enabled():
            return
        path = SCENARIOS_DIR / scenario_id / "questions.json"
        if not path.is_file():
            return
        try:
            import json

            payload = json.loads(path.read_text(encoding="utf-8-sig"))
        except Exception:
            logger.exception("Failed to read questions for %s", scenario_id)
            return
        if not isinstance(payload, list) or not payload:
            return
        rows: list[dict[str, Any]] = []
        for index, item in enumerate(payload, start=1):
            if not isinstance(item, dict):
                continue
            question_id = str(item.get("question_id") or item.get("id") or "").strip()
            if not question_id:
                continue
            rows.append(
                {
                    "scenario_id": scenario_id,
                    "question_id": question_id,
                    "phase_id": item.get("phase_id"),
                    "question_text": str(
                        item.get("prompt") or item.get("question_text") or question_id
                    ),
                    "question_type": str(
                        item.get("answer_type") or item.get("question_type") or "string"
                    ),
                    "points": int(item.get("points") or 10),
                    "status": "published",
                    "sort_order": int(item.get("order") or index),
                    "description": str(item.get("description") or ""),
                }
            )
        if not rows:
            return
        client = get_supabase()
        assert client is not None
        client.table("questions").upsert(rows).execute()

    def hydrate(self, state: Any) -> None:
        if not supabase_enabled():
            logger.warning("Supabase not configured — using in-memory arena state")
            return
        client = get_supabase()
        assert client is not None

        participants = (
            client.table("participants").select("*").order("created_at").execute().data
            or []
        )
        for row in participants:
            state.participants[row["participant_id"]] = Participant(
                participant_id=row["participant_id"],
                display_name=row["display_name"],
                status=row.get("status") or "active",
                created_at=row.get("created_at") or iso_now(),
                terminated_at=row.get("terminated_at"),
                avatar_url=row.get("avatar_url"),
            )

        if DEFAULT_PARTICIPANT_ID not in state.participants:
            self.upsert_participant(
                state,
                DEFAULT_PARTICIPANT_ID,
                "Analyst 01",
                team_name="Blue Team Alpha",
            )

        submissions = (
            client.table("submissions")
            .select("*")
            .order("submitted_at")
            .execute()
            .data
            or []
        )
        state.submissions.clear()
        for row in submissions:
            key = (row["scenario_id"], row["participant_id"])
            state.submissions.setdefault(key, []).append(
                {
                    "id": str(row["id"]),
                    "question_id": row["question_id"],
                    "submitted_at": row["submitted_at"],
                    "correct": bool(row["correct"]),
                    "points_awarded": int(row["points_awarded"] or 0),
                }
            )

        completed_rows = (
            client.table("completed_questions").select("*").execute().data or []
        )
        state.completed.clear()
        for row in completed_rows:
            key = (row["scenario_id"], row["participant_id"])
            state.completed.setdefault(key, set()).add(row["question_id"])

        logger.warning(
            "Hydrated arena state from Supabase | participants=%s submissions=%s",
            len(state.participants),
            len(submissions),
        )

    def upsert_participant(
        self,
        state: Any,
        participant_id: str,
        display_name: str | None = None,
        *,
        team_name: str | None = None,
        status: str | None = None,
        avatar_url: str | None | object = ...,
    ) -> Participant:
        participant = state.ensure_participant(participant_id, display_name)
        if status:
            participant.status = status
            participant.terminated_at = (
                iso_now() if status == "terminated" else None
            )
        if avatar_url is not ...:
            participant.avatar_url = avatar_url  # type: ignore[assignment]
        if not supabase_enabled():
            return participant

        client = get_supabase()
        assert client is not None
        payload: dict[str, Any] = {
            "participant_id": participant.participant_id,
            "display_name": participant.display_name,
            "username": participant.display_name,
            "status": participant.status,
            "terminated_at": participant.terminated_at,
            "last_active_at": iso_now(),
            "avatar_url": participant.avatar_url,
        }
        if team_name is not None:
            payload["team_name"] = team_name
        client.table("participants").upsert(payload).execute()
        return participant

    def set_participant_status(
        self, state: Any, participant_id: str, status: str
    ) -> Participant:
        return self.upsert_participant(state, participant_id, status=status)

    def set_participant_avatar(
        self, state: Any, participant_id: str, avatar_url: str | None
    ) -> Participant:
        return self.upsert_participant(
            state, participant_id, avatar_url=avatar_url
        )

    def append_submission(
        self,
        state: Any,
        *,
        scenario_id: str,
        participant_id: str,
        question_id: str,
        correct: bool,
        points_awarded: int,
        answer: Any = None,
        report: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        history = state.submissions_for(scenario_id, participant_id)
        record = {
            "id": f"submission-{len(history) + 1}",
            "question_id": question_id,
            "submitted_at": iso_now(),
            "correct": correct,
            "points_awarded": points_awarded,
        }
        history.append(record)

        if not supabase_enabled():
            return record

        client = get_supabase()
        assert client is not None
        self.ensure_scenario(scenario_id)
        inserted = (
            client.table("submissions")
            .insert(
                {
                    "scenario_id": scenario_id,
                    "participant_id": participant_id,
                    "question_id": question_id,
                    "answer": answer,
                    "submitted_answer": answer,
                    "normalized_answer": answer,
                    "correct": correct,
                    "points_awarded": points_awarded,
                    "submitted_at": record["submitted_at"],
                    "evaluated_at": record["submitted_at"],
                    "report": report or {},
                }
            )
            .execute()
            .data
            or []
        )
        if inserted:
            record["id"] = str(inserted[0]["id"])

        # Touch activity + ensure scores row exists (DB trigger also recalculates)
        client.table("participants").update(
            {"last_active_at": record["submitted_at"]}
        ).eq("participant_id", participant_id).execute()
        client.table("audit_logs").insert(
            {
                "actor_type": "participant",
                "actor_id": participant_id,
                "action": "answer_submitted",
                "scenario_id": scenario_id,
                "participant_id": participant_id,
                "resource_type": "question",
                "resource_id": question_id,
                "detail": {
                    "correct": correct,
                    "points_awarded": points_awarded,
                },
            }
        ).execute()
        return record

    def mark_completed(
        self,
        state: Any,
        *,
        scenario_id: str,
        participant_id: str,
        question_id: str,
        points_awarded: int,
    ) -> None:
        completed = state.completed_for(scenario_id, participant_id)
        if question_id in completed:
            return
        completed.add(question_id)
        if not supabase_enabled():
            return
        client = get_supabase()
        assert client is not None
        client.table("completed_questions").upsert(
            {
                "scenario_id": scenario_id,
                "participant_id": participant_id,
                "question_id": question_id,
                "points_awarded": points_awarded,
                "completed_at": iso_now(),
            }
        ).execute()

    def reset_participant_progress(
        self, state: Any, participant_id: str, scenario_id: str
    ) -> None:
        state.submissions[(scenario_id, participant_id)] = []
        state.completed[(scenario_id, participant_id)] = set()
        state.optional_unlocked[(scenario_id, participant_id)] = set()
        if not supabase_enabled():
            return
        client = get_supabase()
        assert client is not None
        (
            client.table("submissions")
            .delete()
            .eq("scenario_id", scenario_id)
            .eq("participant_id", participant_id)
            .execute()
        )
        (
            client.table("completed_questions")
            .delete()
            .eq("scenario_id", scenario_id)
            .eq("participant_id", participant_id)
            .execute()
        )

    def reset_phase_progress(
        self, state: Any, scenario_id: str, question_ids: list[str]
    ) -> int:
        """Clear all participants' answers/completions for one phase's questions."""
        qset = {str(qid) for qid in question_ids if str(qid).strip()}
        if not qset:
            return 0
        removed = 0
        for key, history in list(state.submissions.items()):
            if key[0] != scenario_id:
                continue
            before = len(history)
            filtered = [row for row in history if str(row.get("question_id")) not in qset]
            removed += before - len(filtered)
            state.submissions[key] = filtered
        for key, done in list(state.completed.items()):
            if key[0] != scenario_id:
                continue
            state.completed[key] = {qid for qid in done if qid not in qset}
        for key, unlocked in list(state.optional_unlocked.items()):
            if key[0] != scenario_id:
                continue
            state.optional_unlocked[key] = {qid for qid in unlocked if qid not in qset}

        if not supabase_enabled():
            return removed
        client = get_supabase()
        assert client is not None
        qlist = sorted(qset)
        (
            client.table("submissions")
            .delete()
            .eq("scenario_id", scenario_id)
            .in_("question_id", qlist)
            .execute()
        )
        (
            client.table("completed_questions")
            .delete()
            .eq("scenario_id", scenario_id)
            .in_("question_id", qlist)
            .execute()
        )
        return removed

    def reset_all_progress(self, state: Any, scenario_id: str) -> int:
        """Clear all participants' answers, completions, and scores for a scenario."""
        removed = 0
        for key, history in list(state.submissions.items()):
            if key[0] != scenario_id:
                continue
            removed += len(history)
            state.submissions[key] = []
        for key in list(state.completed.keys()):
            if key[0] == scenario_id:
                state.completed[key] = set()
        for key in list(state.optional_unlocked.keys()):
            if key[0] == scenario_id:
                state.optional_unlocked[key] = set()

        if not supabase_enabled():
            return removed
        client = get_supabase()
        assert client is not None
        (
            client.table("submissions")
            .delete()
            .eq("scenario_id", scenario_id)
            .execute()
        )
        (
            client.table("completed_questions")
            .delete()
            .eq("scenario_id", scenario_id)
            .execute()
        )
        return removed

    def save_simulation_run(
        self,
        *,
        run_id: str,
        scenario_id: str,
        mode: str,
        status: str,
        started_at: str,
        duration_seconds: int,
        phase: dict[str, Any],
        stopped_at: str | None = None,
        elapsed_seconds: int = 0,
    ) -> None:
        if not supabase_enabled():
            return
        client = get_supabase()
        assert client is not None
        self.ensure_scenario(scenario_id)
        client.table("simulation_runs").upsert(
            {
                "run_id": run_id,
                "scenario_id": scenario_id,
                "mode": mode,
                "status": status,
                "started_at": started_at,
                "stopped_at": stopped_at,
                "duration_seconds": duration_seconds,
                "elapsed_seconds": elapsed_seconds,
                "phase": phase,
                "current_phase": (phase or {}).get("id") or (phase or {}).get("name"),
                "phase_started_at": (phase or {}).get("started_at") or started_at,
            }
        ).execute()

    def update_simulation_run(
        self,
        *,
        run_id: str,
        status: str,
        stopped_at: str | None = None,
        elapsed_seconds: int | None = None,
    ) -> None:
        if not supabase_enabled():
            return
        client = get_supabase()
        assert client is not None
        payload: dict[str, Any] = {"status": status}
        if stopped_at is not None:
            payload["stopped_at"] = stopped_at
        if elapsed_seconds is not None:
            payload["elapsed_seconds"] = elapsed_seconds
        client.table("simulation_runs").update(payload).eq("run_id", run_id).execute()


arena_repository = ArenaRepository()
