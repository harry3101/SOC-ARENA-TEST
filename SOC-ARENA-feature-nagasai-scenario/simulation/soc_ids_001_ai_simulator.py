"""
SOC-IDS-001 Phase & Sub-Phase AI Telemetry Simulator & Validator
================================================================
Cyber Kill Chain sub-phase simulator for SOC-IDS-001 (100 total events):
  1. Strict 5-phase sequential kill chain (PHASE-01 to PHASE-05, 20 events each)
  2. Active sub-phases per phase matching the project event-count summary:
       - PHASE-01 (Initial Foothold):             INITIAL_ACCESS (3) -> RECON (10) -> EXECUTION (7)     [no EXFILTRATION]
       - PHASE-02 (IDS Rule Suppression):         INITIAL_ACCESS (6) -> RECON (8)  -> EXECUTION (6)     [no EXFILTRATION]
       - PHASE-03 (Internal Pivot to SRV-INT-01): INITIAL_ACCESS (5) -> RECON (10) -> EXECUTION (5)     [no EXFILTRATION]
       - PHASE-04 (Database Query & Export):      INITIAL_ACCESS (4) -> RECON (10) -> EXECUTION (6)     [no EXFILTRATION]
       - PHASE-05 (Staging & Exfiltration):       RECON (10) -> EXECUTION (8) -> EXFILTRATION (2)       [no INITIAL_ACCESS]
  3. Attacker-bar sub-phase simulation with persistent scroll history:
       - While the attacker bar is on an active sub-phase (e.g., RECON), ONLY that sub-phase's
         logs are simulated/emitted.
       - Moving to the next sub-phase appends new logs to `cumulative_logs` (`get_visible_logs()`)
         without removing earlier logs.
       - Zero-event sub-phases (EXFILTRATION in Phases 1–4, INITIAL_ACCESS in Phase 5) are
         skipped automatically and will never trigger LLM generation or emit logs.
       - Idempotent: re-calling an already-simulated sub-phase creates 0 duplicate sub-phases/logs.

Usage:
  1. Built-in self-test:
       python soc_ids_001_ai_simulator.py

  2. Run an attacker-bar sub-phase simulation demo:
       python soc_ids_001_ai_simulator.py --demo

  3. Validate sub-phase folder structure (PHASE-01/01-INITIAL_ACCESS.json, etc.):
       python soc_ids_001_ai_simulator.py --validate-subphases-dir path/to/subphases_root

  4. Simulate live from actual sub-phase JSON folder (shows attacker bar + cumulative scroll):
       python soc_ids_001_ai_simulator.py --simulate-subphases-dir path/to/subphases_root --delay 0.1
"""

from __future__ import annotations

import argparse
import json
import re
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Iterator, Optional

SCENARIO_ID = "SOC-IDS-001"
EXECUTION_MODE = "STRICT_SEQUENTIAL_KILL_CHAIN"

PHASE_ORDER = ("PHASE-01", "PHASE-02", "PHASE-03", "PHASE-04", "PHASE-05")

SUBPHASE_TITLES: dict[str, str] = {
    "INITIAL_ACCESS": "Initial Access",
    "RECON": "Reconnaissance",
    "EXECUTION": "Execution",
    "EXFILTRATION": "Exfiltration",
}

# Exact sub-phase order, file mapping, and expected event counts (total = 100 events).
# Zero-event sub-phases (EXFILTRATION in Phases 1-4, INITIAL_ACCESS in Phase 5) are marked
# with expected_event_count = 0 so the simulator skips them and never generates logs for them.
PHASE_SUBPHASES: dict[str, list[dict[str, Any]]] = {
    "PHASE-01": [
        {"subphase_id": "INITIAL_ACCESS", "subphase_title": "Initial Access", "file": "PHASE-01/01-INITIAL_ACCESS.json", "expected_event_count": 3},
        {"subphase_id": "RECON", "subphase_title": "Reconnaissance", "file": "PHASE-01/02-RECON.json", "expected_event_count": 10},
        {"subphase_id": "EXECUTION", "subphase_title": "Execution", "file": "PHASE-01/03-EXECUTION.json", "expected_event_count": 7},
        {"subphase_id": "EXFILTRATION", "subphase_title": "Exfiltration", "file": "PHASE-01/04-EXFILTRATION.json", "expected_event_count": 0},
    ],
    "PHASE-02": [
        {"subphase_id": "INITIAL_ACCESS", "subphase_title": "Initial Access", "file": "PHASE-02/01-INITIAL_ACCESS.json", "expected_event_count": 6},
        {"subphase_id": "RECON", "subphase_title": "Reconnaissance", "file": "PHASE-02/02-RECON.json", "expected_event_count": 8},
        {"subphase_id": "EXECUTION", "subphase_title": "Execution", "file": "PHASE-02/03-EXECUTION.json", "expected_event_count": 6},
        {"subphase_id": "EXFILTRATION", "subphase_title": "Exfiltration", "file": "PHASE-02/04-EXFILTRATION.json", "expected_event_count": 0},
    ],
    "PHASE-03": [
        {"subphase_id": "INITIAL_ACCESS", "subphase_title": "Initial Access", "file": "PHASE-03/01-INITIAL_ACCESS.json", "expected_event_count": 5},
        {"subphase_id": "RECON", "subphase_title": "Reconnaissance", "file": "PHASE-03/02-RECON.json", "expected_event_count": 10},
        {"subphase_id": "EXECUTION", "subphase_title": "Execution", "file": "PHASE-03/03-EXECUTION.json", "expected_event_count": 5},
        {"subphase_id": "EXFILTRATION", "subphase_title": "Exfiltration", "file": "PHASE-03/04-EXFILTRATION.json", "expected_event_count": 0},
    ],
    "PHASE-04": [
        {"subphase_id": "INITIAL_ACCESS", "subphase_title": "Initial Access", "file": "PHASE-04/01-INITIAL_ACCESS.json", "expected_event_count": 4},
        {"subphase_id": "RECON", "subphase_title": "Reconnaissance", "file": "PHASE-04/02-RECON.json", "expected_event_count": 10},
        {"subphase_id": "EXECUTION", "subphase_title": "Execution", "file": "PHASE-04/03-EXECUTION.json", "expected_event_count": 6},
        {"subphase_id": "EXFILTRATION", "subphase_title": "Exfiltration", "file": "PHASE-04/04-EXFILTRATION.json", "expected_event_count": 0},
    ],
    "PHASE-05": [
        {"subphase_id": "RECON", "subphase_title": "Reconnaissance", "file": "PHASE-05/01-RECON.json", "expected_event_count": 10},
        {"subphase_id": "INITIAL_ACCESS", "subphase_title": "Initial Access", "file": "PHASE-05/02-INITIAL_ACCESS.json", "expected_event_count": 0},
        {"subphase_id": "EXECUTION", "subphase_title": "Execution", "file": "PHASE-05/03-EXECUTION.json", "expected_event_count": 8},
        {"subphase_id": "EXFILTRATION", "subphase_title": "Exfiltration", "file": "PHASE-05/04-EXFILTRATION.json", "expected_event_count": 2},
    ],
}

PHASE_BOUNDARIES: dict[str, dict[str, Any]] = {
    "PHASE-01": {
        "requires_confirmed": None,
        "event_id_prefix": "EVT-01",
        "stage": "Initial Foothold",
        "time_window": ("2026-11-18T09:10:00Z", "2026-11-18T09:13:19Z"),
        "allowed_hosts": ["WS-014"],
        "allowed_ips": ["10.20.1.14", "10.20.1.1", "10.20.1.50"],
        "allowed_users": ["unit", "unit_ops", "analyst-user"],
        "forbidden_hosts": ["IDS-SENSOR-01", "SRV-INT-01", "DB-SRV-01"],
        "forbidden_keywords": [
            "suricata",
            "threshold.config",
            "usermod",
            "psql",
            "customer_export.csv",
            "internal_audit_export.tar.gz",
            "203.0.113.80",
        ],
    },
    "PHASE-02": {
        "requires_confirmed": "PHASE-01",
        "event_id_prefix": "EVT-1",
        "stage": "IDS Rule Suppression",
        "time_window": ("2026-11-18T09:13:20Z", "2026-11-18T09:19:59Z"),
        "allowed_hosts": ["WS-014", "IDS-SENSOR-01"],
        "allowed_ips": ["10.20.1.14", "10.20.1.50"],
        "allowed_users": ["unit", "analyst-user", "ids_admin", "root"],
        "forbidden_hosts": ["SRV-INT-01", "DB-SRV-01"],
        "forbidden_keywords": [
            "10.20.2.10",
            "10.20.2.20",
            "usermod",
            "psql",
            "customer_export.csv",
            "internal_audit_export.tar.gz",
            "203.0.113.80",
        ],
    },
    "PHASE-03": {
        "requires_confirmed": "PHASE-02",
        "event_id_prefix": "EVT-2",
        "stage": "Internal Pivot to SRV-INT-01",
        "time_window": ("2026-11-18T09:20:00Z", "2026-11-18T09:24:44Z"),
        "allowed_hosts": ["IDS-SENSOR-01", "SRV-INT-01"],
        "allowed_ips": ["10.20.1.50", "10.20.2.10", "10.20.2.20"],
        "allowed_users": ["ids_admin", "srv_admin", "root"],
        "forbidden_hosts": ["WS-014", "DB-SRV-01"],
        "forbidden_keywords": [
            "suricata",
            "customer_export.csv",
            "internal_audit_export.tar.gz",
            "203.0.113.80",
        ],
    },
    "PHASE-04": {
        "requires_confirmed": "PHASE-03",
        "event_id_prefix": "EVT-3",
        "stage": "Database Query & Export",
        "time_window": ("2026-11-18T09:24:45Z", "2026-11-18T09:29:44Z"),
        "allowed_hosts": ["SRV-INT-01", "DB-SRV-01"],
        "allowed_ips": ["10.20.2.10", "10.20.2.20"],
        "allowed_users": ["srv_admin", "db_backup_svc", "postgres"],
        "forbidden_hosts": ["WS-014", "IDS-SENSOR-01"],
        "forbidden_keywords": [
            "suricata",
            "usermod",
            "tar",
            "curl",
            "internal_audit_export.tar.gz",
            "203.0.113.80",
        ],
    },
    "PHASE-05": {
        "requires_confirmed": "PHASE-04",
        "event_id_prefix": "EVT-4",
        "stage": "Staging & Exfiltration",
        "time_window": ("2026-11-18T09:29:45Z", "2026-11-18T09:35:00Z"),
        "allowed_hosts": ["SRV-INT-01"],
        "allowed_ips": ["10.20.2.10", "203.0.113.80", "10.20.1.1"],
        "allowed_users": ["srv_admin"],
        "forbidden_hosts": ["WS-014", "IDS-SENSOR-01", "DB-SRV-01"],
        "forbidden_keywords": [
            "suricata",
            "usermod",
            "psql",
            "10.20.1.14",
            "10.20.1.50",
        ],
    },
}


def _extract_events_from_json(parsed: Any) -> list[dict[str, Any]]:
    if isinstance(parsed, list):
        return parsed
    if isinstance(parsed, dict):
        if isinstance(parsed.get("events"), list):
            return parsed["events"]
        if isinstance(parsed.get("logs"), list):
            return parsed["logs"]
    raise ValueError("JSON payload must be a list of events or an object with 'events'/'logs'.")


def _get_event_id(event: dict[str, Any]) -> Optional[str]:
    return event.get("event_id") or event.get("id") or event.get("log_id")


def _get_hostname(event: dict[str, Any]) -> Optional[str]:
    return event.get("hostname") or event.get("host")


def _infer_prefix(event_id: str) -> str:
    match = re.match(r"^([A-Za-z]+-0?[1-9])", event_id)
    return match.group(1) if match else event_id[:5]


def _detect_phase_from_path(path: Path) -> Optional[str]:
    match = re.search(r"PHASE[-_]?0?([1-5])", path.name, flags=re.IGNORECASE)
    if match:
        return f"PHASE-0{match.group(1)}"
    return None


class PhaseSimulatorGuard:
    """Enforces strict phase & sub-phase gating, schema consistency, and zero cross-phase leakage."""

    def __init__(
        self,
        boundaries: Optional[dict[str, dict[str, Any]]] = None,
        subphases: Optional[dict[str, list[dict[str, Any]]]] = None,
        scenario_id: str = SCENARIO_ID,
    ) -> None:
        self.scenario_id = scenario_id
        self.phases = boundaries or {k: dict(v) for k, v in PHASE_BOUNDARIES.items()}
        self.subphases = subphases or {
            k: [dict(sp) for sp in v] for k, v in PHASE_SUBPHASES.items()
        }
        self._seen_event_ids: set[str] = set()

    @classmethod
    def from_project_dir(
        cls, project_dir: Path, scenario_id: str = SCENARIO_ID
    ) -> "PhaseSimulatorGuard":
        """Derives/syncs phase boundaries directly from flat project phase JSON files."""
        boundaries = {k: dict(v) for k, v in PHASE_BOUNDARIES.items()}

        for json_file in sorted(project_dir.glob("*.json")):
            phase_id = _detect_phase_from_path(json_file)
            if not phase_id or phase_id not in boundaries:
                continue

            parsed = json.loads(json_file.read_text(encoding="utf-8-sig"))
            events = _extract_events_from_json(parsed)
            if not events:
                continue

            timestamps = sorted(
                e["timestamp"] for e in events if isinstance(e, dict) and e.get("timestamp")
            )
            hosts = sorted({_get_hostname(e) for e in events if isinstance(e, dict) and _get_hostname(e)})
            users = sorted({e.get("username") for e in events if isinstance(e, dict) and e.get("username")})
            ips = sorted(
                {
                    e.get(field)
                    for e in events
                    if isinstance(e, dict)
                    for field in ("source_ip", "destination_ip")
                    if e.get(field)
                }
            )
            eids = [_get_event_id(e) for e in events if isinstance(e, dict) and _get_event_id(e)]

            rule = boundaries[phase_id]
            if timestamps:
                rule["time_window"] = (timestamps[0], timestamps[-1])
            if hosts:
                rule["allowed_hosts"] = hosts
            if users:
                rule["allowed_users"] = users
            if ips:
                rule["allowed_ips"] = ips
            if eids:
                rule["event_id_prefix"] = _infer_prefix(eids[0])

        return cls(boundaries=boundaries, scenario_id=scenario_id)

    @staticmethod
    def _parse_ts(ts: str) -> datetime:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))

    def is_phase_unlocked(self, phase_id: str, completed_phases: set[str]) -> bool:
        rule = self.phases.get(phase_id)
        if not rule:
            return False
        prereq = rule["requires_confirmed"]
        return prereq is None or prereq in completed_phases

    def get_subphase_order(self, phase_id: str, include_empty: bool = False) -> list[str]:
        """Returns ordered sub-phase IDs for a phase. Skips 0-event sub-phases by default."""
        if phase_id not in self.subphases:
            raise ValueError(f"Unknown phase_id: {phase_id}")
        return [
            sp["subphase_id"]
            for sp in self.subphases[phase_id]
            if include_empty or sp.get("expected_event_count", 1) > 0
        ]

    def get_active_subphases(self, phase_id: str) -> list[dict[str, Any]]:
        """Returns only sub-phases that have events assigned (excludes 0-event sub-phases)."""
        if phase_id not in self.subphases:
            raise ValueError(f"Unknown phase_id: {phase_id}")
        return [
            sp for sp in self.subphases[phase_id] if sp.get("expected_event_count", 1) > 0
        ]

    def get_subphase_meta(self, phase_id: str, subphase_id: str) -> dict[str, Any]:
        for sp in self.subphases.get(phase_id, []):
            if sp["subphase_id"] == subphase_id:
                return sp
        raise ValueError(f"Unknown subphase '{subphase_id}' for {phase_id}")

    def is_subphase_active(self, phase_id: str, subphase_id: str) -> bool:
        meta = self.get_subphase_meta(phase_id, subphase_id)
        return meta.get("expected_event_count", 1) > 0

    def build_scoped_prompt(
        self,
        phase_id: str,
        completed_phases: set[str],
        subphase_id: Optional[str] = None,
    ) -> str:
        """Builds a single-phase or single-subphase LLM prompt with zero cross-phase leakage."""
        if not self.is_phase_unlocked(phase_id, completed_phases):
            prereq = self.phases.get(phase_id, {}).get("requires_confirmed")
            raise PermissionError(
                f"{phase_id} is locked until prerequisite {prereq} is confirmed."
            )

        rule = self.phases[phase_id]
        start_ts, end_ts = rule["time_window"]
        prefix = rule["event_id_prefix"]

        subphase_block = ""
        if subphase_id:
            sp_meta = self.get_subphase_meta(phase_id, subphase_id)
            if sp_meta.get("expected_event_count", 1) == 0:
                raise ValueError(
                    f"Sub-phase '{subphase_id}' has 0 events in {phase_id} and must not be simulated."
                )
            subphase_block = (
                f"ACTIVE SUB-PHASE ONLY: {subphase_id} ({sp_meta['subphase_title']})\n"
                f"Expected event count: {sp_meta['expected_event_count']}\n"
                f"Generate ONLY telemetry belonging to the '{sp_meta['subphase_title']}' kill-chain step.\n"
                f"Do NOT include logs from other sub-phases of {phase_id}.\n"
                f"Include \"subphase_id\": \"{subphase_id}\" on every event.\n\n"
            )

        return (
            f"You are a synthetic SOC telemetry generator for scenario {self.scenario_id}.\n"
            f"ACTIVE PHASE ONLY: {phase_id} - {rule['stage']}\n"
            f"{subphase_block}"
            f"STRICT OUTPUT RULES:\n"
            f"1. Generate telemetry ONLY for {phase_id}. Do NOT include events from earlier or later phases.\n"
            f"2. Return ONLY a valid JSON object with keys: scenario_id, phase_id, events (array).\n"
            f"3. Every event MUST include: event_id, scenario_id, phase_id, timestamp, hostname, event_type, message.\n"
            f"4. Use sequential, unique event_id values starting with '{prefix}' (e.g., {prefix}01 or {prefix}001).\n"
            f"5. Timestamps MUST be UTC ISO-8601 in ascending order between {start_ts} and {end_ts}.\n"
            f"6. Allowed hosts ONLY: {rule['allowed_hosts']}.\n"
            f"7. Allowed IPs ONLY: {rule['allowed_ips']}.\n"
            f"8. Allowed users ONLY: {rule['allowed_users']}.\n"
            f"9. NEVER reference forbidden hosts: {rule['forbidden_hosts']}.\n"
            f"10. NEVER reference forbidden keywords: {rule['forbidden_keywords']}.\n"
            f"11. Escape all double quotes inside command_line and message strings so JSON is strictly valid.\n"
        )

    def validate_and_filter_logs(
        self,
        phase_id: str,
        logs: list[dict[str, Any]],
        reset_seen_for_phase: bool = False,
        subphase_id: Optional[str] = None,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Validates raw events and returns (valid_logs, rejected_logs_with_reasons)."""
        if phase_id not in self.phases:
            raise ValueError(f"Unknown phase_id: {phase_id}")
        if subphase_id:
            sp_meta = self.get_subphase_meta(phase_id, subphase_id)
            if sp_meta.get("expected_event_count", 1) == 0:
                rejected_empty = [
                    {
                        "index": idx,
                        "event_id": _get_event_id(ev) if isinstance(ev, dict) else None,
                        "reasons": [
                            f"subphase '{subphase_id}' is not active in {phase_id} (expected 0 events)"
                        ],
                    }
                    for idx, ev in enumerate(logs)
                ]
                return [], rejected_empty

        rule = self.phases[phase_id]
        start_ts = self._parse_ts(rule["time_window"][0])
        end_ts = self._parse_ts(rule["time_window"][1])
        expected_prefix = rule["event_id_prefix"]

        if reset_seen_for_phase:
            self._seen_event_ids = {
                eid for eid in self._seen_event_ids if not eid.startswith(expected_prefix)
            }

        valid_logs: list[dict[str, Any]] = []
        rejected: list[dict[str, Any]] = []

        for idx, raw_log in enumerate(logs):
            reasons: list[str] = []

            if not isinstance(raw_log, dict):
                rejected.append({"index": idx, "event_id": None, "reasons": ["event is not a JSON object"]})
                continue

            event_id = _get_event_id(raw_log)
            if not event_id:
                reasons.append("missing required field: event_id")
            elif not isinstance(event_id, str) or not event_id.startswith(expected_prefix):
                reasons.append(f"event_id '{event_id}' must start with '{expected_prefix}'")
            elif event_id in self._seen_event_ids:
                reasons.append(f"duplicate event_id detected: {event_id}")

            hostname = _get_hostname(raw_log)
            if not hostname:
                reasons.append("missing required field: hostname")
            elif hostname not in rule["allowed_hosts"]:
                reasons.append(f"out-of-scope hostname: {hostname}")

            for field in ("timestamp", "event_type", "message"):
                if not raw_log.get(field):
                    reasons.append(f"missing required field: {field}")

            if raw_log.get("scenario_id") and raw_log.get("scenario_id") != self.scenario_id:
                reasons.append(f"wrong scenario_id: {raw_log.get('scenario_id')}")

            if raw_log.get("phase_id") and raw_log.get("phase_id") != phase_id:
                reasons.append(f"wrong phase_id: {raw_log.get('phase_id')}")

            if subphase_id and raw_log.get("subphase_id") and raw_log.get("subphase_id") != subphase_id:
                reasons.append(
                    f"wrong subphase_id: {raw_log.get('subphase_id')} (expected {subphase_id})"
                )

            ts_raw = raw_log.get("timestamp")
            if ts_raw:
                try:
                    ts = self._parse_ts(ts_raw)
                    if not (start_ts <= ts <= end_ts):
                        reasons.append(f"timestamp out of window: {ts_raw}")
                except ValueError:
                    reasons.append(f"invalid ISO-8601 timestamp: {ts_raw}")

            user = raw_log.get("username")
            if user and user not in rule["allowed_users"]:
                reasons.append(f"out-of-scope username: {user}")

            for ip_field in ("source_ip", "destination_ip"):
                ip_val = raw_log.get(ip_field)
                if ip_val and ip_val not in rule["allowed_ips"]:
                    reasons.append(f"out-of-scope {ip_field}: {ip_val}")

            serialized = json.dumps(raw_log).lower()
            for kw in rule["forbidden_keywords"]:
                if kw.lower() in serialized:
                    reasons.append(f"forbidden keyword leaked: {kw}")
            for fh in rule["forbidden_hosts"]:
                if fh.lower() in serialized:
                    reasons.append(f"forbidden host leaked: {fh}")

            if reasons:
                rejected.append({"index": idx, "event_id": event_id, "reasons": reasons})
            else:
                self._seen_event_ids.add(event_id)
                enriched = dict(raw_log)
                if subphase_id:
                    enriched.setdefault("subphase_id", subphase_id)
                    enriched.setdefault("subphase_title", SUBPHASE_TITLES.get(subphase_id, subphase_id))
                valid_logs.append(enriched)

        valid_logs.sort(key=lambda item: self._parse_ts(item["timestamp"]))
        return valid_logs, rejected


class SOCAISimulator:
    """
    Orchestrates phase-gated & sub-phase-gated AI telemetry simulation.
    Maintains a persistent `cumulative_logs` feed so advancing the attacker bar
    from one sub-phase to the next appends new logs without removing older logs.
    Skips 0-event sub-phases (EXFILTRATION in Phases 1-4, INITIAL_ACCESS in Phase 5).
    """

    def __init__(
        self,
        llm_callable: Optional[Callable[[str], str]] = None,
        guard: Optional[PhaseSimulatorGuard] = None,
    ) -> None:
        self.guard = guard or PhaseSimulatorGuard()
        self.llm_callable = llm_callable
        self.completed_phases: set[str] = set()
        self.completed_subphases: list[tuple[str, str]] = []
        self.generated_phases: dict[str, list[dict[str, Any]]] = {}
        self.generated_subphases: dict[tuple[str, str], list[dict[str, Any]]] = {}
        self.cumulative_logs: list[dict[str, Any]] = []
        self._cumulative_ids: set[str] = set()
        self.active_phase: Optional[str] = None
        self.active_subphase: Optional[str] = None

    @staticmethod
    def _extract_json_payload(raw_text: str) -> list[dict[str, Any]]:
        cleaned = raw_text.strip()
        fence_match = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL)
        if fence_match:
            cleaned = fence_match.group(1).strip()
        return _extract_events_from_json(json.loads(cleaned))

    def _append_to_cumulative(self, logs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Appends newly validated logs to the persistent scroll feed without duplicates."""
        newly_added: list[dict[str, Any]] = []
        for log in logs:
            eid = _get_event_id(log)
            if eid and eid not in self._cumulative_ids:
                self._cumulative_ids.add(eid)
                self.cumulative_logs.append(log)
                newly_added.append(log)
        return newly_added

    def get_visible_logs(self) -> list[dict[str, Any]]:
        """Returns ALL accumulated logs across completed and active sub-phases for scrolling."""
        return list(self.cumulative_logs)

    def get_attacker_bar_state(self) -> dict[str, Any]:
        """Returns current attacker bar position, sub-phase progress, and scroll history count."""
        return {
            "scenario_id": self.guard.scenario_id,
            "active_phase": self.active_phase,
            "active_subphase": self.active_subphase,
            "active_subphase_title": SUBPHASE_TITLES.get(self.active_subphase or "", None),
            "completed_phases": sorted(self.completed_phases),
            "completed_subphases": [
                {"phase_id": p, "subphase_id": sp} for p, sp in self.completed_subphases
            ],
            "total_visible_logs": len(self.cumulative_logs),
        }

    def confirm_phase(self, phase_id: str) -> None:
        if phase_id not in self.guard.phases:
            raise ValueError(f"Unknown phase_id: {phase_id}")
        self.completed_phases.add(phase_id)

    def generate_subphase(
        self,
        phase_id: str,
        subphase_id: str,
        raw_events_override: Optional[list[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """
        Simulates ONLY the specified (phase_id, subphase_id) while preserving all
        previously emitted logs in `visible_logs` (cumulative scroll history).
        - Skips 0-event sub-phases (EXFILTRATION in Phases 1-4, INITIAL_ACCESS in Phase 5).
        - Idempotent: re-calling an already-simulated sub-phase creates 0 duplicates.
        """
        if not self.guard.is_phase_unlocked(phase_id, self.completed_phases):
            prereq = self.guard.phases.get(phase_id, {}).get("requires_confirmed")
            raise PermissionError(
                f"{phase_id} is locked until prerequisite {prereq} is confirmed."
            )

        if not self.guard.is_subphase_active(phase_id, subphase_id):
            rejected = []
            if raw_events_override:
                _, rejected = self.guard.validate_and_filter_logs(
                    phase_id, raw_events_override, subphase_id=subphase_id
                )
            return {
                "phase_id": phase_id,
                "subphase_id": subphase_id,
                "subphase_title": SUBPHASE_TITLES.get(subphase_id, subphase_id),
                "skipped_empty_subphase": True,
                "already_simulated": False,
                "new_logs": [],
                "rejected": rejected,
                "visible_logs": self.get_visible_logs(),
            }

        if (phase_id, subphase_id) in self.generated_subphases:
            self.active_phase = phase_id
            self.active_subphase = subphase_id
            return {
                "phase_id": phase_id,
                "subphase_id": subphase_id,
                "subphase_title": SUBPHASE_TITLES.get(subphase_id, subphase_id),
                "skipped_empty_subphase": False,
                "already_simulated": True,
                "new_logs": [],
                "rejected": [],
                "visible_logs": self.get_visible_logs(),
            }

        prompt = self.guard.build_scoped_prompt(
            phase_id, self.completed_phases, subphase_id=subphase_id
        )

        if raw_events_override is not None:
            raw_events = raw_events_override
        elif self.llm_callable is not None:
            raw_text = self.llm_callable(prompt)
            raw_events = self._extract_json_payload(raw_text)
        else:
            raw_events = self._mock_subphase_events(phase_id, subphase_id)

        valid_logs, rejected = self.guard.validate_and_filter_logs(
            phase_id,
            raw_events,
            reset_seen_for_phase=False,
            subphase_id=subphase_id,
        )

        self.active_phase = phase_id
        self.active_subphase = subphase_id
        newly_added = self._append_to_cumulative(valid_logs)

        if not rejected or valid_logs:
            self.generated_subphases[(phase_id, subphase_id)] = valid_logs
            self.generated_phases.setdefault(phase_id, [])
            existing_phase_ids = {_get_event_id(x) for x in self.generated_phases[phase_id]}
            for ev in valid_logs:
                if _get_event_id(ev) not in existing_phase_ids:
                    self.generated_phases[phase_id].append(ev)
            if (phase_id, subphase_id) not in self.completed_subphases:
                self.completed_subphases.append((phase_id, subphase_id))

        return {
            "phase_id": phase_id,
            "subphase_id": subphase_id,
            "subphase_title": SUBPHASE_TITLES.get(subphase_id, subphase_id),
            "skipped_empty_subphase": False,
            "already_simulated": False,
            "new_logs": newly_added,
            "rejected": rejected,
            "visible_logs": self.get_visible_logs(),
        }

    def stream_subphase(
        self,
        phase_id: str,
        subphase_id: str,
        raw_events_override: Optional[list[dict[str, Any]]] = None,
        delay_seconds: float = 0.0,
    ) -> Iterator[dict[str, Any]]:
        """
        Streaming generator for the attacker bar:
        - Emits one validated event at a time while the bar stays on (phase_id, subphase_id).
        - Skips 0-event sub-phases cleanly (yields nothing).
        - Idempotent: re-calling for an already-simulated sub-phase emits 0 duplicate logs.
        """
        if not self.guard.is_phase_unlocked(phase_id, self.completed_phases):
            prereq = self.guard.phases.get(phase_id, {}).get("requires_confirmed")
            raise PermissionError(
                f"{phase_id} is locked until prerequisite {prereq} is confirmed."
            )

        if not self.guard.is_subphase_active(phase_id, subphase_id):
            return

        if (phase_id, subphase_id) in self.generated_subphases:
            self.active_phase = phase_id
            self.active_subphase = subphase_id
            return

        prompt = self.guard.build_scoped_prompt(
            phase_id, self.completed_phases, subphase_id=subphase_id
        )
        if raw_events_override is not None:
            raw_events = raw_events_override
        elif self.llm_callable is not None:
            raw_text = self.llm_callable(prompt)
            raw_events = self._extract_json_payload(raw_text)
        else:
            raw_events = self._mock_subphase_events(phase_id, subphase_id)

        valid_logs, _ = self.guard.validate_and_filter_logs(
            phase_id,
            raw_events,
            reset_seen_for_phase=False,
            subphase_id=subphase_id,
        )

        self.active_phase = phase_id
        self.active_subphase = subphase_id
        self.generated_subphases[(phase_id, subphase_id)] = valid_logs

        for ev in valid_logs:
            self._append_to_cumulative([ev])
            if delay_seconds > 0:
                time.sleep(delay_seconds)
            yield {
                "attacker_bar": self.get_attacker_bar_state(),
                "emitted_event": ev,
                "total_visible_logs": len(self.cumulative_logs),
            }

        if (phase_id, subphase_id) not in self.completed_subphases:
            self.completed_subphases.append((phase_id, subphase_id))

    def generate_phase(
        self,
        phase_id: str,
        raw_events_override: Optional[list[dict[str, Any]]] = None,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Generates or validates a full phase (backward-compatible with phase-level callers)."""
        prompt = self.guard.build_scoped_prompt(phase_id, self.completed_phases)

        if raw_events_override is not None:
            raw_events = raw_events_override
        elif self.llm_callable is not None:
            raw_text = self.llm_callable(prompt)
            raw_events = self._extract_json_payload(raw_text)
        else:
            raw_events = self._mock_phase_events(phase_id)

        valid_logs, rejected = self.guard.validate_and_filter_logs(
            phase_id, raw_events, reset_seen_for_phase=True
        )
        self.active_phase = phase_id
        self.active_subphase = None
        self.generated_phases[phase_id] = valid_logs
        self._append_to_cumulative(valid_logs)
        return valid_logs, rejected

    def validate_project_dir(self, project_dir: Path) -> dict[str, dict[str, Any]]:
        """Validates flat project phase JSON files sequentially from PHASE-01 to PHASE-05."""
        phase_files: dict[str, Path] = {}
        for json_file in sorted(project_dir.glob("*.json")):
            pid = _detect_phase_from_path(json_file)
            if pid:
                phase_files[pid] = json_file

        report: dict[str, dict[str, Any]] = {}
        for phase_id in PHASE_ORDER:
            if phase_id not in phase_files:
                report[phase_id] = {"status": "MISSING_FILE", "valid_count": 0, "rejected": []}
                continue

            parsed = json.loads(phase_files[phase_id].read_text(encoding="utf-8-sig"))
            events = _extract_events_from_json(parsed)
            valid, rejected = self.generate_phase(phase_id, raw_events_override=events)
            report[phase_id] = {
                "file": phase_files[phase_id].name,
                "status": "PASS" if not rejected else "FAIL",
                "valid_count": len(valid),
                "rejected_count": len(rejected),
                "rejected": rejected,
            }
            self.confirm_phase(phase_id)

        return report

    def validate_subphases_dir(self, subphases_root: Path) -> dict[str, Any]:
        """
        Validates the sub-phase folder structure (e.g., PHASE-01/01-INITIAL_ACCESS.json)
        in exact attacker-bar order, verifying expected counts (including 0-event sub-phases).
        """
        report: dict[str, Any] = {"phases": {}, "total_cumulative_logs": 0}

        for phase_id in PHASE_ORDER:
            phase_report: list[dict[str, Any]] = []
            for sp_meta in self.guard.subphases[phase_id]:
                sp_id = sp_meta["subphase_id"]
                expected_count = sp_meta.get("expected_event_count", 0)
                file_path = subphases_root / sp_meta["file"]

                if expected_count == 0:
                    if not file_path.exists():
                        phase_report.append(
                            {
                                "subphase_id": sp_id,
                                "file": sp_meta["file"],
                                "status": "SKIPPED_EMPTY",
                                "expected_count": 0,
                                "valid_count": 0,
                                "rejected_count": 0,
                                "cumulative_count": len(self.cumulative_logs),
                            }
                        )
                        continue
                    parsed = json.loads(file_path.read_text(encoding="utf-8-sig"))
                    events = _extract_events_from_json(parsed)
                    result = self.generate_subphase(phase_id, sp_id, raw_events_override=events)
                    phase_report.append(
                        {
                            "subphase_id": sp_id,
                            "file": sp_meta["file"],
                            "status": "PASS" if not result["rejected"] else "FAIL",
                            "expected_count": 0,
                            "valid_count": 0,
                            "rejected_count": len(result["rejected"]),
                            "rejected": result["rejected"],
                            "cumulative_count": len(self.cumulative_logs),
                        }
                    )
                    continue

                if not file_path.exists():
                    phase_report.append(
                        {
                            "subphase_id": sp_id,
                            "file": sp_meta["file"],
                            "status": "MISSING_FILE",
                            "expected_count": expected_count,
                            "valid_count": 0,
                            "rejected_count": 0,
                            "cumulative_count": len(self.cumulative_logs),
                        }
                    )
                    continue

                parsed = json.loads(file_path.read_text(encoding="utf-8-sig"))
                events = _extract_events_from_json(parsed)
                result = self.generate_subphase(phase_id, sp_id, raw_events_override=events)
                count_ok = len(result["new_logs"]) == expected_count
                phase_report.append(
                    {
                        "subphase_id": sp_id,
                        "file": sp_meta["file"],
                        "status": "PASS" if (not result["rejected"] and count_ok) else "FAIL",
                        "expected_count": expected_count,
                        "valid_count": len(result["new_logs"]),
                        "rejected_count": len(result["rejected"]),
                        "rejected": result["rejected"],
                        "cumulative_count": len(result["visible_logs"]),
                    }
                )
            report["phases"][phase_id] = phase_report
            self.confirm_phase(phase_id)

        report["total_cumulative_logs"] = len(self.cumulative_logs)
        return report

    def simulate_subphases_dir(self, subphases_root: Path, delay_seconds: float = 0.0) -> None:
        """Replays only active sub-phases (skips 0-event sub-phases) with persistent scroll."""
        for phase_id in PHASE_ORDER:
            print(f"\n=== {phase_id}: {self.guard.phases[phase_id]['stage']} ===")
            for sp_meta in self.guard.get_active_subphases(phase_id):
                sp_id = sp_meta["subphase_id"]
                sp_title = sp_meta["subphase_title"]
                file_path = subphases_root / sp_meta["file"]
                if not file_path.exists():
                    print(f"  [BAR -> {sp_title}] (file missing: {sp_meta['file']})")
                    continue

                parsed = json.loads(file_path.read_text(encoding="utf-8-sig"))
                events = _extract_events_from_json(parsed)
                print(f"  [BAR -> {sp_title}] streaming {len(events)} event(s)...")
                for frame in self.stream_subphase(
                    phase_id, sp_id, raw_events_override=events, delay_seconds=delay_seconds
                ):
                    ev = frame["emitted_event"]
                    print(
                        f"    + {ev['event_id']} | {ev['timestamp']} | {ev['hostname']} "
                        f"| {ev['event_type']} (scroll total: {frame['total_visible_logs']})"
                    )
            self.confirm_phase(phase_id)

    def _mock_subphase_events(self, phase_id: str, subphase_id: str) -> list[dict[str, Any]]:
        """Sample sub-phase events aligned with active sub-phases only."""
        samples: dict[tuple[str, str], list[dict[str, Any]]] = {
            ("PHASE-01", "INITIAL_ACCESS"): [
                {
                    "event_id": "EVT-0101",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-01",
                    "subphase_id": "INITIAL_ACCESS",
                    "timestamp": "2026-11-18T09:10:15Z",
                    "hostname": "WS-014",
                    "username": "unit",
                    "source_ip": "10.20.1.14",
                    "event_type": "process_creation",
                    "process_name": "powershell.exe",
                    "message": "Initial PowerShell foothold established on WS-014.",
                }
            ],
            ("PHASE-01", "RECON"): [
                {
                    "event_id": "EVT-0104",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-01",
                    "subphase_id": "RECON",
                    "timestamp": "2026-11-18T09:11:05Z",
                    "hostname": "WS-014",
                    "username": "unit",
                    "source_ip": "10.20.1.14",
                    "destination_ip": "10.20.1.1",
                    "event_type": "network_connection",
                    "message": "Internal DNS reconnaissance query from WS-014.",
                },
                {
                    "event_id": "EVT-0117",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-01",
                    "subphase_id": "RECON",
                    "timestamp": "2026-11-18T09:12:40Z",
                    "hostname": "WS-014",
                    "username": "unit",
                    "source_ip": "10.20.1.14",
                    "destination_ip": "10.20.1.50",
                    "event_type": "network_connection",
                    "message": "Reconnaissance probe toward 10.20.1.50 from WS-014.",
                },
            ],
            ("PHASE-01", "EXECUTION"): [
                {
                    "event_id": "EVT-0110",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-01",
                    "subphase_id": "EXECUTION",
                    "timestamp": "2026-11-18T09:13:05Z",
                    "hostname": "WS-014",
                    "username": "unit",
                    "event_type": "process_creation",
                    "process_name": "powershell.exe",
                    "message": "Executed staging script on WS-014.",
                }
            ],
            ("PHASE-02", "INITIAL_ACCESS"): [
                {
                    "event_id": "EVT-1001",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-02",
                    "subphase_id": "INITIAL_ACCESS",
                    "timestamp": "2026-11-18T09:13:20Z",
                    "hostname": "WS-014",
                    "source_ip": "10.20.1.14",
                    "destination_ip": "10.20.1.50",
                    "destination_port": 22,
                    "event_type": "network_connection",
                    "message": "Outbound SSH connection from WS-014 to IDS-SENSOR-01.",
                }
            ],
            ("PHASE-02", "RECON"): [
                {
                    "event_id": "EVT-1002",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-02",
                    "subphase_id": "RECON",
                    "timestamp": "2026-11-18T09:14:10Z",
                    "hostname": "IDS-SENSOR-01",
                    "username": "ids_admin",
                    "event_type": "process_creation",
                    "message": "Enumerated IDS configuration directories on IDS-SENSOR-01.",
                }
            ],
            ("PHASE-02", "EXECUTION"): [
                {
                    "event_id": "EVT-1015",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-02",
                    "subphase_id": "EXECUTION",
                    "timestamp": "2026-11-18T09:18:00Z",
                    "hostname": "IDS-SENSOR-01",
                    "username": "root",
                    "event_type": "file_event",
                    "message": "Disabled Suricata alert rules on IDS-SENSOR-01.",
                }
            ],
            ("PHASE-03", "INITIAL_ACCESS"): [
                {
                    "event_id": "EVT-2001",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-03",
                    "subphase_id": "INITIAL_ACCESS",
                    "timestamp": "2026-11-18T09:20:10Z",
                    "hostname": "SRV-INT-01",
                    "username": "srv_admin",
                    "source_ip": "10.20.1.50",
                    "destination_ip": "10.20.2.10",
                    "destination_port": 22,
                    "event_type": "authentication",
                    "message": "Accepted publickey for srv_admin from 10.20.1.50 on SRV-INT-01.",
                }
            ],
            ("PHASE-03", "RECON"): [
                {
                    "event_id": "EVT-2019",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-03",
                    "subphase_id": "RECON",
                    "timestamp": "2026-11-18T09:24:10Z",
                    "hostname": "SRV-INT-01",
                    "username": "srv_admin",
                    "event_type": "process_creation",
                    "command_line": "which psql",
                    "message": "Checked for PostgreSQL client binary on SRV-INT-01.",
                }
            ],
            ("PHASE-03", "EXECUTION"): [
                {
                    "event_id": "EVT-2014",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-03",
                    "subphase_id": "EXECUTION",
                    "timestamp": "2026-11-18T09:23:10Z",
                    "hostname": "SRV-INT-01",
                    "username": "root",
                    "event_type": "process_creation",
                    "message": "Modified local group membership on SRV-INT-01.",
                }
            ],
            ("PHASE-04", "INITIAL_ACCESS"): [
                {
                    "event_id": "EVT-3001",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-04",
                    "subphase_id": "INITIAL_ACCESS",
                    "timestamp": "2026-11-18T09:25:12Z",
                    "hostname": "DB-SRV-01",
                    "username": "db_backup_svc",
                    "source_ip": "10.20.2.10",
                    "destination_ip": "10.20.2.20",
                    "destination_port": 5432,
                    "event_type": "authentication",
                    "message": "Database session opened by db_backup_svc from 10.20.2.10.",
                }
            ],
            ("PHASE-04", "RECON"): [
                {
                    "event_id": "EVT-3005",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-04",
                    "subphase_id": "RECON",
                    "timestamp": "2026-11-18T09:26:10Z",
                    "hostname": "DB-SRV-01",
                    "username": "db_backup_svc",
                    "event_type": "database_query",
                    "message": "Enumerated PostgreSQL tables on DB-SRV-01.",
                }
            ],
            ("PHASE-04", "EXECUTION"): [
                {
                    "event_id": "EVT-3010",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-04",
                    "subphase_id": "EXECUTION",
                    "timestamp": "2026-11-18T09:27:30Z",
                    "hostname": "DB-SRV-01",
                    "username": "db_backup_svc",
                    "event_type": "database_query",
                    "message": "COPY customers TO '/tmp/customer_export.csv' CSV HEADER;",
                }
            ],
            ("PHASE-05", "RECON"): [
                {
                    "event_id": "EVT-4001",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-05",
                    "subphase_id": "RECON",
                    "timestamp": "2026-11-18T09:30:15Z",
                    "hostname": "SRV-INT-01",
                    "username": "srv_admin",
                    "source_ip": "10.20.2.10",
                    "destination_ip": "10.20.1.1",
                    "destination_port": 53,
                    "event_type": "network_connection",
                    "message": "DNS lookup via resolver 10.20.1.1 before outbound transfer.",
                }
            ],
            ("PHASE-05", "EXECUTION"): [
                {
                    "event_id": "EVT-4004",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-05",
                    "subphase_id": "EXECUTION",
                    "timestamp": "2026-11-18T09:31:00Z",
                    "hostname": "SRV-INT-01",
                    "username": "srv_admin",
                    "event_type": "process_creation",
                    "message": "Archived staged data into /tmp/internal_audit_export.tar.gz.",
                }
            ],
            ("PHASE-05", "EXFILTRATION"): [
                {
                    "event_id": "EVT-4017",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-05",
                    "subphase_id": "EXFILTRATION",
                    "timestamp": "2026-11-18T09:33:25Z",
                    "hostname": "SRV-INT-01",
                    "username": "srv_admin",
                    "source_ip": "10.20.2.10",
                    "destination_ip": "203.0.113.80",
                    "destination_port": 443,
                    "event_type": "network_connection",
                    "message": "Outbound HTTPS upload of /tmp/internal_audit_export.tar.gz to 203.0.113.80:443.",
                }
            ],
        }
        return samples.get((phase_id, subphase_id), [])

    def _mock_phase_events(self, phase_id: str) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        for sp_id in self.guard.get_subphase_order(phase_id):
            events.extend(self._mock_subphase_events(phase_id, sp_id))
        return events


def run_demo(delay_seconds: float = 0.0) -> None:
    """Demonstrates attacker-bar sub-phase simulation (active sub-phases only) with scroll history."""
    sim = SOCAISimulator()
    for phase_id in PHASE_ORDER:
        print(f"\n=== {phase_id}: {sim.guard.phases[phase_id]['stage']} ===")
        for sp_meta in sim.guard.get_active_subphases(phase_id):
            sp_id = sp_meta["subphase_id"]
            sp_title = sp_meta["subphase_title"]
            print(f"  [ATTACKER BAR -> {sp_title}] (expected: {sp_meta['expected_event_count']} events)")
            for frame in sim.stream_subphase(phase_id, sp_id, delay_seconds=delay_seconds):
                ev = frame["emitted_event"]
                print(
                    f"    + {ev['event_id']} | {ev['timestamp']} | {ev['hostname']} "
                    f"| {ev['message']} (scroll history: {frame['total_visible_logs']} logs)"
                )
        sim.confirm_phase(phase_id)


def run_self_test() -> None:
    """Verifies phase locking, 0-event sub-phase skipping, leak rejection, and duplicate protection."""
    sim = SOCAISimulator()

    # 1. Phase gate check
    try:
        sim.generate_subphase("PHASE-02", "INITIAL_ACCESS")
        raise AssertionError("PHASE-02 should have been locked!")
    except PermissionError as exc:
        print(f"[PASS] Phase gate blocked early execution: {exc}")

    # 2. Zero-event sub-phase check (EXFILTRATION in Phases 1-4, INITIAL_ACCESS in Phase 5)
    for p in ("PHASE-01", "PHASE-02", "PHASE-03", "PHASE-04"):
        assert "EXFILTRATION" not in sim.guard.get_subphase_order(p)
    assert "INITIAL_ACCESS" not in sim.guard.get_subphase_order("PHASE-05")
    skip_res = sim.generate_subphase("PHASE-01", "EXFILTRATION")
    assert skip_res["skipped_empty_subphase"] is True and len(skip_res["new_logs"]) == 0
    print("[PASS] Zero-event sub-phases excluded (P1-P4 Exfiltration, P5 Initial Access).")

    # 3. Cross-phase leak check
    leaked_sample = [
        {
            "event_id": "EVT-0199",
            "scenario_id": SCENARIO_ID,
            "phase_id": "PHASE-01",
            "subphase_id": "RECON",
            "timestamp": "2026-11-18T09:12:00Z",
            "hostname": "IDS-SENSOR-01",
            "event_type": "file_event",
            "message": "Modified /etc/suricata/threshold.config",
        }
    ]
    leak_res = sim.generate_subphase("PHASE-01", "RECON", raw_events_override=leaked_sample)
    assert len(leak_res["new_logs"]) == 0 and len(leak_res["rejected"]) == 1
    print(f"[PASS] Cross-phase leak rejected: {leak_res['rejected'][0]['reasons']}")

    # 4. Active sub-phase streaming + cumulative scroll check across all 5 phases
    prev_total = 0
    for phase_id in PHASE_ORDER:
        active_order = sim.guard.get_subphase_order(phase_id)
        for sp_id in active_order:
            frames = list(sim.stream_subphase(phase_id, sp_id))
            assert len(sim.get_visible_logs()) == prev_total + len(frames)
            prev_total = len(sim.get_visible_logs())
        print(
            f"[PASS] {phase_id} ({' -> '.join(active_order)}) | cumulative scroll logs: {prev_total}"
        )
        sim.confirm_phase(phase_id)

    # Verify Phase 5 INITIAL_ACCESS is also skipped cleanly
    p5_skip = sim.generate_subphase("PHASE-05", "INITIAL_ACCESS")
    assert p5_skip["skipped_empty_subphase"] is True and len(p5_skip["new_logs"]) == 0

    # 5. Idempotency check: re-running an already-simulated sub-phase creates 0 duplicates
    before_logs = len(sim.get_visible_logs())
    before_subphases = len(sim.completed_subphases)
    dup_res = sim.generate_subphase("PHASE-01", "RECON")
    dup_stream = list(sim.stream_subphase("PHASE-01", "RECON"))
    assert dup_res["already_simulated"] is True
    assert len(dup_res["new_logs"]) == 0
    assert len(dup_stream) == 0
    assert len(sim.get_visible_logs()) == before_logs
    assert len(sim.completed_subphases) == before_subphases
    all_ids = [_get_event_id(ev) for ev in sim.get_visible_logs()]
    assert len(all_ids) == len(set(all_ids)), "Duplicate event_id found in cumulative_logs!"
    print("[PASS] Duplicate sub-phase & duplicate log protection verified.")

    print("ALL SELF-TESTS PASSED.")


def main() -> None:
    parser = argparse.ArgumentParser(description="SOC-IDS-001 AI Simulator & Sub-Phase Validator")
    parser.add_argument(
        "--validate-dir",
        type=Path,
        default=None,
        help="Directory containing flat project phase JSON files to validate.",
    )
    parser.add_argument(
        "--validate-subphases-dir",
        type=Path,
        default=None,
        help="Root directory containing PHASE-01..05 sub-phase JSON folders.",
    )
    parser.add_argument(
        "--simulate-subphases-dir",
        type=Path,
        default=None,
        help="Replay real PHASE-01..05 sub-phase JSON folders like a live attacker bar.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run built-in attacker-bar sub-phase simulation demo.",
    )
    parser.add_argument(
        "--delay",
        type=float,
        default=0.0,
        help="Optional delay in seconds between streamed events during --demo or --simulate-subphases-dir.",
    )
    parser.add_argument(
        "--sync-from-project",
        action="store_true",
        help="Derive phase boundaries directly from --validate-dir JSON files as source of truth.",
    )
    args = parser.parse_args()

    if args.demo:
        run_demo(delay_seconds=args.delay)
    elif args.simulate_subphases_dir:
        sim = SOCAISimulator()
        sim.simulate_subphases_dir(args.simulate_subphases_dir, delay_seconds=args.delay)
    elif args.validate_subphases_dir:
        sim = SOCAISimulator()
        report = sim.validate_subphases_dir(args.validate_subphases_dir)
        print(json.dumps(report, indent=2))
    elif args.validate_dir:
        guard = (
            PhaseSimulatorGuard.from_project_dir(args.validate_dir)
            if args.sync_from_project
            else PhaseSimulatorGuard()
        )
        sim = SOCAISimulator(guard=guard)
        report = sim.validate_project_dir(args.validate_dir)
        print(json.dumps(report, indent=2))
    else:
        run_self_test()


if __name__ == "__main__":
    main()
