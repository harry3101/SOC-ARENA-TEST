"""
SOC-IDS-001 Phase-Isolated AI Telemetry Simulator & Validator
=============================================================
Aligned with the SOC-IDS-001 project phase files:
  - Event ID prefixes: EVT-01xx (P1), EVT-1xxx (P2), EVT-2xxx (P3), EVT-3xxx (P4), EVT-4xxx (P5)
  - Phase 2 time window starts at 2026-11-18T09:13:20Z
  - Phase 5 external destination IP: 203.0.113.80
  - Supports validating real project phase JSON files via CLI (--validate-dir)
    and dynamically deriving boundaries from project files (from_project_dir).

Usage:
  1. Built-in self-test:
       python soc_ids_001_ai_simulator.py

  2. Validate actual project phase JSON files in a folder:
       python soc_ids_001_ai_simulator.py --validate-dir path/to/phase_jsons

  3. Validate using project files as the source of truth for boundaries:
       python soc_ids_001_ai_simulator.py --validate-dir path/to/phase_jsons --sync-from-project
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional

SCENARIO_ID = "SOC-IDS-001"
EXECUTION_MODE = "STRICT_SEQUENTIAL_KILL_CHAIN"

PHASE_ORDER = ("PHASE-01", "PHASE-02", "PHASE-03", "PHASE-04", "PHASE-05")

PHASE_BOUNDARIES: dict[str, dict[str, Any]] = {
    "PHASE-01": {
        "requires_confirmed": None,
        "event_id_prefix": "EVT-01",
        "stage": "Initial PowerShell Foothold",
        "time_window": ("2026-11-18T09:10:00Z", "2026-11-18T09:13:19Z"),
        "allowed_hosts": ["WS-014"],
        "allowed_ips": ["10.20.1.14"],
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
        "stage": "Direct Access & Compromise of IDS",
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
        "stage": "Internal Server Lateral Movement",
        "time_window": ("2026-11-18T09:20:00Z", "2026-11-18T09:24:44Z"),
        "allowed_hosts": ["IDS-SENSOR-01", "SRV-INT-01"],
        "allowed_ips": ["10.20.1.50", "10.20.2.10"],
        "allowed_users": ["ids_admin", "srv_admin", "root"],
        "forbidden_hosts": ["WS-014", "DB-SRV-01"],
        "forbidden_keywords": [
            "suricata",
            "10.20.2.20",
            "psql",
            "customer_export.csv",
            "internal_audit_export.tar.gz",
            "203.0.113.80",
        ],
    },
    "PHASE-04": {
        "requires_confirmed": "PHASE-03",
        "event_id_prefix": "EVT-3",
        "stage": "Database Server Access & Collection",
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
        "stage": "Archive Creation & External Exfiltration",
        "time_window": ("2026-11-18T09:29:45Z", "2026-11-18T09:35:00Z"),
        "allowed_hosts": ["SRV-INT-01"],
        "allowed_ips": ["10.20.2.10", "203.0.113.80"],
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
    """Infers prefix like 'EVT-01' from 'EVT-0101' or 'EVT-1' from 'EVT-1001'."""
    match = re.match(r"^([A-Za-z]+-0?[1-9])", event_id)
    return match.group(1) if match else event_id[:5]


def _detect_phase_from_path(path: Path) -> Optional[str]:
    match = re.search(r"PHASE[-_]?0?([1-5])", path.name, flags=re.IGNORECASE)
    if match:
        return f"PHASE-0{match.group(1)}"
    return None


class PhaseSimulatorGuard:
    """Enforces strict phase gating, schema consistency, and zero cross-phase log leakage."""

    def __init__(
        self,
        boundaries: Optional[dict[str, dict[str, Any]]] = None,
        scenario_id: str = SCENARIO_ID,
    ) -> None:
        self.scenario_id = scenario_id
        self.phases = boundaries or {k: dict(v) for k, v in PHASE_BOUNDARIES.items()}
        self._seen_event_ids: set[str] = set()

    @classmethod
    def from_project_dir(
        cls, project_dir: Path, scenario_id: str = SCENARIO_ID
    ) -> "PhaseSimulatorGuard":
        """
        Derives/syncs time windows, event_id prefixes, allowed hosts, IPs, and users
        directly from actual project phase JSON files as the source of truth.
        """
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

    def build_scoped_prompt(self, phase_id: str, completed_phases: set[str]) -> str:
        """Builds a single-phase LLM prompt with zero shared cross-phase context."""
        if not self.is_phase_unlocked(phase_id, completed_phases):
            prereq = self.phases.get(phase_id, {}).get("requires_confirmed")
            raise PermissionError(
                f"{phase_id} is locked until prerequisite {prereq} is confirmed."
            )

        rule = self.phases[phase_id]
        start_ts, end_ts = rule["time_window"]
        prefix = rule["event_id_prefix"]

        return (
            f"You are a synthetic SOC telemetry generator for scenario {self.scenario_id}.\n"
            f"ACTIVE PHASE ONLY: {phase_id} - {rule['stage']}\n\n"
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
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Validates raw events and returns (valid_logs, rejected_logs_with_reasons)."""
        if phase_id not in self.phases:
            raise ValueError(f"Unknown phase_id: {phase_id}")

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
                valid_logs.append(raw_log)

        valid_logs.sort(key=lambda item: self._parse_ts(item["timestamp"]))
        return valid_logs, rejected


class SOCAISimulator:
    """Orchestrates phase-gated AI telemetry generation and project JSON validation."""

    def __init__(
        self,
        llm_callable: Optional[Callable[[str], str]] = None,
        guard: Optional[PhaseSimulatorGuard] = None,
    ) -> None:
        self.guard = guard or PhaseSimulatorGuard()
        self.llm_callable = llm_callable
        self.completed_phases: set[str] = set()
        self.generated_phases: dict[str, list[dict[str, Any]]] = {}

    @staticmethod
    def _extract_json_payload(raw_text: str) -> list[dict[str, Any]]:
        cleaned = raw_text.strip()
        fence_match = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL)
        if fence_match:
            cleaned = fence_match.group(1).strip()
        return _extract_events_from_json(json.loads(cleaned))

    def confirm_phase(self, phase_id: str) -> None:
        if phase_id not in self.guard.phases:
            raise ValueError(f"Unknown phase_id: {phase_id}")
        self.completed_phases.add(phase_id)

    def generate_phase(
        self,
        phase_id: str,
        raw_events_override: Optional[list[dict[str, Any]]] = None,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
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
        self.generated_phases[phase_id] = valid_logs
        return valid_logs, rejected

    def validate_project_dir(self, project_dir: Path) -> dict[str, dict[str, Any]]:
        """Validates actual project phase JSON files sequentially from PHASE-01 to PHASE-05."""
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

    def export_phase_json(self, phase_id: str, output_dir: Path) -> Path:
        if phase_id not in self.generated_phases:
            raise KeyError(f"No validated events generated yet for {phase_id}.")
        output_dir.mkdir(parents=True, exist_ok=True)
        out_path = output_dir / f"{self.guard.scenario_id}-{phase_id}.json"
        payload = {
            "scenario_id": self.guard.scenario_id,
            "phase_id": phase_id,
            "stage": self.guard.phases[phase_id]["stage"],
            "events": self.generated_phases[phase_id],
        }
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return out_path

    def _mock_phase_events(self, phase_id: str) -> list[dict[str, Any]]:
        """Sample events aligned with project IDs, Phase 2 start time, and Phase 5 IP."""
        samples: dict[str, list[dict[str, Any]]] = {
            "PHASE-01": [
                {
                    "event_id": "EVT-0101",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-01",
                    "timestamp": "2026-11-18T09:11:05Z",
                    "hostname": "WS-014",
                    "username": "unit",
                    "event_type": "process_creation",
                    "process_name": "powershell.exe",
                    "parent_process_name": "cmd.exe",
                    "message": "Initial PowerShell automation script launched on WS-014.",
                }
            ],
            "PHASE-02": [
                {
                    "event_id": "EVT-1001",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-02",
                    "timestamp": "2026-11-18T09:13:20Z",
                    "hostname": "WS-014",
                    "source_ip": "10.20.1.14",
                    "destination_ip": "10.20.1.50",
                    "destination_port": 22,
                    "event_type": "network_connection",
                    "message": "Outbound SSH connection from WS-014 to IDS-SENSOR-01.",
                }
            ],
            "PHASE-03": [
                {
                    "event_id": "EVT-2001",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-03",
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
            "PHASE-04": [
                {
                    "event_id": "EVT-3001",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-04",
                    "timestamp": "2026-11-18T09:25:12Z",
                    "hostname": "DB-SRV-01",
                    "username": "db_backup_svc",
                    "source_ip": "10.20.2.10",
                    "destination_ip": "10.20.2.20",
                    "destination_port": 5432,
                    "event_type": "database_query",
                    "message": "COPY customers TO '/tmp/customer_export.csv' CSV HEADER;",
                }
            ],
            "PHASE-05": [
                {
                    "event_id": "EVT-4001",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-05",
                    "timestamp": "2026-11-18T09:30:15Z",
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
        return samples[phase_id]


def run_self_test() -> None:
    """Verifies sequential phase locking, leakage rejection, and aligned 5-phase validation."""
    sim = SOCAISimulator()

    try:
        sim.generate_phase("PHASE-02")
        raise AssertionError("PHASE-02 should have been locked!")
    except PermissionError as exc:
        print(f"[PASS] Phase gate blocked early execution: {exc}")

    leaked_sample = [
        {
            "event_id": "EVT-0199",
            "scenario_id": SCENARIO_ID,
            "phase_id": "PHASE-01",
            "timestamp": "2026-11-18T09:12:00Z",
            "hostname": "IDS-SENSOR-01",
            "event_type": "file_event",
            "message": "Modified /etc/suricata/threshold.config",
        }
    ]
    valid, rejected = sim.generate_phase("PHASE-01", raw_events_override=leaked_sample)
    assert len(valid) == 0 and len(rejected) == 1
    print(f"[PASS] Cross-phase leak rejected: {rejected[0]['reasons']}")

    for phase_id in PHASE_ORDER:
        valid, rejected = sim.generate_phase(phase_id)
        assert len(valid) == 1 and len(rejected) == 0
        print(f"[PASS] {phase_id}: {len(valid)} valid event(s), {len(rejected)} rejected")
        sim.confirm_phase(phase_id)

    print("ALL SELF-TESTS PASSED.")


def main() -> None:
    parser = argparse.ArgumentParser(description="SOC-IDS-001 AI Simulator & Project Log Validator")
    parser.add_argument(
        "--validate-dir",
        type=Path,
        default=None,
        help="Directory containing actual project phase JSON files to validate.",
    )
    parser.add_argument(
        "--sync-from-project",
        action="store_true",
        help="Derive phase boundaries directly from --validate-dir JSON files as source of truth.",
    )
    args = parser.parse_args()

    if args.validate_dir:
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
