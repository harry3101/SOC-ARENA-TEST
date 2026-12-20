"""
ids_phase2_generator.py - Dedicated telemetry exporter for SOC-IDS-001 Phase 2
(Attack Chain 2: Exposed Service-to-Lateral Pivot).

Exports the 100-event Phase 2 dataset (85% benign baseline, 15% attack-chain)
at all active SOC-IDS-001 Phase 2 output paths without modifying questions.json,
evidence_selectors.json, hints.json, legacy_baseline/, or the AI simulator.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .evaluator_normalizer import normalize_events_for_evaluator

SCENARIO_ID = "SOC-IDS-001"
PHASE_ID = "PHASE-02"
SEED = 20261219

SCENARIO_META: Dict[str, Any] = {
    "scenario_id": SCENARIO_ID,
    "title": "Hybrid Attack Chains: Log Triage & Artifact Decryption",
    "description": (
        "5-phase hybrid SOC challenge storyline aligned with "
        "SOC_Arena_Hackathon_Attack_Chains___Developer_Guide.pdf: "
        "(1) Phishing-to-Session Hijack, "
        "(2) Exposed Service-to-Lateral Pivot, "
        "(3) Secret Staging-to-Encoded Payload with /evidence/backup_helper.conf, "
        "(4) Command Tunnel-to-Encrypted Artifact with /evidence/sync_decoder.py keyed from Attack 3, and "
        "(5) Data Exfiltration-to-Service Disruption with service-stop triage and host isolation."
    ),
    "difficulty": "Medium-Hard",
    "version": "2.0",
    "template_type": "hybrid_attack_chains",
}

SCENARIO_CONFIG: Dict[str, Any] = {
    "scenario_id": SCENARIO_ID,
    "phase_id": PHASE_ID,
    "phase_name": "Exposed Service-to-Lateral Pivot",
    "title": "Hybrid Attack Chains: Log Triage & Artifact Decryption",
    "version": "2.0",
    "description": (
        "Phase 2 of the 5-phase Hybrid Attack Chains storyline: edge HTTP POST /api/upload "
        "(HTTP 200) on WEB-DMZ-01 (10.20.0.15) from 185.220.101.8, nginx spawning /bin/sh "
        "reconnaissance, Zeek/NetFlow internal port scan of 10.20.4.0/24, and SSH lateral "
        "hop as svc_web to SRV-APP-04 (10.20.4.10). 100 events (85 benign, 15 chain)."
    ),
    "seed": SEED,
    "start_time": "2026-11-20T09:25:00Z",
    "target_event_count": 100,
    "benign_ratio": 0.85,
    "shared_pivot_keys": {
        "primary_user": "a.sharma",
        "service_user": "svc_web",
        "session_id": "sess_98f2a",
        "external_ip": "185.220.101.8",
        "external_asn": "AS205100",
    },
    "hosts": [
        {
            "hostname": "WS-014",
            "primary_user": "a.sharma",
            "role": "workstation",
            "ip_address": "10.20.1.14",
        },
        {
            "hostname": "WEB-DMZ-01",
            "primary_user": "svc_web",
            "role": "dmz_web_server",
            "ip_address": "10.20.0.15",
        },
        {
            "hostname": "SRV-APP-04",
            "primary_user": "svc_web",
            "role": "internal_app_pivot",
            "ip_address": "10.20.4.10",
        },
        {
            "hostname": "DB-SRV-01",
            "primary_user": "db_admin",
            "role": "database_backup_server",
            "ip_address": "10.20.4.20",
        },
    ],
    "baseline_processes": [
        {"pid": 1, "process_name": "systemd", "host": "WEB-DMZ-01", "description": "Linux service manager"},
        {"pid": 1420, "process_name": "nginx", "host": "WEB-DMZ-01", "description": "DMZ web server worker"},
        {"pid": 1, "process_name": "systemd", "host": "SRV-APP-04", "description": "Linux service manager"},
        {"pid": 1088, "process_name": "sshd", "host": "SRV-APP-04", "description": "OpenSSH daemon"},
    ],
    "evidence_requirements": [
        {
            "id": "edge_http_upload",
            "description": "Edge HTTP POST /api/upload returning status 200 on WEB-DMZ-01",
            "match": {
                "event_type": "web_access",
                "host": "WEB-DMZ-01",
                "method": "POST",
                "uri_path": "/api/upload",
                "http_status": 200,
            },
        },
        {
            "id": "nginx_child_shell",
            "description": "nginx spawning child shell /bin/sh on WEB-DMZ-01",
            "match": {
                "event_type": "process_creation",
                "host": "WEB-DMZ-01",
                "parent_process_name": "nginx",
                "process_name": "sh",
            },
        },
        {
            "id": "internal_port_scan",
            "description": "Zeek/NetFlow internal port scan from DMZ to 10.20.4.0/24",
            "match": {
                "event_type": "network_connection",
                "host": "WEB-DMZ-01",
                "target_subnet": "10.20.4.0/24",
            },
        },
        {
            "id": "ssh_lateral_hop",
            "description": "SSH publickey authentication accepted for svc_web on SRV-APP-04",
            "match": {
                "event_type": "authentication",
                "host": "SRV-APP-04",
                "username": "svc_web",
                "auth_package": "ssh-publickey",
            },
        },
    ],
}

PHASE2_PROMPT = (
    "Trace the HTTP upload on WEB-DMZ-01 through child shell execution, "
    "internal port scan of 10.20.4.0/24, and SSH lateral hop as svc_web to SRV-APP-04."
)
PHASE2_EXIT_GATE = (
    "Lateral hop from WEB-DMZ-01 (10.20.0.15) to SRV-APP-04 (10.20.4.10) "
    "as svc_web verified"
)


def write_phase2_outputs(output_dir: Path, events_raw: List[Dict[str, Any]], seed: int = SEED) -> None:
    """Write all 9 active Phase 2 output files in place from events_raw."""
    output_dir.mkdir(parents=True, exist_ok=True)

    # 1. phase-02-events.jsonl & events.jsonl
    jsonl_text = "\n".join(json.dumps(ev) for ev in events_raw) + "\n"
    (output_dir / "phase-02-events.jsonl").write_text(jsonl_text, encoding="utf-8", newline="\n")
    (output_dir / "events.jsonl").write_text(jsonl_text, encoding="utf-8", newline="\n")

    # 2. phase-02.json replay plan
    t0 = datetime.fromisoformat(events_raw[0]["timestamp"].replace("Z", "+00:00"))
    phase_events = []
    for ev in events_raw:
        t_ev = datetime.fromisoformat(ev["timestamp"].replace("Z", "+00:00"))
        offset_sec = round((t_ev - t0).total_seconds(), 4)
        phase_events.append(
            {
                "offset": offset_sec,
                "event_type": ev["event_type"],
                "event_id": ev["event_id"],
                "severity": ev["severity"],
                "hostname": ev.get("hostname"),
                "username": ev.get("username"),
                "source_ip": ev.get("source_ip"),
                "destination_ip": ev.get("destination_ip"),
                "process_name": ev.get("process_name"),
                "parent_process_name": ev.get("parent_process_name"),
                "parent_process_id": ev.get("parent_process_id"),
                "message": ev["message"],
                "sequence": ev.get("sequence"),
                "data": ev["data"],
            }
        )

    phase_plan = {
        "scenario_id": SCENARIO_ID,
        "phase_id": PHASE_ID,
        "phase_name": "Exposed Service-to-Lateral Pivot",
        "seed": seed,
        "hostname": "WEB-DMZ-01",
        "source_ip": "185.220.101.8",
        "destination_ip": "10.20.4.10",
        "events": phase_events,
    }
    plan_text = json.dumps(phase_plan, indent=2) + "\n"
    (output_dir / "phase-02.json").write_text(plan_text, encoding="utf-8", newline="\n")

    # 3. Normalized evaluator exports
    normalized_events = normalize_events_for_evaluator(events_raw, default_host="WEB-DMZ-01")
    norm_text = json.dumps(normalized_events, indent=2) + "\n"
    (output_dir / "phase-02-evaluator_events.json").write_text(norm_text, encoding="utf-8", newline="\n")
    (output_dir / "evaluator_events.json").write_text(norm_text, encoding="utf-8", newline="\n")

    # 4. Deterministic generation reports
    benign_count = sum(1 for ev in events_raw if ev.get("data", {}).get("traffic_class") == "baseline")
    chain_count = sum(1 for ev in events_raw if ev.get("data", {}).get("traffic_class") == "chain")
    hosts = sorted({ev["hostname"] for ev in events_raw if ev.get("hostname")})
    report = {
        "scenario_id": SCENARIO_ID,
        "phase_id": PHASE_ID,
        "phase_name": "Exposed Service-to-Lateral Pivot",
        "seed": seed,
        "window_start": events_raw[0]["timestamp"],
        "window_end": events_raw[-1]["timestamp"],
        "total_events": len(events_raw),
        "benign_events": benign_count,
        "chain_events": chain_count,
        "hosts": hosts,
        "phase_artifacts": [
            "events.jsonl",
            "phase-02.json",
            "evaluator_events.json",
            "phase-02-investigation.json",
            "SOC-IDS-001-phase-02.json",
        ],
    }
    report_text = json.dumps(report, indent=2) + "\n"
    (output_dir / "phase-02-generation_report.json").write_text(report_text, encoding="utf-8", newline="\n")
    (output_dir / "generation_report.json").write_text(report_text, encoding="utf-8", newline="\n")

    # 5. Integration wrappers
    integration_payload = {
        "scenario_id": SCENARIO_ID,
        "phase_id": PHASE_ID,
        "phase": 2,
        "seed": seed,
        "source_question_prompt": PHASE2_PROMPT,
        "exit_gate": PHASE2_EXIT_GATE,
        "telemetry_dataset_classification": "Defensive Synthetic Telemetry",
        "logs": events_raw,
    }
    integ_text = json.dumps(integration_payload, indent=2) + "\n"
    (output_dir / "SOC-IDS-001-phase-02.json").write_text(integ_text, encoding="utf-8", newline="\n")
    (output_dir / "phase-02-investigation.json").write_text(integ_text, encoding="utf-8", newline="\n")


def generate_ids_phase2(base_dir: Optional[Path] = None) -> int:
    """
    Export SOC-IDS-001 Phase 2 (Attack Chain 2: Exposed Service-to-Lateral Pivot)
    artifacts at their active output paths.
    Leaves questions.json, evidence_selectors.json, and hints.json untouched.
    """
    if base_dir is None:
        base_dir = Path(__file__).resolve().parent.parent.parent

    scenario_dir = base_dir / "scenarios" / SCENARIO_ID
    output_dir = base_dir / "output" / SCENARIO_ID
    scenario_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    print("=== SOC Arena Event Generation Pipeline (Hybrid Attack Chains) ===")
    print(f"Scenario:     {SCENARIO_ID} (Phase 2: Exposed Service-to-Lateral Pivot)")
    print("Target Count: 100 events (85 benign / 15 chain)")
    print("Pivot Path:   185.220.101.8 -> WEB-DMZ-01 (10.20.0.15) -> SRV-APP-04 (10.20.4.10)")

    phase_file = scenario_dir / "phases" / "SOC-IDS-001-PHASE-02.json"
    if not phase_file.exists():
        raise FileNotFoundError(
            f"Missing hybrid Phase 2 source file: {phase_file}. "
            "Run scripts/generate_hybrid_attack_chains.py first."
        )

    p2_data = json.loads(phase_file.read_text(encoding="utf-8"))
    events_raw = p2_data.get("events", [])
    seed = int(p2_data.get("seed", SEED))
    if len(events_raw) != 100:
        raise ValueError(f"Expected 100 hybrid Phase 2 events in {phase_file}, got {len(events_raw)}")

    # Update scenario metadata in place (never modify questions/hints/selectors)
    (scenario_dir / "scenario.json").write_text(json.dumps(SCENARIO_META, indent=2) + "\n", encoding="utf-8", newline="\n")
    (scenario_dir / "scenario_config.json").write_text(json.dumps(SCENARIO_CONFIG, indent=2) + "\n", encoding="utf-8", newline="\n")

    write_phase2_outputs(output_dir, events_raw, seed=seed)

    print(f"[OK] Wrote active Phase 2 output files to {output_dir} ({len(events_raw)} events):")
    for name in (
        "phase-02-events.jsonl",
        "phase-02.json",
        "phase-02-evaluator_events.json",
        "phase-02-generation_report.json",
        "generation_report.json",
        "events.jsonl",
        "evaluator_events.json",
        "SOC-IDS-001-phase-02.json",
        "phase-02-investigation.json",
    ):
        print(f"  - {name}")
    print("Generation completed successfully.\n")
    return 0
