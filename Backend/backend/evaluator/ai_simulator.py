"""
SOC AI Simulation Engine (v2.7 — Hybrid Attack Chains Aligned)
==============================================================
Phase & Sub-Phase Telemetry Simulator, Streamer, and Validator for SOC-IDS-001.

Aligned with the 500-event Hybrid Attack Chains (v2.0) dataset (seed 20261219):
  1. Strict 5-phase sequential kill chain (PHASE-01 to PHASE-05, 100 events each = 500 total)
  2. Active sub-phases per phase (0-event sub-phases are skipped automatically):
       - PHASE-01 (Phishing-to-Session Hijack):
           INITIAL_ACCESS (17) -> RECON (67) -> EXECUTION (16)        [EXFILTRATION = 0]
       - PHASE-02 (Exposed Service-to-Lateral Pivot):
           INITIAL_ACCESS (15) -> RECON (68) -> EXECUTION (17)        [EXFILTRATION = 0]
       - PHASE-03 (Secret Staging-to-Encoded Payload):
           INITIAL_ACCESS (11) -> RECON (72) -> EXECUTION (17)        [EXFILTRATION = 0]
       - PHASE-04 (Command Tunnel-to-Encrypted Artifact):
           INITIAL_ACCESS (16) -> RECON (61) -> EXECUTION (23)        [EXFILTRATION = 0]
       - PHASE-05 (Data Exfiltration-to-Service Disruption):
           RECON (57) -> INITIAL_ACCESS (18) -> EXECUTION (22) -> EXFILTRATION (3)
  3. Core Capabilities:
       - Strict Phase-Gate Enforcement (PHASE-N+1 locked until PHASE-N confirmed)
       - Sub-Phase Attacker-Bar Streaming with Persistent Cumulative Scroll History
       - Auto-Retry & Self-Healing LLM Loop (feeds exact validation rejections back to LLM)
       - MITRE ATT&CK Tactic & Technique Enrichment on every validated event
       - CIDR-Aware IP Validation + Forbidden Cross-Phase Host & Keyword Leak Guard
       - Optional Benign SOC Background Noise Injection (--noise / include_noise=True)
       - Config-Driven Multi-Scenario Loader (PhaseSimulatorGuard.from_config_file)
       - Runtime Quality & Drift Metrics (get_metrics()) and Idempotent Duplicate Protection

Usage:
  1. Built-in self-test:
       python ai_simulator.py

  2. Run attacker-bar demo (optionally with benign SOC noise):
       python ai_simulator.py --demo --delay 0.05 --noise

  3. Validate 500-event sub-phase folder (e.g. scenarios/SOC-IDS-001/phases):
       python ai_simulator.py --validate-subphases-dir simulation/scenarios/SOC-IDS-001/phases

  4. Validate flat phase JSON files (SOC-IDS-001-PHASE-01.json .. PHASE-05.json):
       python ai_simulator.py --validate-dir simulation/scenarios/SOC-IDS-001/phases

  5. Live attacker-bar replay from the 500-event sub-phase JSON folder:
       python ai_simulator.py --simulate-subphases-dir simulation/scenarios/SOC-IDS-001/phases --delay 0.01
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterator, Optional

SCENARIO_ID = "SOC-IDS-001"
EXECUTION_MODE = "STRICT_SEQUENTIAL_KILL_CHAIN"
SIMULATOR_VERSION = "2.7-hybrid"
INDIA_TIMEZONE = timezone(timedelta(hours=5, minutes=30), name="Asia/Kolkata")

PHASE_ORDER = ("PHASE-01", "PHASE-02", "PHASE-03", "PHASE-04", "PHASE-05")

SUBPHASE_TITLES: dict[str, str] = {
    "INITIAL_ACCESS": "Initial Access",
    "RECON": "Reconnaissance",
    "EXECUTION": "Execution",
    "EXFILTRATION": "Exfiltration",
}

# MITRE ATT&CK mapping per (phase_id, subphase_id) for the 5 Hybrid Attack Chains
MITRE_ATTACK_MAP: dict[tuple[str, str], dict[str, str]] = {
    ("PHASE-01", "INITIAL_ACCESS"): {
        "tactic": "Initial Access",
        "technique_id": "T1078.004",
        "technique_name": "Valid Accounts: Cloud Accounts",
    },
    ("PHASE-01", "RECON"): {
        "tactic": "Discovery",
        "technique_id": "T1087.004",
        "technique_name": "Account Discovery: Cloud Account",
    },
    ("PHASE-01", "EXECUTION"): {
        "tactic": "Collection",
        "technique_id": "T1114.003",
        "technique_name": "Email Collection: Email Forwarding Rule",
    },
    ("PHASE-02", "INITIAL_ACCESS"): {
        "tactic": "Initial Access",
        "technique_id": "T1190",
        "technique_name": "Exploit Public-Facing Application",
    },
    ("PHASE-02", "RECON"): {
        "tactic": "Discovery",
        "technique_id": "T1046",
        "technique_name": "Network Service Discovery",
    },
    ("PHASE-02", "EXECUTION"): {
        "tactic": "Execution",
        "technique_id": "T1059.004",
        "technique_name": "Command and Scripting Interpreter: Unix Shell",
    },
    ("PHASE-03", "INITIAL_ACCESS"): {
        "tactic": "Initial Access",
        "technique_id": "T1078.003",
        "technique_name": "Valid Accounts: Local Accounts",
    },
    ("PHASE-03", "RECON"): {
        "tactic": "Discovery",
        "technique_id": "T1083",
        "technique_name": "File and Directory Discovery",
    },
    ("PHASE-03", "EXECUTION"): {
        "tactic": "Execution",
        "technique_id": "T1059.001",
        "technique_name": "Command and Scripting Interpreter: PowerShell",
    },
    ("PHASE-04", "INITIAL_ACCESS"): {
        "tactic": "Initial Access",
        "technique_id": "T1078",
        "technique_name": "Valid Accounts",
    },
    ("PHASE-04", "RECON"): {
        "tactic": "Command and Control",
        "technique_id": "T1071.004",
        "technique_name": "Application Layer Protocol: DNS",
    },
    ("PHASE-04", "EXECUTION"): {
        "tactic": "Defense Evasion",
        "technique_id": "T1140",
        "technique_name": "Deobfuscate/Decode Files or Information",
    },
    ("PHASE-05", "RECON"): {
        "tactic": "Discovery",
        "technique_id": "T1083",
        "technique_name": "File and Directory Discovery",
    },
    ("PHASE-05", "INITIAL_ACCESS"): {
        "tactic": "Initial Access",
        "technique_id": "T1078",
        "technique_name": "Valid Accounts",
    },
    ("PHASE-05", "EXECUTION"): {
        "tactic": "Impact",
        "technique_id": "T1489",
        "technique_name": "Service Stop",
    },
    ("PHASE-05", "EXFILTRATION"): {
        "tactic": "Exfiltration",
        "technique_id": "T1567",
        "technique_name": "Exfiltration Over Web Service",
    },
}

# Exact sub-phase manifest counts for the 500-event Hybrid Attack Chains (v2.0) dataset
PHASE_SUBPHASES: dict[str, list[dict[str, Any]]] = {
    "PHASE-01": [
        {"subphase_id": "INITIAL_ACCESS", "subphase_title": "Initial Access", "file": "PHASE-01/01-INITIAL_ACCESS.json", "expected_event_count": 17},
        {"subphase_id": "RECON", "subphase_title": "Reconnaissance", "file": "PHASE-01/02-RECON.json", "expected_event_count": 67},
        {"subphase_id": "EXECUTION", "subphase_title": "Execution", "file": "PHASE-01/03-EXECUTION.json", "expected_event_count": 16},
        {"subphase_id": "EXFILTRATION", "subphase_title": "Exfiltration", "file": "PHASE-01/04-EXFILTRATION.json", "expected_event_count": 0},
    ],
    "PHASE-02": [
        {"subphase_id": "INITIAL_ACCESS", "subphase_title": "Initial Access", "file": "PHASE-02/01-INITIAL_ACCESS.json", "expected_event_count": 15},
        {"subphase_id": "RECON", "subphase_title": "Reconnaissance", "file": "PHASE-02/02-RECON.json", "expected_event_count": 68},
        {"subphase_id": "EXECUTION", "subphase_title": "Execution", "file": "PHASE-02/03-EXECUTION.json", "expected_event_count": 17},
        {"subphase_id": "EXFILTRATION", "subphase_title": "Exfiltration", "file": "PHASE-02/04-EXFILTRATION.json", "expected_event_count": 0},
    ],
    "PHASE-03": [
        {"subphase_id": "INITIAL_ACCESS", "subphase_title": "Initial Access", "file": "PHASE-03/01-INITIAL_ACCESS.json", "expected_event_count": 11},
        {"subphase_id": "RECON", "subphase_title": "Reconnaissance", "file": "PHASE-03/02-RECON.json", "expected_event_count": 72},
        {"subphase_id": "EXECUTION", "subphase_title": "Execution", "file": "PHASE-03/03-EXECUTION.json", "expected_event_count": 17},
        {"subphase_id": "EXFILTRATION", "subphase_title": "Exfiltration", "file": "PHASE-03/04-EXFILTRATION.json", "expected_event_count": 0},
    ],
    "PHASE-04": [
        {"subphase_id": "INITIAL_ACCESS", "subphase_title": "Initial Access", "file": "PHASE-04/01-INITIAL_ACCESS.json", "expected_event_count": 16},
        {"subphase_id": "RECON", "subphase_title": "Reconnaissance", "file": "PHASE-04/02-RECON.json", "expected_event_count": 61},
        {"subphase_id": "EXECUTION", "subphase_title": "Execution", "file": "PHASE-04/03-EXECUTION.json", "expected_event_count": 23},
        {"subphase_id": "EXFILTRATION", "subphase_title": "Exfiltration", "file": "PHASE-04/04-EXFILTRATION.json", "expected_event_count": 0},
    ],
    "PHASE-05": [
        {"subphase_id": "RECON", "subphase_title": "Reconnaissance", "file": "PHASE-05/01-RECON.json", "expected_event_count": 57},
        {"subphase_id": "INITIAL_ACCESS", "subphase_title": "Initial Access", "file": "PHASE-05/02-INITIAL_ACCESS.json", "expected_event_count": 18},
        {"subphase_id": "EXECUTION", "subphase_title": "Execution", "file": "PHASE-05/03-EXECUTION.json", "expected_event_count": 22},
        {"subphase_id": "EXFILTRATION", "subphase_title": "Exfiltration", "file": "PHASE-05/04-EXFILTRATION.json", "expected_event_count": 3},
    ],
}

# Exact phase boundaries for the 500-event Hybrid Attack Chains (v2.0) dataset
PHASE_BOUNDARIES: dict[str, dict[str, Any]] = {
    "PHASE-01": {
        "requires_confirmed": None,
        "event_id_prefix": "EVT-1",
        "stage": "Phishing-to-Session Hijack",
        "time_window": ("2026-11-20T09:00:00Z", "2026-11-20T09:24:59Z"),
        "allowed_hosts": ["APP-MON-01", "WS-011", "WS-012", "WS-014", "WS-018", "WS-022"],
        "allowed_ip_cidrs": ["10.20.1.0/24", "10.20.4.0/24"],
        "allowed_ips": ["103.21.44.10", "185.220.101.8"],
        "allowed_users": [
            "a.sharma", "d.kumar", "j.chen", "k.verma", "m.patel",
            "r.nair", "s.iyer", "svc_ci", "svc_monitor",
        ],
        "forbidden_hosts": ["WEB-DMZ-01", "SRV-APP-04", "DB-SRV-01"],
        "forbidden_keywords": [
            "/api/upload",
            "sync_check.sh",
            "backup_helper.conf",
            ".bk_cache",
            "sync_decoder.py",
            "s3-cdn-sync.example.net",
            "finance_backup_q4.tar.gz",
            "203.0.113.80",
            "backup-agent.service",
            "crontab -r",
            "edrctl",
            "RevokeSession",
        ],
    },
    "PHASE-02": {
        "requires_confirmed": "PHASE-01",
        "event_id_prefix": "EVT-2",
        "stage": "Exposed Service-to-Lateral Pivot",
        "time_window": ("2026-11-20T09:25:00Z", "2026-11-20T09:49:59Z"),
        "allowed_hosts": ["APP-MON-01", "SRV-APP-04", "WEB-DMZ-01", "WS-011", "WS-012", "WS-018", "WS-022"],
        "allowed_ip_cidrs": ["10.20.1.0/24", "10.20.4.0/24"],
        "allowed_ips": ["10.20.0.15", "185.220.101.8"],
        "allowed_users": [
            "a.sharma", "d.kumar", "j.chen", "k.verma", "m.patel",
            "r.nair", "s.iyer", "svc_ci", "svc_monitor", "svc_web",
        ],
        "forbidden_hosts": ["WS-014", "DB-SRV-01"],
        "forbidden_keywords": [
            "backup_helper.conf",
            ".bk_cache",
            "sync_decoder.py",
            "s3-cdn-sync.example.net",
            "finance_backup_q4.tar.gz",
            "203.0.113.80",
            "backup-agent.service",
            "crontab -r",
            "edrctl",
            "RevokeSession",
            "MailboxRuleCreated",
            "ForwardAll",
        ],
    },
    "PHASE-03": {
        "requires_confirmed": "PHASE-02",
        "event_id_prefix": "EVT-3",
        "stage": "Secret Staging-to-Encoded Payload",
        "time_window": ("2026-11-20T09:50:00Z", "2026-11-20T10:14:59Z"),
        "allowed_hosts": ["APP-MON-01", "DB-SRV-01", "SRV-APP-04", "WS-011", "WS-012", "WS-018", "WS-022"],
        "allowed_ip_cidrs": ["10.20.1.0/24", "10.20.4.0/24"],
        "allowed_ips": [],
        "allowed_users": [
            "d.kumar", "db_admin", "j.chen", "k.verma", "m.patel",
            "r.nair", "s.iyer", "svc_ci", "svc_monitor", "svc_web",
        ],
        "forbidden_hosts": ["WS-014", "WEB-DMZ-01"],
        "forbidden_keywords": [
            "/api/upload",
            "sync_check.sh",
            "sync_decoder.py",
            "s3-cdn-sync.example.net",
            "203.0.113.80",
            "backup-agent.service",
            "crontab -r",
            "edrctl",
            "RevokeSession",
            "MailboxRuleCreated",
            "ForwardAll",
            "185.220.101.8",
        ],
    },
    "PHASE-04": {
        "requires_confirmed": "PHASE-03",
        "event_id_prefix": "EVT-4",
        "stage": "Command Tunnel-to-Encrypted Artifact",
        "time_window": ("2026-11-20T10:15:00Z", "2026-11-20T10:39:59Z"),
        "allowed_hosts": ["APP-MON-01", "DB-SRV-01", "SRV-APP-04", "WS-011", "WS-012", "WS-018", "WS-022"],
        "allowed_ip_cidrs": ["10.20.1.0/24", "10.20.4.0/24"],
        "allowed_ips": ["203.0.113.80"],
        "allowed_users": [
            "d.kumar", "j.chen", "k.verma", "m.patel", "r.nair",
            "s.iyer", "svc_ci", "svc_monitor", "svc_web",
        ],
        "forbidden_hosts": ["WS-014", "WEB-DMZ-01"],
        "forbidden_keywords": [
            "/api/upload",
            "sync_check.sh",
            "backup_helper.conf",
            "backup-agent.service",
            "crontab -r",
            "edrctl",
            "RevokeSession",
            "MailboxRuleCreated",
            "ForwardAll",
            "185.220.101.8",
        ],
    },
    "PHASE-05": {
        "requires_confirmed": "PHASE-04",
        "event_id_prefix": "EVT-5",
        "stage": "Data Exfiltration-to-Service Disruption",
        "time_window": ("2026-11-20T10:40:00Z", "2026-11-20T10:59:59Z"),
        "allowed_hosts": [
            "APP-MON-01", "DB-SRV-01", "SRV-APP-04", "WEB-DMZ-01",
            "WS-011", "WS-012", "WS-014", "WS-018", "WS-022",
        ],
        "allowed_ip_cidrs": ["10.20.1.0/24", "10.20.4.0/24"],
        "allowed_ips": ["10.20.0.15", "203.0.113.80"],
        "allowed_users": [
            "d.kumar", "db_admin", "j.chen", "k.verma", "m.patel",
            "r.nair", "s.iyer", "soc_responder", "svc_ci", "svc_monitor", "svc_web",
        ],
        "forbidden_hosts": [],
        "forbidden_keywords": [
            "/api/upload",
            "sync_check.sh",
            "backup_helper.conf",
            "sync_decoder.py",
            "MailboxRuleCreated",
            "ForwardAll",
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


def _ip_is_allowed(ip_val: str, rule: dict[str, Any]) -> bool:
    if ip_val in rule.get("allowed_ips", []):
        return True
    cidrs = rule.get("allowed_ip_cidrs", [])
    if not cidrs:
        return False
    try:
        addr = ipaddress.ip_address(ip_val)
    except ValueError:
        return False
    for cidr in cidrs:
        try:
            if addr in ipaddress.ip_network(cidr, strict=False):
                return True
        except ValueError:
            continue
    return False


class PhaseSimulatorGuard:
    """Enforces strict phase & sub-phase gating, CIDR/IP scope, MITRE enrichment, schema checks, and zero leakage."""

    def __init__(
        self,
        boundaries: Optional[dict[str, dict[str, Any]]] = None,
        subphases: Optional[dict[str, list[dict[str, Any]]]] = None,
        scenario_id: str = SCENARIO_ID,
        mitre_map: Optional[dict[tuple[str, str], dict[str, str]]] = None,
    ) -> None:
        self.scenario_id = scenario_id
        self.phases = boundaries or {k: dict(v) for k, v in PHASE_BOUNDARIES.items()}
        self.subphases = subphases or {
            k: [dict(sp) for sp in v] for k, v in PHASE_SUBPHASES.items()
        }
        self.mitre_map = mitre_map or dict(MITRE_ATTACK_MAP)
        self._seen_event_ids: set[str] = set()

    @classmethod
    def from_config_file(cls, config_path: Path) -> "PhaseSimulatorGuard":
        """Config-driven multi-scenario loader: load boundaries/subphases from an external JSON manifest."""
        data = json.loads(config_path.read_text(encoding="utf-8-sig"))
        scenario_id = data.get("scenario_id", SCENARIO_ID)
        boundaries = data.get("phase_boundaries", PHASE_BOUNDARIES)
        subphases = data.get("phase_subphases", PHASE_SUBPHASES)
        mitre_raw = data.get("mitre_attack_map")
        mitre_map = None
        if isinstance(mitre_raw, dict):
            mitre_map = {}
            for key, val in mitre_raw.items():
                if ":" in key:
                    p, sp = key.split(":", 1)
                    mitre_map[(p.strip(), sp.strip())] = val
        return cls(
            boundaries=boundaries,
            subphases=subphases,
            scenario_id=scenario_id,
            mitre_map=mitre_map,
        )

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
        if phase_id not in self.subphases:
            raise ValueError(f"Unknown phase_id: {phase_id}")
        return [
            sp["subphase_id"]
            for sp in self.subphases[phase_id]
            if include_empty or sp.get("expected_event_count", 1) > 0
        ]

    def get_active_subphases(self, phase_id: str) -> list[dict[str, Any]]:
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
        return int(meta.get("expected_event_count", 0)) > 0

    def get_mitre_info(self, phase_id: str, subphase_id: Optional[str]) -> Optional[dict[str, str]]:
        if not subphase_id:
            return None
        return self.mitre_map.get((phase_id, subphase_id))

    @staticmethod
    def _fmt_ts(dt: datetime) -> str:
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    def get_subphase_time_windows(self, phase_id: str) -> dict[str, tuple[datetime, datetime]]:
        """
        Partitions `phase_id`'s time_window into strictly non-overlapping, sequential
        (start_dt, end_dt) slots matching the displayed order of active sub-phases.
        """
        if phase_id not in self.phases:
            raise ValueError(f"Unknown phase_id: {phase_id}")
        rule = self.phases[phase_id]
        start_dt = self._parse_ts(rule["time_window"][0])
        end_dt = self._parse_ts(rule["time_window"][1])
        total_secs = max(1, int((end_dt - start_dt).total_seconds()))

        active = self.get_active_subphases(phase_id)
        if not active:
            return {}

        n_sp = len(active)
        usable = max(n_sp, total_secs - (n_sp - 1))
        total_cnt = max(1, sum(max(1, int(sp.get("expected_event_count", 1))) for sp in active))

        min_slot = min(60, usable // n_sp)
        allocs = [
            max(min_slot, int(usable * max(1, int(sp.get("expected_event_count", 1))) / total_cnt))
            for sp in active
        ]
        # Ensure PHASE-01 INITIAL_ACCESS has >= 300s to preserve the 163s impossible-travel delta cleanly
        if phase_id == "PHASE-01" and active[0]["subphase_id"] == "INITIAL_ACCESS" and usable >= 400 and allocs[0] < 300:
            diff = 300 - allocs[0]
            allocs[0] = 300
            if len(allocs) > 1:
                allocs[1] = max(min_slot, allocs[1] - diff)

        remainder = usable - sum(allocs)
        max_idx = max(range(len(allocs)), key=lambda i: allocs[i])
        allocs[max_idx] += remainder

        slots: dict[str, tuple[datetime, datetime]] = {}
        cur = start_dt
        for sp, dur in zip(active, allocs):
            s_end = cur + timedelta(seconds=max(0, dur))
            if s_end > end_dt:
                s_end = end_dt
            slots[sp["subphase_id"]] = (cur, s_end)
            cur = s_end + timedelta(seconds=1)
        return slots

    def get_subphase_time_window(self, phase_id: str, subphase_id: str) -> tuple[datetime, datetime]:
        slots = self.get_subphase_time_windows(phase_id)
        if subphase_id not in slots:
            rule = self.phases[phase_id]
            return (self._parse_ts(rule["time_window"][0]), self._parse_ts(rule["time_window"][1]))
        return slots[subphase_id]

    @staticmethod
    def _distribute_monotonic_offsets(
        count: int, start_sec: int, end_sec: int, orig_secs: list[float]
    ) -> list[int]:
        if count == 0:
            return []
        if count == 1:
            return [start_sec]
        span = max(0, end_sec - start_sec)
        o_min, o_max = orig_secs[0], orig_secs[-1]
        o_span = o_max - o_min

        out: list[int] = []
        for i in range(count):
            frac = ((orig_secs[i] - o_min) / o_span) if o_span > 0 else (i / (count - 1))
            out.append(start_sec + int(round(frac * span)))

        min_step = 1 if span >= (count - 1) else 0
        for i in range(1, count):
            if out[i] < out[i - 1] + min_step:
                out[i] = out[i - 1] + min_step
        if out[-1] > end_sec:
            out[-1] = end_sec
            for i in range(count - 2, -1, -1):
                if out[i] > out[i + 1] - min_step:
                    out[i] = out[i + 1] - min_step
        return [max(start_sec, min(end_sec, s)) for s in out]

    def align_subphase_events_timeline(
        self,
        phase_id: str,
        subphase_id: str,
        events: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """
        Remaps sorted subphase events into that subphase's non-overlapping sequential
        time slot while preserving `original_timestamp` and exact `delta_seconds`
        between paired session events (e.g., 163s impossible travel in PHASE-01).
        """
        if not events:
            return []

        slot_start, slot_end = self.get_subphase_time_window(phase_id, subphase_id)
        slot_span = max(0, int((slot_end - slot_start).total_seconds()))
        sorted_events = sorted(
            events,
            key=lambda item: self._parse_ts(item.get("original_timestamp") or item["timestamp"]),
        )
        n = len(sorted_events)
        orig_secs = [
            self._parse_ts(ev.get("original_timestamp") or ev["timestamp"]).timestamp()
            for ev in sorted_events
        ]

        def _extract_field(ev_obj: dict[str, Any], key: str) -> Optional[Any]:
            if ev_obj.get(key) is not None:
                return ev_obj.get(key)
            d_obj = ev_obj.get("data")
            if isinstance(d_obj, dict) and d_obj.get(key) is not None:
                return d_obj.get(key)
            return None

        def _extract_session_id(ev_obj: dict[str, Any]) -> Optional[str]:
            val = _extract_field(ev_obj, "session_id")
            if val:
                return str(val)
            msg = ev_obj.get("message") if isinstance(ev_obj.get("message"), str) else ""
            m_s = re.search(r"SessionID=([A-Za-z0-9_-]+)", msg)
            return m_s.group(1) if m_s else None

        def _extract_asn(ev_obj: dict[str, Any]) -> Optional[str]:
            val = _extract_field(ev_obj, "asn")
            if val:
                return str(val).upper()
            msg = ev_obj.get("message") if isinstance(ev_obj.get("message"), str) else ""
            m_a = re.search(r"\b(AS\d+)\b", msg, flags=re.IGNORECASE)
            return m_a.group(1).upper() if m_a else None

        anchor_pair: Optional[tuple[int, int, int]] = None
        for idx_b, ev in enumerate(sorted_events):
            raw_delta = _extract_field(ev, "delta_seconds")
            sess_b = _extract_session_id(ev)
            msg_b = ev.get("message") if isinstance(ev.get("message"), str) else ""
            if raw_delta is None and msg_b:
                m_d = re.search(r"delta=(\d+)s", msg_b)
                if m_d:
                    raw_delta = int(m_d.group(1))
            if raw_delta is None:
                continue

            delta_int = int(raw_delta)
            if not (0 < delta_int < slot_span):
                continue

            prev_ip = _extract_field(ev, "previous_ip")
            prev_asn_raw = _extract_field(ev, "previous_asn")
            prev_asn = str(prev_asn_raw).upper() if prev_asn_raw else None
            ev_b_type = str(ev.get("event_type") or "")

            # Score all preceding events so intermediate same-session events (e.g. /auth/callback)
            # never steal the anchor away from the real paired login (matching previous_ip / previous_asn / orig delta).
            best_candidate: Optional[tuple[tuple[int, int, int, int, int, int], int]] = None
            for idx_a in range(idx_b - 1, -1, -1):
                ea = sorted_events[idx_a]
                sa = _extract_session_id(ea)
                if sess_b and sa != sess_b:
                    continue

                ip_a = _extract_field(ea, "source_ip")
                asn_a = _extract_asn(ea)
                ip_match = 1 if (prev_ip and ip_a and str(ip_a) == str(prev_ip)) else 0
                asn_match = 1 if (prev_asn and asn_a and asn_a == prev_asn) else 0
                orig_diff = round(orig_secs[idx_b] - orig_secs[idx_a])
                exact_orig_delta = 1 if abs(orig_diff - delta_int) <= 1 else 0
                type_match = 1 if (ev_b_type and str(ea.get("event_type") or "") == ev_b_type) else 0

                # If previous_ip or previous_asn is explicitly provided on ev_b, require at least one
                # metadata match or an exact original timestamp delta match.
                if (prev_ip or prev_asn) and not (ip_match or asn_match or exact_orig_delta):
                    continue

                # Higher tuple wins: both prev_ip & prev_asn -> single meta match -> exact original delta -> same event_type -> closest delta -> most recent
                both_meta = 1 if (prev_ip and prev_asn and ip_match and asn_match) else 0
                score = (
                    both_meta,
                    ip_match + asn_match,
                    exact_orig_delta,
                    type_match,
                    -abs(orig_diff - delta_int),
                    idx_a,
                )
                if best_candidate is None or score > best_candidate[0]:
                    best_candidate = (score, idx_a)

            if best_candidate is not None:
                anchor_pair = (best_candidate[1], idx_b, delta_int)
                break

        if anchor_pair is not None:
            idx_a, idx_b, delta_int = anchor_pair
            min_a = idx_a
            max_a = slot_span - delta_int - (n - 1 - idx_b)
            if max_a >= min_a:
                frac_a = idx_a / max(1, n - 1)
                sec_a = min_a + int(round(frac_a * (max_a - min_a)))
                sec_b = sec_a + delta_int
                left = self._distribute_monotonic_offsets(idx_a + 1, 0, sec_a, orig_secs[:idx_a + 1])
                left[-1] = sec_a
                mid = self._distribute_monotonic_offsets(idx_b - idx_a + 1, sec_a, sec_b, orig_secs[idx_a:idx_b + 1])
                mid[0], mid[-1] = sec_a, sec_b
                right = self._distribute_monotonic_offsets(n - idx_b, sec_b, slot_span, orig_secs[idx_b:])
                right[0] = sec_b
                offsets = left[:-1] + mid[:-1] + right
            else:
                offsets = self._distribute_monotonic_offsets(n, 0, slot_span, orig_secs)
        else:
            offsets = self._distribute_monotonic_offsets(n, 0, slot_span, orig_secs)

        aligned: list[dict[str, Any]] = []
        for ev, off in zip(sorted_events, offsets):
            updated = dict(ev)
            updated.setdefault("original_timestamp", ev["timestamp"])
            updated["timestamp"] = self._fmt_ts(slot_start + timedelta(seconds=off))
            updated["timeline_aligned"] = True
            aligned.append(updated)
        return aligned

    def build_scoped_prompt(
        self,
        phase_id: str,
        completed_phases: set[str],
        subphase_id: Optional[str] = None,
        retry_feedback: Optional[list[dict[str, Any]]] = None,
    ) -> str:
        """Builds a single-phase/subphase LLM prompt with zero leakage and optional self-healing feedback."""
        if not self.is_phase_unlocked(phase_id, completed_phases):
            prereq = self.phases.get(phase_id, {}).get("requires_confirmed")
            raise PermissionError(
                f"{phase_id} is locked until prerequisite {prereq} is confirmed."
            )

        rule = self.phases[phase_id]
        start_ts, end_ts = rule["time_window"]
        prefix = rule["event_id_prefix"]
        ip_scope = list(rule.get("allowed_ip_cidrs", [])) + list(rule.get("allowed_ips", []))

        subphase_block = ""
        if subphase_id:
            sp_meta = self.get_subphase_meta(phase_id, subphase_id)
            if int(sp_meta.get("expected_event_count", 0)) == 0:
                raise ValueError(
                    f"Sub-phase '{subphase_id}' has 0 events in {phase_id} and must not be simulated."
                )
            mitre = self.get_mitre_info(phase_id, subphase_id)
            mitre_line = (
                f"MITRE ATT&CK alignment: {mitre['technique_id']} ({mitre['tactic']} - {mitre['technique_name']})\n"
                if mitre
                else ""
            )
            subphase_block = (
                f"ACTIVE SUB-PHASE ONLY: {subphase_id} ({sp_meta['subphase_title']})\n"
                f"Expected event count: {sp_meta['expected_event_count']}\n"
                f"{mitre_line}"
                f"Generate ONLY telemetry belonging to the '{sp_meta['subphase_title']}' kill-chain step.\n"
                f"Do NOT include logs from other sub-phases of {phase_id}.\n"
                f"Include \"subphase_id\": \"{subphase_id}\" on every event.\n\n"
            )

        retry_block = ""
        if retry_feedback:
            summary_lines = []
            for item in retry_feedback[:8]:
                label = item.get("event_id") or f"index {item.get('index')}"
                reasons_str = ", ".join(item.get("reasons", []))
                summary_lines.append(f"- Event {label}: {reasons_str}")
            retry_block = (
                "\nCORRECTION REQUIRED (PREVIOUS OUTPUT FAILED VALIDATION):\n"
                + "\n".join(summary_lines)
                + "\nFix ALL violations above and regenerate strictly valid JSON.\n"
            )

        return (
            f"You are a synthetic SOC telemetry generator for scenario {self.scenario_id} (Hybrid Attack Chains v2.0).\n"
            f"ACTIVE PHASE ONLY: {phase_id} - {rule['stage']}\n"
            f"{subphase_block}"
            f"STRICT OUTPUT RULES:\n"
            f"1. Generate telemetry ONLY for {phase_id}. Do NOT include events from earlier or later phases.\n"
            f"2. Return ONLY a valid JSON object with keys: scenario_id, phase_id, events (array).\n"
            f"3. Every event MUST include: event_id, scenario_id, phase_id, timestamp, hostname, event_type, message.\n"
            f"4. Use sequential, unique event_id values starting with '{prefix}' (e.g., {prefix}101..{prefix}200).\n"
            f"5. Timestamps MUST be UTC ISO-8601 in ascending order between {start_ts} and {end_ts}.\n"
            f"6. Allowed hosts ONLY: {rule['allowed_hosts']}.\n"
            f"7. Allowed IPs / CIDRs ONLY: {ip_scope}.\n"
            f"8. Allowed users ONLY: {rule['allowed_users']}.\n"
            f"9. NEVER reference forbidden hosts: {rule['forbidden_hosts']}.\n"
            f"10. NEVER reference forbidden keywords: {rule['forbidden_keywords']}.\n"
            f"11. Escape all double quotes inside command_line and message strings so JSON is strictly valid.\n"
            f"{retry_block}"
        )

    def validate_and_filter_logs(
        self,
        phase_id: str,
        logs: list[dict[str, Any]],
        reset_seen_for_phase: bool = False,
        subphase_id: Optional[str] = None,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """Validates raw events, enriches with MITRE metadata, and returns (valid_logs, rejected)."""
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
                if ip_val and not _ip_is_allowed(ip_val, rule):
                    reasons.append(f"out-of-scope {ip_field}: {ip_val}")

            serialized = json.dumps(raw_log).lower()
            for kw in rule.get("forbidden_keywords", []):
                if kw.lower() in serialized:
                    reasons.append(f"forbidden keyword leaked: {kw}")
            for fh in rule.get("forbidden_hosts", []):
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
                    if not enriched.get("is_benign_noise"):
                        mitre = self.get_mitre_info(phase_id, subphase_id)
                        if mitre:
                            enriched.setdefault("mitre_attack", dict(mitre))
                enriched.setdefault("is_benign_noise", False)
                valid_logs.append(enriched)

        valid_logs.sort(key=lambda item: self._parse_ts(item["timestamp"]))
        return valid_logs, rejected


class SOCAISimulator:
    """
    Hybrid Attack Chains (v2.1) AI Simulator & Replay Orchestrator:
      - Phase-gated & sub-phase-gated simulation with persistent scroll history
      - Optional direct dataset replay via subphases_dir (500-event Hybrid Attack Chains)
      - Auto-retry self-healing loop for LLM calls
      - MITRE ATT&CK enrichment
      - Optional realistic benign SOC noise injection
      - Built-in telemetry quality & drift metrics
    """

    def __init__(
        self,
        llm_callable: Optional[Callable[[str], str]] = None,
        guard: Optional[PhaseSimulatorGuard] = None,
        max_retries: int = 2,
        include_noise: bool = False,
        subphases_dir: Optional[Path] = None,
        align_subphase_timeline: bool = True,
    ) -> None:
        self.guard = guard or PhaseSimulatorGuard()
        self.llm_callable = llm_callable
        self.max_retries = max(0, max_retries)
        self.include_noise = include_noise
        self.subphases_dir = Path(subphases_dir) if subphases_dir else None
        self.align_subphase_timeline = align_subphase_timeline
        self.completed_phases: set[str] = set()
        self.completed_subphases: list[tuple[str, str]] = []
        self.generated_phases: dict[str, list[dict[str, Any]]] = {}
        self.generated_subphases: dict[tuple[str, str], list[dict[str, Any]]] = {}
        self.cumulative_logs: list[dict[str, Any]] = []
        self._cumulative_ids: set[str] = set()
        self.active_phase: Optional[str] = None
        self.active_subphase: Optional[str] = None
        self.metrics: dict[str, Any] = {
            "llm_calls": 0,
            "retries_triggered": 0,
            "total_valid_logs": 0,
            "total_rejected_logs": 0,
            "benign_noise_logs": 0,
            "empty_subphases_skipped": 0,
            "duplicate_triggers_blocked": 0,
        }

    @staticmethod
    def _extract_json_payload(raw_text: str) -> list[dict[str, Any]]:
        cleaned = raw_text.strip()
        fence_match = re.search(r"```(?:json)?\s*(.*?)\s*```", cleaned, flags=re.DOTALL)
        if fence_match:
            cleaned = fence_match.group(1).strip()
        return _extract_events_from_json(json.loads(cleaned))

    def _append_to_cumulative(self, logs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        newly_added: list[dict[str, Any]] = []
        for log in logs:
            eid = _get_event_id(log)
            if eid and eid not in self._cumulative_ids:
                self._cumulative_ids.add(eid)
                self.cumulative_logs.append(log)
                newly_added.append(log)
        return newly_added

    def get_visible_logs(self) -> list[dict[str, Any]]:
        return list(self.cumulative_logs)

    def get_metrics(self) -> dict[str, Any]:
        return dict(self.metrics)

    @staticmethod
    def stamp_runtime_timestamp(event: dict[str, Any]) -> dict[str, Any]:
        """Stamp an emitted event with current India time while retaining its source time."""
        if not event.get("original_timestamp"):
            event["original_timestamp"] = event.get("timestamp")
        event["timestamp"] = datetime.now(INDIA_TIMEZONE).isoformat(timespec="milliseconds")
        return event

    def get_attacker_bar_state(self) -> dict[str, Any]:
        return {
            "scenario_id": self.guard.scenario_id,
            "simulator_version": SIMULATOR_VERSION,
            "active_phase": self.active_phase,
            "active_subphase": self.active_subphase,
            "active_subphase_title": SUBPHASE_TITLES.get(self.active_subphase or "", None),
            "completed_phases": sorted(self.completed_phases),
            "completed_subphases": [
                {"phase_id": p, "subphase_id": sp} for p, sp in self.completed_subphases
            ],
            "total_visible_logs": len(self.cumulative_logs),
            "include_noise": self.include_noise,
            "align_subphase_timeline": self.align_subphase_timeline,
        }

    def confirm_phase(self, phase_id: str) -> None:
        if phase_id not in self.guard.phases:
            raise ValueError(f"Unknown phase_id: {phase_id}")
        self.completed_phases.add(phase_id)

    def _load_subphase_from_dir(self, phase_id: str, subphase_id: str) -> Optional[list[dict[str, Any]]]:
        if not self.subphases_dir:
            return None
        sp_meta = self.guard.get_subphase_meta(phase_id, subphase_id)
        file_path = self.subphases_dir / sp_meta["file"]
        if not file_path.exists():
            return None
        parsed = json.loads(file_path.read_text(encoding="utf-8-sig"))
        return _extract_events_from_json(parsed)

    def _build_benign_noise_event(self, phase_id: str, subphase_id: str) -> dict[str, Any]:
        """Generates a realistic, in-scope benign background SOC event for realism."""
        rule = self.guard.phases[phase_id]
        slot_start, slot_end = self.guard.get_subphase_time_window(phase_id, subphase_id)
        mid_offset = min(5, max(0, int((slot_end - slot_start).total_seconds()) // 2))
        noise_ts = (slot_start + timedelta(seconds=mid_offset)).strftime("%Y-%m-%dT%H:%M:%SZ")
        host = rule["allowed_hosts"][0]
        user = "svc_monitor" if "svc_monitor" in rule["allowed_users"] else rule["allowed_users"][0]
        ip = "10.20.1.11"
        if not _ip_is_allowed(ip, rule):
            ip = rule["allowed_ips"][0] if rule.get("allowed_ips") else "10.20.1.11"
        prefix = rule["event_id_prefix"]
        return {
            "event_id": f"{prefix}-NOISE-{subphase_id[:3]}",
            "scenario_id": self.guard.scenario_id,
            "phase_id": phase_id,
            "subphase_id": subphase_id,
            "timestamp": noise_ts,
            "hostname": host,
            "username": user,
            "source_ip": ip,
            "event_type": "system_health",
            "is_benign_noise": True,
            "message": f"Routine telemetry heartbeat & log rotation completed cleanly on {host}.",
        }

    def _acquire_and_validate_subphase(
        self,
        phase_id: str,
        subphase_id: str,
        raw_events_override: Optional[list[dict[str, Any]]] = None,
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]], int]:
        """
        Fetches events (via override, configured subphases_dir, LLM with self-healing retries, or mock),
        validates them, and returns (valid_logs, rejected, retries_used).
        """
        if raw_events_override is not None:
            valid_logs, rejected = self.guard.validate_and_filter_logs(
                phase_id, raw_events_override, reset_seen_for_phase=False, subphase_id=subphase_id
            )
            self.metrics["total_rejected_logs"] += len(rejected)
            return valid_logs, rejected, 0

        if self.llm_callable is None:
            disk_events = self._load_subphase_from_dir(phase_id, subphase_id)
            raw_events = disk_events if disk_events is not None else self._mock_subphase_events(phase_id, subphase_id)
            valid_logs, rejected = self.guard.validate_and_filter_logs(
                phase_id, raw_events, reset_seen_for_phase=False, subphase_id=subphase_id
            )
            self.metrics["total_rejected_logs"] += len(rejected)
            return valid_logs, rejected, 0

        retry_feedback: Optional[list[dict[str, Any]]] = None
        collected_valid: list[dict[str, Any]] = []
        last_rejected: list[dict[str, Any]] = []
        retries_used = 0

        for attempt in range(self.max_retries + 1):
            prompt = self.guard.build_scoped_prompt(
                phase_id,
                self.completed_phases,
                subphase_id=subphase_id,
                retry_feedback=retry_feedback,
            )
            self.metrics["llm_calls"] += 1
            try:
                raw_text = self.llm_callable(prompt)
                raw_events = self._extract_json_payload(raw_text)
            except Exception as exc:
                last_rejected = [{"index": 0, "event_id": None, "reasons": [f"LLM JSON parse error: {exc}"]}]
                self.metrics["total_rejected_logs"] += 1
                if attempt < self.max_retries:
                    retries_used += 1
                    self.metrics["retries_triggered"] += 1
                    retry_feedback = last_rejected
                    continue
                break

            valid_logs, rejected = self.guard.validate_and_filter_logs(
                phase_id, raw_events, reset_seen_for_phase=False, subphase_id=subphase_id
            )
            collected_valid.extend(valid_logs)
            last_rejected = rejected
            self.metrics["total_rejected_logs"] += len(rejected)

            if not rejected and collected_valid:
                break
            if attempt < self.max_retries:
                retries_used += 1
                self.metrics["retries_triggered"] += 1
                retry_feedback = rejected or [
                    {"index": 0, "event_id": None, "reasons": ["LLM returned 0 valid events"]}
                ]

        collected_valid.sort(key=lambda item: self.guard._parse_ts(item["timestamp"]))
        return collected_valid, last_rejected, retries_used

    def generate_subphase(
        self,
        phase_id: str,
        subphase_id: str,
        raw_events_override: Optional[list[dict[str, Any]]] = None,
        include_noise: Optional[bool] = None,
        align_timeline: Optional[bool] = None,
    ) -> dict[str, Any]:
        """Simulates ONLY (phase_id, subphase_id) with self-healing retries, MITRE tags & scroll history."""
        if not self.guard.is_phase_unlocked(phase_id, self.completed_phases):
            prereq = self.guard.phases.get(phase_id, {}).get("requires_confirmed")
            raise PermissionError(
                f"{phase_id} is locked until prerequisite {prereq} is confirmed."
            )

        if not self.guard.is_subphase_active(phase_id, subphase_id):
            self.metrics["empty_subphases_skipped"] += 1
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
                "retries_used": 0,
                "new_logs": [],
                "rejected": rejected,
                "visible_logs": self.get_visible_logs(),
            }

        if (phase_id, subphase_id) in self.generated_subphases:
            self.metrics["duplicate_triggers_blocked"] += 1
            self.active_phase = phase_id
            self.active_subphase = subphase_id
            return {
                "phase_id": phase_id,
                "subphase_id": subphase_id,
                "subphase_title": SUBPHASE_TITLES.get(subphase_id, subphase_id),
                "skipped_empty_subphase": False,
                "already_simulated": True,
                "retries_used": 0,
                "new_logs": [],
                "rejected": [],
                "visible_logs": self.get_visible_logs(),
            }

        valid_logs, rejected, retries_used = self._acquire_and_validate_subphase(
            phase_id, subphase_id, raw_events_override=raw_events_override
        )

        use_align = self.align_subphase_timeline if align_timeline is None else align_timeline
        if use_align and valid_logs:
            valid_logs = self.guard.align_subphase_events_timeline(phase_id, subphase_id, valid_logs)

        use_noise = self.include_noise if include_noise is None else include_noise
        if use_noise and valid_logs:
            noise_raw = [self._build_benign_noise_event(phase_id, subphase_id)]
            noise_valid, _ = self.guard.validate_and_filter_logs(
                phase_id, noise_raw, reset_seen_for_phase=False, subphase_id=subphase_id
            )
            if noise_valid:
                valid_logs.extend(noise_valid)
                valid_logs.sort(key=lambda item: self.guard._parse_ts(item["timestamp"]))
                self.metrics["benign_noise_logs"] += len(noise_valid)

        self.active_phase = phase_id
        self.active_subphase = subphase_id
        newly_added = self._append_to_cumulative(valid_logs)
        self.metrics["total_valid_logs"] += len(newly_added)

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
            "retries_used": retries_used,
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
        include_noise: Optional[bool] = None,
        align_timeline: Optional[bool] = None,
    ) -> Iterator[dict[str, Any]]:
        """Streaming generator for the attacker bar with MITRE tags, self-healing retries, and scroll persistence."""
        if not self.guard.is_phase_unlocked(phase_id, self.completed_phases):
            prereq = self.guard.phases.get(phase_id, {}).get("requires_confirmed")
            raise PermissionError(
                f"{phase_id} is locked until prerequisite {prereq} is confirmed."
            )

        if not self.guard.is_subphase_active(phase_id, subphase_id):
            self.metrics["empty_subphases_skipped"] += 1
            return

        if (phase_id, subphase_id) in self.generated_subphases:
            self.metrics["duplicate_triggers_blocked"] += 1
            self.active_phase = phase_id
            self.active_subphase = subphase_id
            return

        valid_logs, _, _ = self._acquire_and_validate_subphase(
            phase_id, subphase_id, raw_events_override=raw_events_override
        )

        use_align = self.align_subphase_timeline if align_timeline is None else align_timeline
        if use_align and valid_logs:
            valid_logs = self.guard.align_subphase_events_timeline(phase_id, subphase_id, valid_logs)

        use_noise = self.include_noise if include_noise is None else include_noise
        if use_noise and valid_logs:
            noise_raw = [self._build_benign_noise_event(phase_id, subphase_id)]
            noise_valid, _ = self.guard.validate_and_filter_logs(
                phase_id, noise_raw, reset_seen_for_phase=False, subphase_id=subphase_id
            )
            if noise_valid:
                valid_logs.extend(noise_valid)
                valid_logs.sort(key=lambda item: self.guard._parse_ts(item["timestamp"]))
                self.metrics["benign_noise_logs"] += len(noise_valid)

        self.active_phase = phase_id
        self.active_subphase = subphase_id
        self.generated_subphases[(phase_id, subphase_id)] = valid_logs

        for ev in valid_logs:
            added = self._append_to_cumulative([ev])
            self.metrics["total_valid_logs"] += len(added)
            if delay_seconds > 0:
                time.sleep(delay_seconds)
            self.stamp_runtime_timestamp(ev)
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
        prompt = self.guard.build_scoped_prompt(phase_id, self.completed_phases)
        if raw_events_override is not None:
            raw_events = raw_events_override
        elif self.llm_callable is not None:
            self.metrics["llm_calls"] += 1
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
        added = self._append_to_cumulative(valid_logs)
        self.metrics["total_valid_logs"] += len(added)
        self.metrics["total_rejected_logs"] += len(rejected)
        return valid_logs, rejected

    def export_phase_json(self, phase_id: str, output_path: Path) -> Path:
        events = self.generated_phases.get(phase_id, [])
        payload = {
            "scenario_id": self.guard.scenario_id,
            "phase_id": phase_id,
            "stage": self.guard.phases[phase_id]["stage"],
            "event_count": len(events),
            "events": events,
        }
        output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        return output_path

    def validate_project_dir(self, project_dir: Path) -> dict[str, dict[str, Any]]:
        phase_files: dict[str, Path] = {}
        for json_file in sorted(project_dir.glob("*.json")):
            if any(
                skip in json_file.name.lower()
                for skip in ("integration", "report", "investigation", "evaluator")
            ):
                continue
            pid = _detect_phase_from_path(json_file)
            if pid and pid not in phase_files:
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
                    result = self.generate_subphase(phase_id, sp_id, raw_events_override=events, include_noise=False, align_timeline=False)
                    accepted_count = len(result["new_logs"])
                    rejected_items = list(result["rejected"])
                    if (len(events) > 0 or accepted_count > 0) and not rejected_items:
                        rejected_items = [
                            {
                                "index": idx,
                                "event_id": _get_event_id(ev) if isinstance(ev, dict) else None,
                                "reasons": [
                                    f"subphase '{sp_id}' expects 0 events in {phase_id}, found {len(events)} event(s)"
                                ],
                            }
                            for idx, ev in enumerate(events)
                        ]
                    empty_ok = (len(events) == 0 and accepted_count == 0 and len(rejected_items) == 0)
                    phase_report.append(
                        {
                            "subphase_id": sp_id,
                            "file": sp_meta["file"],
                            "status": "PASS" if empty_ok else "FAIL",
                            "expected_count": 0,
                            "valid_count": accepted_count,
                            "rejected_count": len(rejected_items),
                            "rejected": rejected_items,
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
                result = self.generate_subphase(phase_id, sp_id, raw_events_override=events, include_noise=False, align_timeline=False)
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
                    tag = "NOISE" if ev.get("is_benign_noise") else (ev.get("mitre_attack", {}).get("technique_id") or "ALERT")
                    print(
                        f"    + [{tag}] {ev['event_id']} | {ev['timestamp']} | {ev['hostname']} "
                        f"| {ev['event_type']} (scroll total: {frame['total_visible_logs']})"
                    )
            self.confirm_phase(phase_id)

    def verify_aligned_timeline_dir(self, subphases_root: Path) -> dict[str, Any]:
        """
        Runs a full timeline & session-delta regression check against a real
        SOC-IDS-001/phases directory (500 events across 5 phases / 16 active subphases).
        Verifies:
          - Every subphase aligns cleanly into non-overlapping monotonic time slots
          - Zero backward timestamp jumps across all 500 events
          - Exact `delta_seconds` preservation on paired impossible-travel events (e.g., EVT-1175 -> EVT-1192 = 163s)
        """
        prev_max_ts: Optional[datetime] = None
        total_events = 0
        subphase_ranges: list[dict[str, Any]] = []
        delta_checks: list[dict[str, Any]] = []
        errors: list[str] = []

        for phase_id in PHASE_ORDER:
            for sp_meta in self.guard.get_active_subphases(phase_id):
                sp_id = sp_meta["subphase_id"]
                file_path = subphases_root / sp_meta["file"]
                if not file_path.exists():
                    errors.append(f"Missing subphase file: {file_path}")
                    continue

                parsed = json.loads(file_path.read_text(encoding="utf-8-sig"))
                raw_events = _extract_events_from_json(parsed)
                aligned = self.guard.align_subphase_events_timeline(phase_id, sp_id, raw_events)
                if not aligned:
                    continue

                total_events += len(aligned)
                sp_ts = [self.guard._parse_ts(e["timestamp"]) for e in aligned]
                for i in range(1, len(sp_ts)):
                    if sp_ts[i] < sp_ts[i - 1]:
                        errors.append(f"{phase_id}/{sp_id}: backward jump at index {i}: {sp_ts[i-1]} -> {sp_ts[i]}")
                if prev_max_ts is not None and sp_ts[0] <= prev_max_ts:
                    errors.append(f"{phase_id}/{sp_id}: overlap with previous subphase ({prev_max_ts} >= {sp_ts[0]})")
                prev_max_ts = sp_ts[-1]

                subphase_ranges.append({
                    "phase_id": phase_id,
                    "subphase_id": sp_id,
                    "event_count": len(aligned),
                    "start": aligned[0]["timestamp"],
                    "end": aligned[-1]["timestamp"],
                })

                # Check any explicit delta_seconds pair inside this subphase (e.g. EVT-1175 -> EVT-1192)
                for idx_b, ev_b in enumerate(aligned):
                    d_b = ev_b.get("data") if isinstance(ev_b.get("data"), dict) else {}
                    raw_delta = ev_b.get("delta_seconds") if ev_b.get("delta_seconds") is not None else d_b.get("delta_seconds")
                    if raw_delta is None:
                        continue
                    expected_delta = int(raw_delta)
                    prev_ip = ev_b.get("previous_ip") or d_b.get("previous_ip")
                    prev_asn = ev_b.get("previous_asn") or d_b.get("previous_asn")
                    sess_b = ev_b.get("session_id") or d_b.get("session_id")
                    prev_asn = str(prev_asn).upper() if prev_asn else None

                    def _field(ev_obj: dict[str, Any], key: str) -> Optional[Any]:
                        if ev_obj.get(key) is not None:
                            return ev_obj.get(key)
                        data_obj = ev_obj.get("data")
                        if isinstance(data_obj, dict):
                            return data_obj.get(key)
                        return None

                    def _event_asn(ev_obj: dict[str, Any]) -> Optional[str]:
                        value = _field(ev_obj, "asn")
                        if value:
                            return str(value).upper()
                        message = ev_obj.get("message") if isinstance(ev_obj.get("message"), str) else ""
                        match = re.search(r"\b(AS\d+)\b", message, flags=re.IGNORECASE)
                        return match.group(1).upper() if match else None

                    # Use the same ranking as align_subphase_events_timeline().
                    # Several events can share a session, IP and ASN; selecting
                    # the last one (as the old verifier did) can choose an
                    # OAuth token event instead of the paired IdP sign-in.
                    best_anchor: Optional[tuple[tuple[int, int, int, int, int, int], dict[str, Any]]] = None
                    original_b = self.guard._parse_ts(ev_b.get("original_timestamp") or ev_b["timestamp"])
                    for idx_a, ev_a in enumerate(aligned[:idx_b]):
                        d_a = ev_a.get("data") if isinstance(ev_a.get("data"), dict) else {}
                        ip_a = _field(ev_a, "source_ip")
                        asn_a = _event_asn(ev_a)
                        sess_a = _field(ev_a, "session_id")
                        if not sess_a and isinstance(ev_a.get("message"), str):
                            session_match = re.search(r"SessionID=([A-Za-z0-9_-]+)", ev_a["message"])
                            sess_a = session_match.group(1) if session_match else None
                        if sess_b and sess_a != sess_b:
                            continue
                        ip_match = bool(prev_ip and ip_a and str(ip_a) == str(prev_ip))
                        asn_match = bool(prev_asn and asn_a and asn_a == prev_asn)
                        original_a = self.guard._parse_ts(ev_a.get("original_timestamp") or ev_a["timestamp"])
                        original_delta = round((original_b - original_a).total_seconds())
                        exact_original_delta = abs(original_delta - expected_delta) <= 1
                        type_match = bool(
                            ev_b.get("event_type")
                            and ev_a.get("event_type") == ev_b.get("event_type")
                        )
                        if (prev_ip or prev_asn) and not (ip_match or asn_match or exact_original_delta):
                            continue
                        both_metadata = int(bool(prev_ip and prev_asn and ip_match and asn_match))
                        score = (
                            both_metadata,
                            int(ip_match) + int(asn_match),
                            int(exact_original_delta),
                            int(type_match),
                            -abs(original_delta - expected_delta),
                            idx_a,
                        )
                        if best_anchor is None or score > best_anchor[0]:
                            best_anchor = (score, ev_a)
                    matched_a = best_anchor[1] if best_anchor else None
                    if matched_a is None:
                        errors.append(f"{phase_id}/{sp_id}: could not locate anchor event for {_get_event_id(ev_b)}")
                    else:
                        actual_delta = int(
                            (self.guard._parse_ts(ev_b["timestamp"]) - self.guard._parse_ts(matched_a["timestamp"])).total_seconds()
                        )
                        ok = actual_delta == expected_delta
                        delta_checks.append({
                            "phase_id": phase_id,
                            "subphase_id": sp_id,
                            "from_event": _get_event_id(matched_a),
                            "to_event": _get_event_id(ev_b),
                            "expected_delta_seconds": expected_delta,
                            "actual_delta_seconds": actual_delta,
                            "status": "PASS" if ok else "FAIL",
                        })
                        if not ok:
                            errors.append(
                                f"{phase_id}/{sp_id}: {_get_event_id(matched_a)} -> {_get_event_id(ev_b)} "
                                f"delta={actual_delta}s (expected {expected_delta}s)"
                            )

        return {
            "status": "PASS" if not errors else "FAIL",
            "total_events": total_events,
            "subphases_checked": len(subphase_ranges),
            "subphase_ranges": subphase_ranges,
            "delta_checks": delta_checks,
            "errors": errors,
        }

    def export_aligned_logs_dir(self, subphases_root: Path, output_dir: Path) -> dict[str, Any]:
        """
        Materializes timeline-aligned copies of all source JSON logs so integrations
        reading source files directly get the exact same monotonic, non-overlapping
        timeline as the simulator stream (while preserving `original_timestamp` and
        exact `delta_seconds`).

        Writes under `output_dir`:
          - phases/PHASE-01/01-INITIAL_ACCESS.json .. phases/PHASE-05/04-EXFILTRATION.json (20 files)
          - phases/SOC-IDS-001-PHASE-01.json .. phases/SOC-IDS-001-PHASE-05.json (5 consolidated files)
          - SOC-IDS-001.json (unified 500-event file)
        """
        out_phases_root = output_dir / "phases"
        out_phases_root.mkdir(parents=True, exist_ok=True)

        unified_phases: list[dict[str, Any]] = []
        files_written: list[str] = []
        total_events = 0

        for phase_id in PHASE_ORDER:
            phase_events: list[dict[str, Any]] = []
            for sp_meta in self.guard.subphases[phase_id]:
                sp_id = sp_meta["subphase_id"]
                src_file = subphases_root / sp_meta["file"]
                dst_file = out_phases_root / sp_meta["file"]
                dst_file.parent.mkdir(parents=True, exist_ok=True)

                if not src_file.exists():
                    if int(sp_meta.get("expected_event_count", 0)) == 0:
                        empty_payload = {
                            "scenario_id": self.guard.scenario_id,
                            "phase_id": phase_id,
                            "subphase_id": sp_id,
                            "event_count": 0,
                            "timeline_aligned": True,
                            "events": [],
                        }
                        dst_file.write_text(json.dumps(empty_payload, indent=2), encoding="utf-8")
                        files_written.append(str(dst_file.relative_to(output_dir)))
                    continue

                parsed = json.loads(src_file.read_text(encoding="utf-8-sig"))
                raw_events = _extract_events_from_json(parsed)
                aligned_events = (
                    self.guard.align_subphase_events_timeline(phase_id, sp_id, raw_events)
                    if raw_events
                    else []
                )
                phase_events.extend(aligned_events)
                total_events += len(aligned_events)

                if isinstance(parsed, dict):
                    out_payload = dict(parsed)
                    if "events" in out_payload or "logs" not in out_payload:
                        out_payload["events"] = aligned_events
                    else:
                        out_payload["logs"] = aligned_events
                    out_payload["event_count"] = len(aligned_events)
                    out_payload["timeline_aligned"] = True
                else:
                    out_payload = aligned_events

                dst_file.write_text(json.dumps(out_payload, indent=2), encoding="utf-8")
                files_written.append(str(dst_file.relative_to(output_dir)))

            # Write consolidated phase file
            consolidated_path = out_phases_root / f"{self.guard.scenario_id}-{phase_id}.json"
            consolidated_payload = {
                "scenario_id": self.guard.scenario_id,
                "phase_id": phase_id,
                "stage": self.guard.phases[phase_id]["stage"],
                "event_count": len(phase_events),
                "timeline_aligned": True,
                "events": phase_events,
            }
            consolidated_path.write_text(json.dumps(consolidated_payload, indent=2), encoding="utf-8")
            files_written.append(str(consolidated_path.relative_to(output_dir)))

            unified_phases.append({
                "phase_id": phase_id,
                "stage": self.guard.phases[phase_id]["stage"],
                "event_count": len(phase_events),
                "events": phase_events,
            })

        unified_path = output_dir / f"{self.guard.scenario_id}.json"
        unified_payload = {
            "scenario_id": self.guard.scenario_id,
            "simulator_version": SIMULATOR_VERSION,
            "timeline_aligned": True,
            "total_events": total_events,
            "phases": unified_phases,
        }
        unified_path.write_text(json.dumps(unified_payload, indent=2), encoding="utf-8")
        files_written.append(str(unified_path.relative_to(output_dir)))

        verification = self.verify_aligned_timeline_dir(out_phases_root)
        return {
            "status": verification["status"],
            "output_dir": str(output_dir),
            "total_events": total_events,
            "files_written_count": len(files_written),
            "verification": verification,
        }

    def _mock_subphase_events(self, phase_id: str, subphase_id: str) -> list[dict[str, Any]]:
        """Realistic Hybrid Attack Chains (v2.0) sample events for offline demo & self-test."""
        samples: dict[tuple[str, str], list[dict[str, Any]]] = {
            ("PHASE-01", "INITIAL_ACCESS"): [
                {
                    "event_id": "EVT-1175",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-01",
                    "subphase_id": "INITIAL_ACCESS",
                    "timestamp": "2026-11-20T09:14:02Z",
                    "hostname": "WS-014",
                    "username": "a.sharma",
                    "source_ip": "103.21.44.10",
                    "destination_ip": "10.20.1.10",
                    "event_type": "authentication",
                    "message": "IdP SignInLog: User a.sharma signed in from 103.21.44.10 (AS9498, Bengaluru, IN) SessionID=sess_98f2a",
                },
                {
                    "event_id": "EVT-1192",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-01",
                    "subphase_id": "INITIAL_ACCESS",
                    "timestamp": "2026-11-20T09:16:45Z",
                    "hostname": "WS-014",
                    "username": "a.sharma",
                    "source_ip": "185.220.101.8",
                    "destination_ip": "10.20.1.10",
                    "event_type": "authentication",
                    "message": "IdP SignInLog: User a.sharma signed in from 185.220.101.8 (AS205100, Frankfurt, DE) delta=163s distance=7420km SessionID=sess_98f2a",
                },
            ],
            ("PHASE-01", "RECON"): [
                {
                    "event_id": "EVT-1194",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-01",
                    "subphase_id": "RECON",
                    "timestamp": "2026-11-20T09:17:28Z",
                    "hostname": "WS-014",
                    "username": "a.sharma",
                    "source_ip": "185.220.101.8",
                    "destination_ip": "10.20.1.10",
                    "event_type": "web_access",
                    "message": "Proxy GET /v1.0/me/messages?$top=50 status=200 user=a.sharma ip=185.220.101.8 asn=AS205100 SessionID=sess_98f2a",
                }
            ],
            ("PHASE-01", "EXECUTION"): [
                {
                    "event_id": "EVT-1197",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-01",
                    "subphase_id": "EXECUTION",
                    "timestamp": "2026-11-20T09:18:03Z",
                    "hostname": "WS-014",
                    "username": "a.sharma",
                    "source_ip": "185.220.101.8",
                    "destination_ip": "10.20.1.10",
                    "event_type": "api_access",
                    "message": "OAuth AuditLog: Action=MailboxRuleCreated -> ForwardAll target=external-archive@maildrop.example.org user=a.sharma SessionID=sess_98f2a",
                }
            ],
            ("PHASE-02", "INITIAL_ACCESS"): [
                {
                    "event_id": "EVT-2118",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-02",
                    "subphase_id": "INITIAL_ACCESS",
                    "timestamp": "2026-11-20T09:28:05Z",
                    "hostname": "WEB-DMZ-01",
                    "username": "a.sharma",
                    "source_ip": "185.220.101.8",
                    "destination_ip": "10.20.0.15",
                    "event_type": "web_access",
                    "message": "Edge HTTP POST /api/upload status=200 file=sync_check.sh from 185.220.101.8 (AS205100) SessionID=sess_98f2a",
                }
            ],
            ("PHASE-02", "RECON"): [
                {
                    "event_id": "EVT-2131",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-02",
                    "subphase_id": "RECON",
                    "timestamp": "2026-11-20T09:29:14Z",
                    "hostname": "WEB-DMZ-01",
                    "username": "svc_web",
                    "source_ip": "10.20.0.15",
                    "destination_ip": "10.20.4.10",
                    "event_type": "network_connection",
                    "message": "Zeek NetFlow: DMZ 10.20.0.15:51103 -> 10.20.4.10:22 (subnet 10.20.4.0/24) state=SYNACK",
                }
            ],
            ("PHASE-02", "EXECUTION"): [
                {
                    "event_id": "EVT-2120",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-02",
                    "subphase_id": "EXECUTION",
                    "timestamp": "2026-11-20T09:28:15Z",
                    "hostname": "WEB-DMZ-01",
                    "username": "svc_web",
                    "source_ip": "10.20.0.15",
                    "destination_ip": "10.20.4.10",
                    "event_type": "process_creation",
                    "process_name": "sh",
                    "parent_process_name": "nginx",
                    "message": "Process /bin/sh (PID 4210) spawned by nginx (PID 1420) on WEB-DMZ-01: /bin/sh -c /var/www/uploads/sync_check.sh",
                }
            ],
            ("PHASE-03", "INITIAL_ACCESS"): [
                {
                    "event_id": "EVT-3147",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-03",
                    "subphase_id": "INITIAL_ACCESS",
                    "timestamp": "2026-11-20T09:57:12Z",
                    "hostname": "DB-SRV-01",
                    "username": "db_admin",
                    "source_ip": "10.20.4.10",
                    "destination_ip": "10.20.4.20",
                    "event_type": "authentication",
                    "message": "PostgreSQL authorized user=db_admin db=finance_db from 10.20.4.10:44820 SessionID=sess_98f2a",
                }
            ],
            ("PHASE-03", "RECON"): [
                {
                    "event_id": "EVT-3127",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-03",
                    "subphase_id": "RECON",
                    "timestamp": "2026-11-20T09:54:48Z",
                    "hostname": "SRV-APP-04",
                    "username": "svc_web",
                    "source_ip": "10.20.4.10",
                    "event_type": "process_creation",
                    "process_name": "ls",
                    "message": "Process ls (PID 5140) listed hidden dir /var/lib/.bk_cache on SRV-APP-04",
                }
            ],
            ("PHASE-03", "EXECUTION"): [
                {
                    "event_id": "EVT-3130",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-03",
                    "subphase_id": "EXECUTION",
                    "timestamp": "2026-11-20T09:55:15Z",
                    "hostname": "SRV-APP-04",
                    "username": "svc_web",
                    "source_ip": "10.20.4.10",
                    "event_type": "process_creation",
                    "process_name": "pwsh",
                    "message": "[Log EID 4104] ScriptBlock: $cfg='/evidence/backup_helper.conf'; staged secret in /var/lib/.bk_cache/stage_env.tmp",
                }
            ],
            ("PHASE-04", "INITIAL_ACCESS"): [
                {
                    "event_id": "EVT-4172",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-04",
                    "subphase_id": "INITIAL_ACCESS",
                    "timestamp": "2026-11-20T10:27:18Z",
                    "hostname": "SRV-APP-04",
                    "username": "d.kumar",
                    "source_ip": "10.20.1.77",
                    "destination_ip": "10.20.4.10",
                    "event_type": "authentication",
                    "message": "Accepted SSO/session login for d.kumar from 10.20.1.77 (AS9498)",
                }
            ],
            ("PHASE-04", "RECON"): [
                {
                    "event_id": "EVT-4117",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-04",
                    "subphase_id": "RECON",
                    "timestamp": "2026-11-20T10:19:02Z",
                    "hostname": "SRV-APP-04",
                    "username": "svc_web",
                    "source_ip": "10.20.4.10",
                    "destination_ip": "10.20.1.1",
                    "event_type": "dns_query",
                    "message": "DNS TXT query 305e32f2f8f6bd9aefdb68128c80b035.sync-meta.example.net rcode=NOERROR ref=/evidence/sync_decoder.py",
                }
            ],
            ("PHASE-04", "EXECUTION"): [
                {
                    "event_id": "EVT-4123",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-04",
                    "subphase_id": "EXECUTION",
                    "timestamp": "2026-11-20T10:19:45Z",
                    "hostname": "SRV-APP-04",
                    "username": "svc_web",
                    "source_ip": "10.20.4.10",
                    "destination_ip": "203.0.113.80",
                    "event_type": "web_access",
                    "message": "Proxy POST https://s3-cdn-sync.example.net/v1/checkin status=200 ref=/evidence/sync_decoder.py SessionID=sess_98f2a",
                }
            ],
            ("PHASE-05", "RECON"): [
                {
                    "event_id": "EVT-5116",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-05",
                    "subphase_id": "RECON",
                    "timestamp": "2026-11-20T10:42:05Z",
                    "hostname": "SRV-APP-04",
                    "username": "svc_web",
                    "source_ip": "10.20.4.10",
                    "event_type": "process_creation",
                    "process_name": "ls",
                    "message": "Process ls (PID 7102) checked /var/lib/.bk_cache/finance_backup_q4.tar.gz user=svc_web SessionID=sess_98f2a",
                }
            ],
            ("PHASE-05", "INITIAL_ACCESS"): [
                {
                    "event_id": "EVT-5104",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-05",
                    "subphase_id": "INITIAL_ACCESS",
                    "timestamp": "2026-11-20T10:40:22Z",
                    "hostname": "SRV-APP-04",
                    "username": "svc_monitor",
                    "source_ip": "10.20.1.33",
                    "destination_ip": "10.20.4.10",
                    "event_type": "authentication",
                    "message": "Accepted SSO/session login for svc_monitor from 10.20.1.33 (AS9498)",
                }
            ],
            ("PHASE-05", "EXECUTION"): [
                {
                    "event_id": "EVT-5131",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-05",
                    "subphase_id": "EXECUTION",
                    "timestamp": "2026-11-20T10:44:10Z",
                    "hostname": "DB-SRV-01",
                    "username": "db_admin",
                    "source_ip": "10.20.4.20",
                    "event_type": "process_creation",
                    "process_name": "systemctl",
                    "message": "Service stopped: sudo systemctl stop backup-agent.service on DB-SRV-01",
                }
            ],
            ("PHASE-05", "EXFILTRATION"): [
                {
                    "event_id": "EVT-5121",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-05",
                    "subphase_id": "EXFILTRATION",
                    "timestamp": "2026-11-20T10:42:30Z",
                    "hostname": "SRV-APP-04",
                    "username": "svc_web",
                    "source_ip": "10.20.4.10",
                    "destination_ip": "203.0.113.80",
                    "event_type": "network_connection",
                    "message": "Bulk outbound TCP transfer 10.20.4.10:54900 -> 203.0.113.80:443 bytes_sent=524288000 dest=s3-cdn-sync.example.net SessionID=sess_98f2a",
                }
            ],
        }
        return samples.get((phase_id, subphase_id), [])

    def _mock_phase_events(self, phase_id: str) -> list[dict[str, Any]]:
        events: list[dict[str, Any]] = []
        for sp_id in self.guard.get_subphase_order(phase_id):
            events.extend(self._mock_subphase_events(phase_id, sp_id))
        return events


def run_demo(delay_seconds: float = 0.0, include_noise: bool = False) -> None:
    sim = SOCAISimulator(include_noise=include_noise)
    for phase_id in PHASE_ORDER:
        print(f"\n=== {phase_id}: {sim.guard.phases[phase_id]['stage']} ===")
        for sp_meta in sim.guard.get_active_subphases(phase_id):
            sp_id = sp_meta["subphase_id"]
            sp_title = sp_meta["subphase_title"]
            print(f"  [ATTACKER BAR -> {sp_title}] (dataset expected: {sp_meta['expected_event_count']} events)")
            for frame in sim.stream_subphase(phase_id, sp_id, delay_seconds=delay_seconds):
                ev = frame["emitted_event"]
                tag = "NOISE" if ev.get("is_benign_noise") else (ev.get("mitre_attack", {}).get("technique_id") or "ALERT")
                print(
                    f"    + [{tag}] {ev['event_id']} | {ev['timestamp']} | {ev['hostname']} "
                    f"| {ev['message']} (scroll history: {frame['total_visible_logs']} logs)"
                )
        sim.confirm_phase(phase_id)
    print(f"\nMetrics: {json.dumps(sim.get_metrics())}")


def run_self_test() -> None:
    """Verifies phase locks, 0-event skipping, leak blocking, self-healing retries, MITRE tags, noise, and idempotency."""
    sim = SOCAISimulator()

    # 1. Phase gate check
    try:
        sim.generate_subphase("PHASE-02", "INITIAL_ACCESS")
        raise AssertionError("PHASE-02 should have been locked!")
    except PermissionError as exc:
        print(f"[PASS] Phase gate blocked early execution: {exc}")

    # 2. Zero-event sub-phase check (P1-P4 Exfiltration = 0; P5 has all 4 active including INITIAL_ACCESS=18)
    for p in ("PHASE-01", "PHASE-02", "PHASE-03", "PHASE-04"):
        assert "EXFILTRATION" not in sim.guard.get_subphase_order(p)
    assert sim.guard.get_subphase_order("PHASE-05") == ["RECON", "INITIAL_ACCESS", "EXECUTION", "EXFILTRATION"]
    skip_res = sim.generate_subphase("PHASE-01", "EXFILTRATION")
    assert skip_res["skipped_empty_subphase"] is True and len(skip_res["new_logs"]) == 0
    print("[PASS] Active sub-phase structure verified (P1-P4 skip Exfiltration; P5 runs RECON->INITIAL_ACCESS->EXECUTION->EXFILTRATION).")

    # 3. Cross-phase leak check (Phase 2/3 artifacts leaked into Phase 1)
    leaked_sample = [
        {
            "event_id": "EVT-1199",
            "scenario_id": SCENARIO_ID,
            "phase_id": "PHASE-01",
            "subphase_id": "RECON",
            "timestamp": "2026-11-20T09:12:00Z",
            "hostname": "WEB-DMZ-01",
            "event_type": "web_access",
            "message": "POST /api/upload sync_check.sh with backup_helper.conf",
        }
    ]
    leak_res = sim.generate_subphase("PHASE-01", "RECON", raw_events_override=leaked_sample)
    assert len(leak_res["new_logs"]) == 0 and len(leak_res["rejected"]) == 1
    print(f"[PASS] Cross-phase leak rejected: {leak_res['rejected'][0]['reasons']}")

    # 4. Self-healing LLM retry check (1st response leaks WEB-DMZ-01; 2nd self-corrects)
    call_counter = {"n": 0}

    def flaky_llm(prompt: str) -> str:
        call_counter["n"] += 1
        if call_counter["n"] == 1:
            return json.dumps({
                "scenario_id": SCENARIO_ID,
                "phase_id": "PHASE-01",
                "events": leaked_sample,
            })
        assert "CORRECTION REQUIRED" in prompt
        return json.dumps({
            "scenario_id": SCENARIO_ID,
            "phase_id": "PHASE-01",
            "events": [
                {
                    "event_id": "EVT-1191",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-01",
                    "subphase_id": "RECON",
                    "timestamp": "2026-11-20T09:17:20Z",
                    "hostname": "WS-014",
                    "username": "a.sharma",
                    "source_ip": "185.220.101.8",
                    "destination_ip": "10.20.1.10",
                    "event_type": "api_access",
                    "message": "OAuth AuditLog: Directory lookup user=a.sharma SessionID=sess_98f2a",
                }
            ],
        })

    retry_sim = SOCAISimulator(llm_callable=flaky_llm, max_retries=2)
    heal_res = retry_sim.generate_subphase("PHASE-01", "RECON")
    assert heal_res["retries_used"] == 1 and len(heal_res["new_logs"]) == 1
    assert heal_res["new_logs"][0]["mitre_attack"]["technique_id"] == "T1087.004"
    print("[PASS] Self-healing LLM retry & MITRE ATT&CK enrichment verified.")

    # 5. Active sub-phase streaming + MITRE tags + benign noise + scroll persistence across all 5 phases (16 active sub-phases)
    noise_sim = SOCAISimulator(include_noise=True)
    prev_total = 0
    for phase_id in PHASE_ORDER:
        active_order = noise_sim.guard.get_subphase_order(phase_id)
        for sp_id in active_order:
            frames = list(noise_sim.stream_subphase(phase_id, sp_id))
            assert len(noise_sim.get_visible_logs()) == prev_total + len(frames)
            prev_total = len(noise_sim.get_visible_logs())
        print(
            f"[PASS] {phase_id} ({' -> '.join(active_order)}) | cumulative scroll logs (with noise): {prev_total}"
        )
        noise_sim.confirm_phase(phase_id)

    assert noise_sim.get_metrics()["benign_noise_logs"] == 16
    print("[PASS] Benign SOC background noise injection & metrics verified (16 active sub-phases).")

    # 6. Idempotency check
    before_logs = len(noise_sim.get_visible_logs())
    before_subphases = len(noise_sim.completed_subphases)
    dup_res = noise_sim.generate_subphase("PHASE-01", "RECON")
    dup_stream = list(noise_sim.stream_subphase("PHASE-01", "RECON"))
    assert dup_res["already_simulated"] is True
    assert len(dup_res["new_logs"]) == 0 and len(dup_stream) == 0
    assert len(noise_sim.get_visible_logs()) == before_logs
    assert len(noise_sim.completed_subphases) == before_subphases
    all_ids = [_get_event_id(ev) for ev in noise_sim.get_visible_logs()]
    assert len(all_ids) == len(set(all_ids)), "Duplicate event_id found in cumulative_logs!"
    print("[PASS] Duplicate sub-phase & duplicate log protection verified.")

    # 7. Zero-disk-write regression test (no temp dirs -> safe under WinError 5 / read-only sandboxes):
    class _InMemorySubphasePath:
        def __init__(self, files: dict[str, str], rel: str = "") -> None:
            self._files = files
            self._rel = rel.strip("/")

        def __truediv__(self, other: str) -> "_InMemorySubphasePath":
            joined = f"{self._rel}/{other}".strip("/") if self._rel else other.strip("/")
            return _InMemorySubphasePath(self._files, joined)

        def exists(self) -> bool:
            return self._rel in self._files

        def read_text(self, encoding: str = "utf-8") -> str:
            return self._files[self._rel]

    bad_files = {
        "PHASE-01/04-EXFILTRATION.json": json.dumps({
            "phase_id": "PHASE-01",
            "subphase_id": "EXFILTRATION",
            "events": [
                {
                    "event_id": "EVT-1199",
                    "scenario_id": SCENARIO_ID,
                    "phase_id": "PHASE-01",
                    "subphase_id": "EXFILTRATION",
                    "timestamp": "2026-11-20T09:18:10Z",
                    "hostname": "WS-014",
                    "username": "a.sharma",
                    "source_ip": "185.220.101.8",
                    "event_type": "api_access",
                    "message": "Unexpected event in expected-empty subphase",
                }
            ],
        })
    }
    empty_sim = SOCAISimulator()
    rep_bad = empty_sim.validate_subphases_dir(_InMemorySubphasePath(bad_files))  # type: ignore[arg-type]
    exfil_entry = [x for x in rep_bad["phases"]["PHASE-01"] if x["subphase_id"] == "EXFILTRATION"][0]
    assert exfil_entry["status"] == "FAIL" and exfil_entry["rejected_count"] == 1, f"Expected FAIL, got {exfil_entry}"

    ok_files = {"PHASE-01/04-EXFILTRATION.json": json.dumps({"events": []})}
    empty_sim2 = SOCAISimulator()
    rep_ok = empty_sim2.validate_subphases_dir(_InMemorySubphasePath(ok_files))  # type: ignore[arg-type]
    exfil_ok = [x for x in rep_ok["phases"]["PHASE-01"] if x["subphase_id"] == "EXFILTRATION"][0]
    assert exfil_ok["status"] == "PASS" and exfil_ok["valid_count"] == 0 and exfil_ok["rejected_count"] == 0
    print("[PASS] Empty-subphase validator rejects non-empty 0-event files and passes empty files (in-memory, zero disk writes).")

    # 8. Full 17-event PHASE-01 INITIAL_ACCESS regression test (with intermediate same-session decoy EVT-1182)
    #    Verifies previous_ip / previous_asn anchoring preserves EXACT 163s between EVT-1175 and EVT-1192 (never 172s!)
    tl_sim = SOCAISimulator(align_subphase_timeline=True)
    p1_ia_17: list[dict[str, Any]] = []
    base_ia = PhaseSimulatorGuard._parse_ts("2026-11-20T09:01:50Z")
    for idx_i in range(1, 14):
        p1_ia_17.append({
            "event_id": f"EVT-11{idx_i:02d}",
            "scenario_id": SCENARIO_ID,
            "phase_id": "PHASE-01",
            "subphase_id": "INITIAL_ACCESS",
            "timestamp": PhaseSimulatorGuard._fmt_ts(base_ia + timedelta(seconds=(idx_i - 1) * 55)),
            "hostname": "WS-011",
            "username": "d.kumar",
            "source_ip": "10.20.1.11",
            "event_type": "authentication",
            "message": f"Benign corporate SSO sign-in #{idx_i}",
        })
    p1_ia_17.extend([
        {
            "event_id": "EVT-1175",
            "scenario_id": SCENARIO_ID,
            "phase_id": "PHASE-01",
            "subphase_id": "INITIAL_ACCESS",
            "timestamp": "2026-11-20T09:14:02Z",
            "hostname": "WS-014",
            "username": "a.sharma",
            "source_ip": "103.21.44.10",
            "event_type": "authentication",
            "data": {"log_source": "idp_signin", "session_id": "sess_98f2a", "asn": "AS9498"},
            "message": "IdP SignInLog Bengaluru (AS9498) SessionID=sess_98f2a",
        },
        {
            # Intermediate event with the SAME SessionID=sess_98f2a that previously stole the anchor!
            "event_id": "EVT-1182",
            "scenario_id": SCENARIO_ID,
            "phase_id": "PHASE-01",
            "subphase_id": "INITIAL_ACCESS",
            "timestamp": "2026-11-20T09:14:58Z",
            "hostname": "WS-014",
            "username": "a.sharma",
            "source_ip": "185.220.101.8",
            "event_type": "web_access",
            "data": {"session_id": "sess_98f2a", "asn": "AS205100"},
            "message": "Phishing /auth/callback captured SessionID=sess_98f2a from 185.220.101.8 (AS205100)",
        },
        {
            "event_id": "EVT-1192",
            "scenario_id": SCENARIO_ID,
            "phase_id": "PHASE-01",
            "subphase_id": "INITIAL_ACCESS",
            "timestamp": "2026-11-20T09:16:45Z",
            "hostname": "WS-014",
            "username": "a.sharma",
            "source_ip": "185.220.101.8",
            "event_type": "authentication",
            "data": {
                "log_source": "idp_signin",
                "session_id": "sess_98f2a",
                "asn": "AS205100",
                "previous_ip": "103.21.44.10",
                "previous_asn": "AS9498",
                "delta_seconds": 163,
            },
            "message": "IdP SignInLog Frankfurt (AS205100) delta=163s SessionID=sess_98f2a",
        },
        {
            "event_id": "EVT-1195",
            "scenario_id": SCENARIO_ID,
            "phase_id": "PHASE-01",
            "subphase_id": "INITIAL_ACCESS",
            "timestamp": "2026-11-20T09:17:10Z",
            "hostname": "WS-012",
            "username": "j.chen",
            "source_ip": "10.20.1.12",
            "event_type": "authentication",
            "message": "Routine SSO refresh",
        },
    ])
    assert len(p1_ia_17) == 17

    p1_recon_raw = [
        {"event_id": "EVT-1150", "scenario_id": SCENARIO_ID, "phase_id": "PHASE-01", "subphase_id": "RECON", "timestamp": "2026-11-20T09:00:11Z", "hostname": "WS-018", "username": "m.patel", "source_ip": "10.20.1.18", "event_type": "dns_query", "message": "Benign DNS query at 09:00:11"},
        {"event_id": "EVT-1194", "scenario_id": SCENARIO_ID, "phase_id": "PHASE-01", "subphase_id": "RECON", "timestamp": "2026-11-20T09:17:28Z", "hostname": "WS-014", "username": "a.sharma", "source_ip": "185.220.101.8", "event_type": "web_access", "message": "Proxy GET /v1.0/me/messages"},
    ]
    p1_exec_raw = [
        {"event_id": "EVT-1197", "scenario_id": SCENARIO_ID, "phase_id": "PHASE-01", "subphase_id": "EXECUTION", "timestamp": "2026-11-20T09:18:03Z", "hostname": "WS-014", "username": "a.sharma", "source_ip": "185.220.101.8", "event_type": "api_access", "message": "OAuth AuditLog MailboxRuleCreated"},
    ]
    r_ia = tl_sim.generate_subphase("PHASE-01", "INITIAL_ACCESS", raw_events_override=p1_ia_17)
    r_rc = tl_sim.generate_subphase("PHASE-01", "RECON", raw_events_override=p1_recon_raw)
    r_ex = tl_sim.generate_subphase("PHASE-01", "EXECUTION", raw_events_override=p1_exec_raw)

    by_id = {e["event_id"]: e for e in tl_sim.get_visible_logs()}
    d_sec = int((PhaseSimulatorGuard._parse_ts(by_id["EVT-1192"]["timestamp"]) - PhaseSimulatorGuard._parse_ts(by_id["EVT-1175"]["timestamp"])).total_seconds())
    assert d_sec == 163, f"Expected exact 163s travel delta between EVT-1175 and EVT-1192, got {d_sec}s"
    assert by_id["EVT-1175"]["original_timestamp"] == "2026-11-20T09:14:02Z"
    assert PhaseSimulatorGuard._parse_ts(by_id["EVT-1175"]["timestamp"]) < PhaseSimulatorGuard._parse_ts(by_id["EVT-1182"]["timestamp"]) < PhaseSimulatorGuard._parse_ts(by_id["EVT-1192"]["timestamp"])
    assert PhaseSimulatorGuard._parse_ts(r_ia["new_logs"][-1]["timestamp"]) < PhaseSimulatorGuard._parse_ts(r_rc["new_logs"][0]["timestamp"])
    assert PhaseSimulatorGuard._parse_ts(r_rc["new_logs"][-1]["timestamp"]) < PhaseSimulatorGuard._parse_ts(r_ex["new_logs"][0]["timestamp"])

    all_ts = [PhaseSimulatorGuard._parse_ts(e["timestamp"]) for e in noise_sim.get_visible_logs()]
    for i in range(1, len(all_ts)):
        assert all_ts[i] >= all_ts[i - 1], f"Timestamp went backward at index {i}: {all_ts[i-1]} -> {all_ts[i]}"
    print("[PASS] Monotonic 17-event subphase timeline verified (previous_ip/previous_asn anchor preserves exact 163s EVT-1175->EVT-1192 delta despite intermediate same-session event).")

    runtime_event = {"event_id": "RUNTIME-CLOCK-001", "timestamp": "2026-11-20T09:00:00Z"}
    runtime_before = datetime.now(INDIA_TIMEZONE)
    SOCAISimulator.stamp_runtime_timestamp(runtime_event)
    runtime_after = datetime.now(INDIA_TIMEZONE)
    runtime_ts = datetime.fromisoformat(runtime_event["timestamp"])
    assert runtime_event["original_timestamp"] == "2026-11-20T09:00:00Z"
    assert runtime_ts.utcoffset() == timedelta(hours=5, minutes=30)
    assert runtime_before - timedelta(milliseconds=1) <= runtime_ts <= runtime_after
    runtime_stream_sim = SOCAISimulator()
    stream_before = datetime.now(INDIA_TIMEZONE)
    runtime_frame = next(runtime_stream_sim.stream_subphase(
        "PHASE-01", "INITIAL_ACCESS", raw_events_override=[p1_ia_17[0]]
    ))
    stream_after = datetime.now(INDIA_TIMEZONE)
    emitted = runtime_frame["emitted_event"]
    emitted_ts = datetime.fromisoformat(emitted["timestamp"])
    assert emitted["original_timestamp"] == p1_ia_17[0]["timestamp"]
    assert emitted_ts.utcoffset() == timedelta(hours=5, minutes=30)
    assert stream_before - timedelta(milliseconds=1) <= emitted_ts <= stream_after
    assert runtime_stream_sim.get_visible_logs()[0]["timestamp"] == emitted["timestamp"]
    print("[PASS] Streamed events use current Asia/Kolkata time and preserve original_timestamp.")

    # 9. Automatic real-file timeline regression check whenever SOC_ARENA_PHASES_DIR or local phases/ is present
    real_phases_candidates = [
        Path(os.environ["SOC_ARENA_PHASES_DIR"]) if os.environ.get("SOC_ARENA_PHASES_DIR") else None,
        Path("simulation/scenarios/SOC-IDS-001/phases"),
        Path("scenarios/SOC-IDS-001/phases"),
        Path(__file__).resolve().parent / "scenarios" / "SOC-IDS-001" / "phases",
    ]
    real_phases_dir = next((p for p in real_phases_candidates if p and (p / "PHASE-01" / "01-INITIAL_ACCESS.json").is_file()), None)
    if real_phases_dir is not None:
        real_check = SOCAISimulator().verify_aligned_timeline_dir(real_phases_dir)
        assert real_check["status"] == "PASS", f"Real subphase timeline check failed: {real_check['errors']}"
        print(f"[PASS] Real subphase folder verified ({real_phases_dir}): {real_check['total_events']} events, delta_checks={real_check['delta_checks']}")

    print("ALL SELF-TESTS PASSED.")


def main() -> None:
    parser = argparse.ArgumentParser(description="SOC AI Simulation Engine v2.7 (Hybrid Attack Chains)")
    parser.add_argument("--validate-dir", type=Path, default=None)
    parser.add_argument("--validate-subphases-dir", type=Path, default=None)
    parser.add_argument("--verify-timeline-dir", type=Path, default=None, help="Verify monotonic subphase alignment & exact delta_seconds against real phases/ dir.")
    parser.add_argument("--export-aligned-dir", type=Path, default=None, help="Read source phases/ dir and write aligned subphase, phase, and unified JSON logs to --output-dir.")
    parser.add_argument("--output-dir", type=Path, default=None, help="Output directory for --export-aligned-dir.")
    parser.add_argument("--simulate-subphases-dir", type=Path, default=None)
    parser.add_argument("--config", type=Path, default=None, help="Optional external JSON scenario manifest.")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--noise", action="store_true", help="Inject realistic benign SOC noise events.")
    parser.add_argument("--no-align-timeline", action="store_true", help="Emit raw overlapping timestamps instead of monotonic subphase slots.")
    parser.add_argument("--delay", type=float, default=0.0)
    parser.add_argument("--sync-from-project", action="store_true")
    args = parser.parse_args()

    guard = (
        PhaseSimulatorGuard.from_config_file(args.config)
        if args.config
        else PhaseSimulatorGuard()
    )

    if args.demo:
        run_demo(delay_seconds=args.delay, include_noise=args.noise)
    elif args.verify_timeline_dir:
        sim = SOCAISimulator(guard=guard, include_noise=False, align_subphase_timeline=True)
        report = sim.verify_aligned_timeline_dir(args.verify_timeline_dir)
        print(json.dumps(report, indent=2))
        raise SystemExit(0 if report["status"] == "PASS" else 1)
    elif args.export_aligned_dir:
        out_dir = args.output_dir or (args.export_aligned_dir.parent / "aligned_logs")
        sim = SOCAISimulator(guard=guard, include_noise=False, align_subphase_timeline=True)
        report = sim.export_aligned_logs_dir(args.export_aligned_dir, out_dir)
        print(json.dumps(report, indent=2))
        raise SystemExit(0 if report["status"] == "PASS" else 1)
    elif args.simulate_subphases_dir:
        sim = SOCAISimulator(guard=guard, include_noise=args.noise, align_subphase_timeline=not args.no_align_timeline)
        sim.simulate_subphases_dir(args.simulate_subphases_dir, delay_seconds=args.delay)
    elif args.validate_subphases_dir:
        sim = SOCAISimulator(guard=guard, include_noise=False)
        report = sim.validate_subphases_dir(args.validate_subphases_dir)
        print(json.dumps(report, indent=2))
    elif args.validate_dir:
        g = PhaseSimulatorGuard.from_project_dir(args.validate_dir) if args.sync_from_project else guard
        sim = SOCAISimulator(guard=g, include_noise=False)
        report = sim.validate_project_dir(args.validate_dir)
        print(json.dumps(report, indent=2))
    else:
        run_self_test()


if __name__ == "__main__":
    main()
