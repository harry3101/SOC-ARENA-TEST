"""Snapshot & export final participant standings when the hackathon finishes.

Each finish action writes a distinct timestamped CSV + JSON report under
`Backend/backend/data/exports/` so Operations Command can download the exact
frozen rankings recorded at event close.
"""

from __future__ import annotations

import csv
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.db.client import get_supabase, supabase_enabled
from app.services.auth_service import load_login_allowlist
from app.services.progress_service import get_progress
from app.services.state import state

EXPORTS_DIR = Path(__file__).resolve().parents[2] / "data" / "exports"
_SAFE_FILENAME_RE = re.compile(r"^final_standings_[A-Za-z0-9._-]+\.(csv|json)$")

CSV_COLUMNS = (
    "rank",
    "invited_rank",
    "participant_id",
    "display_name",
    "email",
    "status",
    "score",
    "completed_questions",
    "total_questions",
    "completion_percentage",
    "last_submission_at",
    "in_invited_roster",
)


def _fetch_account_emails() -> dict[str, str]:
    """Read participant email map from Supabase without touching password hashes."""
    if not supabase_enabled():
        return {}
    try:
        client = get_supabase()
        if client is None:
            return {}
        rows = (
            client.table("accounts")
            .select("username,email,participant_id")
            .execute()
            .data
            or []
        )
        mapping: dict[str, str] = {}
        for row in rows:
            email = str(row.get("email") or "").strip()
            if not email:
                continue
            username = str(row.get("username") or "").strip().lower()
            pid = str(row.get("participant_id") or "").strip().lower()
            if username:
                mapping[username] = email
            if pid:
                mapping[pid] = email
        return mapping
    except Exception:
        return {}


def _sort_key(item: dict[str, Any]) -> tuple[Any, ...]:
    last_sub = item.get("last_submission_at") or "9999-12-31T23:59:59Z"
    return (
        -int(item.get("score") or 0),
        -int(item.get("completed_questions") or 0),
        str(last_sub),
        str(item.get("display_name") or "").casefold(),
        str(item.get("participant_id") or ""),
    )


def _assign_competition_ranks(rows: list[dict[str, Any]], field: str) -> None:
    current_rank = 1
    for index, row in enumerate(rows):
        if index > 0 and int(row["score"]) < int(rows[index - 1]["score"]):
            current_rank = index + 1
        row[field] = current_rank


def _safe_scenario_slug(scenario_id: str) -> str:
    return re.sub(r"[^A-Za-z0-9_-]+", "_", scenario_id.strip()) or "SOC"


def build_final_standings_rows(scenario_id: str) -> list[dict[str, Any]]:
    emails = _fetch_account_emails()
    restrict, allowed_usernames = load_login_allowlist()

    rows: list[dict[str, Any]] = []
    for participant in state.participants.values():
        pid = participant.participant_id
        pid_key = pid.strip().lower()
        progress = get_progress(scenario_id, pid)
        history = progress.get("submissions") or []
        in_roster = (pid_key in allowed_usernames) if restrict else True
        rows.append(
            {
                "rank": 0,
                "invited_rank": "",
                "participant_id": pid,
                "display_name": participant.display_name,
                "email": emails.get(pid_key, ""),
                "status": participant.status,
                "score": int(progress.get("total_score") or 0),
                "completed_questions": int(progress.get("completed_questions") or 0),
                "total_questions": int(progress.get("total_questions") or 0),
                "completion_percentage": progress.get("completion_percentage") or 0,
                "last_submission_at": (
                    history[-1]["submitted_at"] if history else ""
                ),
                "in_invited_roster": in_roster,
            }
        )

    rows.sort(key=_sort_key)

    active_rows = [
        r for r in rows if str(r.get("status") or "").lower() != "terminated"
    ]
    _assign_competition_ranks(active_rows, "rank")

    invited_active = [r for r in active_rows if r["in_invited_roster"]]
    _assign_competition_ranks(invited_active, "invited_rank")

    return rows


def record_final_standings(scenario_id: str) -> dict[str, Any]:
    """Generate distinct timestamped CSV + JSON snapshots and return metadata."""
    EXPORTS_DIR.mkdir(parents=True, exist_ok=True)
    now_utc = datetime.now(timezone.utc)
    stamp = now_utc.strftime("%Y%m%d_%H%M%S")
    millis = f"{int((time.time() % 1) * 1000):03d}"
    slug = _safe_scenario_slug(scenario_id)
    stem = f"final_standings_{slug}_{stamp}_{millis}"
    csv_name = f"{stem}.csv"
    json_name = f"{stem}.json"
    csv_path = EXPORTS_DIR / csv_name
    json_path = EXPORTS_DIR / json_name

    rows = build_final_standings_rows(scenario_id)
    finished_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(CSV_COLUMNS))
        writer.writeheader()
        for row in rows:
            writer.writerow({col: row.get(col, "") for col in CSV_COLUMNS})

    json_payload = {
        "scenario_id": scenario_id,
        "finished_at": finished_iso,
        "participant_count": len(rows),
        "csv_file": csv_name,
        "standings": rows,
    }
    json_path.write_text(json.dumps(json_payload, indent=2), encoding="utf-8")

    return {
        "reportFile": csv_name,
        "jsonFile": json_name,
        "participantCount": len(rows),
        "finishedAtIso": finished_iso,
    }


def resolve_finish_report_path(filename: str) -> Path:
    """Validate and resolve a saved report filename strictly inside EXPORTS_DIR."""
    clean = Path(filename).name
    if clean != filename or not _SAFE_FILENAME_RE.match(clean):
        raise ValueError("Invalid report filename.")
    resolved = (EXPORTS_DIR / clean).resolve()
    exports_root = EXPORTS_DIR.resolve()
    if exports_root not in resolved.parents or not resolved.is_file():
        raise FileNotFoundError(f"Report not found: {clean}")
    return resolved


def list_finish_reports(scenario_id: str | None = None) -> list[dict[str, Any]]:
    if not EXPORTS_DIR.exists():
        return []
    slug_prefix = (
        f"final_standings_{_safe_scenario_slug(scenario_id)}_"
        if scenario_id
        else "final_standings_"
    )
    items: list[dict[str, Any]] = []
    for path in EXPORTS_DIR.iterdir():
        if not path.is_file():
            continue
        if not _SAFE_FILENAME_RE.match(path.name):
            continue
        if not path.name.startswith(slug_prefix):
            continue
        stat = path.stat()
        ext = path.suffix.lstrip(".").lower()
        participant_count: int | None = None
        if ext == "json":
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                count = data.get("participant_count")
                if isinstance(count, int):
                    participant_count = count
            except Exception:
                participant_count = None
        items.append(
            {
                "filename": path.name,
                "format": ext,
                "sizeBytes": stat.st_size,
                "createdAt": int(stat.st_mtime * 1000),
                "participantCount": participant_count,
            }
        )
    items.sort(key=lambda entry: entry["createdAt"], reverse=True)
    return items
