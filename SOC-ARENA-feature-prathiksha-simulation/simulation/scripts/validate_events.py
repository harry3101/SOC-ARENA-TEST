#!/usr/bin/env python3
"""
scripts/validate_events.py - Validates generated synthetic SOC events against:
1. Backend ingestion compatibility (IngestEventRequest envelope & field types).
2. Event-type-specific JSON Schema (config/event_schema.json).
3. Event ID, record ID, sequence, and duplicate detection.
4. Chronological UTC ISO-8601 timestamps.
5. Positive PIDs and valid numeric PPIDs.
6. Scenario host scope & IP formatting consistency.
7. Parent PID / hostname consistency & causal process-creation hierarchy.
8. Windows telemetry rules (for SOC-TEST-001 / Windows logs):
   - Channel & provider verification (Security, Sysmon, TaskScheduler)
   - Authentication source IP ('-' for interactive console logons)
   - Security Event 4698 TaskContent XML against task_scheduler.xsd subset,
     StartBoundary, triggers, repetition, principals, actions, SubjectUserSid
   - Task execution ordering (Event 100/200 before 4688), ActionName/Arguments,
     normalized_task_instance_id, and schtasks /ST parameter consistency
   - Universal Sysmon ProcessGuid correlation across all Event IDs 3 & 11 -> ID 1
9. Network connection correlation.
10. Disallowed analyst conclusion keywords prevention.
11. Scenario-specific evidence requirements AND unique single-match question
    evidence selector validation against scenarios/<ID>/evidence_selectors.json.
"""

import sys
import json
import re
import argparse
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
from typing import Optional, Dict, Any, List
import jsonschema
import yaml
import xmlschema

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from simulation.evaluator_normalizer import (
    normalize_event_for_evaluator,
    normalize_events_for_evaluator,
)

DISALLOWED_KEYWORDS = [
    "suspicious",
    "malicious",
    "attacker",
    "attack",
    "flag",
    "c2",
    "exploit",
    "hack",
    "exfil",
    "boundary override",
    "unauthorized",
    "compromised",
    "risk_score",
    "payload",
    "injection",
    "backdoor",
    "breach",
]

FORBIDDEN_EVENT_TYPE_TERMS = (
    "injection",
    "exfil",
    "attack",
    "exploit",
    "malicious",
    "c2",
    "backdoor",
    "breach",
    "hack",
)

CONTRACT_EVENT_TYPES = {"llm_prompt_injection", "outbound_exfiltration"}

EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"

IPV4_PATTERN = re.compile(
    r"^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$|^(?:-|127\.0\.0\.1)$"
)

PROCESS_EVENT_TYPES = {
    "process_creation",
    "sysmon_process_create",
    "scheduled_process_execution",
}


def load_baseline_processes(settings_path: Path, scenario_cfg: Dict[str, Any]) -> Dict[int, str]:
    """Loads explicitly documented baseline processes from settings.yaml and scenario_config.json."""
    baselines_map: Dict[int, str] = {}
    if settings_path and settings_path.exists():
        try:
            with settings_path.open("r", encoding="utf-8") as f:
                cfg = yaml.safe_load(f) or {}
                for b in cfg.get("baseline_processes", []):
                    baselines_map[int(b["pid"])] = b["process_name"]
        except Exception:
            pass
    if not baselines_map:
        baselines_map = {640: "services.exe", 1080: "userinit.exe"}

    for b in scenario_cfg.get("baseline_processes", []):
        baselines_map[int(b["pid"])] = b["process_name"]
    return baselines_map


def validate_events(
    events_path: Path,
    schema_path: Path,
    settings_path: Optional[Path] = None,
    scenario_config_path: Optional[Path] = None,
) -> bool:
    if settings_path is None:
        settings_path = PROJECT_ROOT / "config" / "settings.yaml"

    scenario_cfg: Dict[str, Any] = {}
    if scenario_config_path is None:
        candidate = PROJECT_ROOT / "scenarios" / "SOC-TEST-001" / "scenario_config.json"
        if candidate.exists():
            scenario_config_path = candidate

    if scenario_config_path and scenario_config_path.exists():
        try:
            with scenario_config_path.open("r", encoding="utf-8") as scf:
                scenario_cfg = json.load(scf)
        except Exception:
            pass

    baseline_processes = load_baseline_processes(settings_path, scenario_cfg)

    print("=== SOC Arena Event Validation Suite ===")
    print(f"Events File:    {events_path}")
    print(f"Schema File:    {schema_path}")
    print(f"Settings File:  {settings_path}")
    if scenario_config_path and scenario_config_path.exists():
        print(f"Scenario File:  {scenario_config_path}")

    if not events_path.exists():
        print(f"[FAIL] Events file does not exist: {events_path}")
        return False

    if not schema_path.exists():
        print(f"[FAIL] Schema file does not exist: {schema_path}")
        return False

    with schema_path.open("r", encoding="utf-8") as sf:
        schema = json.load(sf)

    raw_events: List[Dict[str, Any]] = []
    with events_path.open("r", encoding="utf-8") as ef:
        for idx, line in enumerate(ef, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                raw_events.append(json.loads(line))
            except json.JSONDecodeError as e:
                print(f"[FAIL] Line {idx} is invalid JSON: {e}")
                return False

    print(f"\nLoaded {len(raw_events)} events for validation.")

    # Normalize events preserving backend top-level hostname & data.host while resolving evaluator fields
    events: List[Dict[str, Any]] = normalize_events_for_evaluator(raw_events)

    errors: List[str] = []
    warnings: List[str] = []
    missing_telemetry: List[str] = []
    scenario_id = scenario_cfg.get("scenario_id") or (raw_events[0].get("scenario_id") if raw_events else "SOC-TEST-001")

    # 1. Event Count check (10 to 20 events)
    if not (10 <= len(raw_events) <= 20):
        errors.append(f"Event count must be between 10 and 20. Found: {len(raw_events)}")
    else:
        print(f"[PASS] Event count: {len(raw_events)} (within 10-20 requirement)")

    # 2. Schema Validation (Backend IngestEventRequest envelope + scenario payload rules)
    schema_failures = 0
    for idx, raw in enumerate(raw_events, start=1):
        try:
            jsonschema.validate(instance=raw, schema=schema)
        except jsonschema.ValidationError as ve:
            schema_failures += 1
            errors.append(f"Event #{idx} [{raw.get('event_id', '?')}] failed schema: {ve.message}")

    if schema_failures == 0:
        print(f"[PASS] All {len(raw_events)} events comply with backend ingestion schema (IngestEventRequest)")

    # 3. Unique IDs, Event IDs, Sequences & Duplicate Event Detection
    record_ids = [r.get("id") for r in raw_events]
    if len(record_ids) != len(set(record_ids)):
        errors.append("Duplicate backend record 'id' values detected.")

    event_ids = [r.get("event_id") for r in raw_events]
    duplicates = [eid for eid in event_ids if event_ids.count(eid) > 1]
    if duplicates:
        errors.append(f"Duplicate event IDs detected: {set(duplicates)}")
    else:
        print("[PASS] All record IDs and event IDs are unique")

    sequences = [r.get("sequence") for r in raw_events]
    if sequences != list(range(1, len(raw_events) + 1)):
        errors.append(f"Event sequences must be strictly 1..{len(raw_events)}, got {sequences}")

    serialized_events = [json.dumps(e, sort_keys=True) for e in raw_events]
    if len(serialized_events) != len(set(serialized_events)):
        errors.append("Duplicate identical events detected in dataset.")

    # 4. Valid UTC Timestamps & Chronological Order
    parsed_dates = []
    for evt in events:
        ts_str = evt.get("timestamp", "")
        try:
            parsed_dates.append(datetime.fromisoformat(ts_str.replace("Z", "+00:00")))
        except (ValueError, TypeError) as ve:
            errors.append(f"Event {evt.get('event_id')} timestamp cannot be parsed: {ve}")

    if len(parsed_dates) == len(events):
        if parsed_dates != sorted(parsed_dates):
            errors.append("Timestamps are not in strictly non-decreasing chronological order.")
        else:
            print("[PASS] Timestamps are valid UTC ISO-8601 and chronologically ordered")

    # 5. Positive Process IDs
    pid_errors = 0
    for evt in events:
        pid = evt.get("process_id")
        ppid_raw = evt.get("parent_process_id")

        if pid is not None:
            if not isinstance(pid, int) or pid <= 0:
                errors.append(f"Event {evt.get('event_id')}: process_id {pid} must be a positive integer (> 0)")
                pid_errors += 1

        if ppid_raw is not None:
            try:
                ppid_int = int(ppid_raw)
                if ppid_int < 0:
                    raise ValueError
            except (ValueError, TypeError):
                errors.append(f"Event {evt.get('event_id')}: parent_process_id '{ppid_raw}' must be a valid non-negative integer")
                pid_errors += 1

    if pid_errors == 0:
        print("[PASS] All Process IDs are valid positive integers")

    # 6. Host Scope & Configuration Consistency
    hosts_list = scenario_cfg.get("hosts", [])
    if not hosts_list:
        errors.append("Invalid host configuration: scenario_config.json contains no declared hosts")
        configured_hosts = set()
        configured_host_ips = {}
    else:
        configured_hosts = {h["hostname"] for h in hosts_list if isinstance(h, dict) and "hostname" in h}
        configured_host_ips = {
            h["hostname"]: h.get("ip_address")
            for h in hosts_list
            if isinstance(h, dict) and "hostname" in h and "ip_address" in h
        }

    if configured_hosts:
        for evt in events:
            h = evt.get("hostname") or evt.get("host")
            if h not in configured_hosts:
                errors.append(
                    f"Event {evt.get('event_id')}: host '{h}' is not declared in scenario_config hosts {configured_hosts}"
                )
            if evt.get("event_type") in ("network_connection", "outbound_exfiltration") and evt.get("direction") == "outbound":
                sip = evt.get("source_ip")
                expected_ip = configured_host_ips.get(h)
                if sip and expected_ip and sip != expected_ip and sip not in ("-", "127.0.0.1"):
                    errors.append(
                        f"Event {evt.get('event_id')}: network source_ip '{sip}' does not match configured host IP '{expected_ip}' for {h}"
                    )
        print(f"[PASS] Host scope consistency verified: all events belong to declared scenario hosts {configured_hosts}")

    # 7. Valid Hostnames and IP Addresses
    ip_errors = 0
    for evt in events:
        host = evt.get("hostname") or evt.get("host") or ""
        if not host or not re.match(r"^[A-Za-z0-9_-]+$", host):
            errors.append(f"Event {evt.get('event_id')}: invalid hostname '{host}'")

        src_ip = evt.get("source_ip")
        if src_ip and not IPV4_PATTERN.match(src_ip):
            errors.append(f"Event {evt.get('event_id')}: invalid source_ip format '{src_ip}'")
            ip_errors += 1

        dst_ip = evt.get("destination_ip")
        if dst_ip and not IPV4_PATTERN.match(dst_ip):
            errors.append(f"Event {evt.get('event_id')}: invalid destination_ip format '{dst_ip}'")
            ip_errors += 1

    if ip_errors == 0:
        print("[PASS] Hostnames and IP addresses are properly formatted")

    # Determine if this dataset has Windows telemetry (channels/Security/Sysmon/TaskScheduler)
    has_windows_telemetry = scenario_id in ("SOC-TEST-001", "SOC-WIN-001") or any(e.get("channel") is not None for e in events)

    if has_windows_telemetry:
        # 8. Channel and Event-Source Verification
        channel_errors = 0
        for evt in events:
            eid = evt.get("event_id")
            ecode = str(evt.get("event_code", ""))
            channel = evt.get("channel", "")
            source = evt.get("event_source", "")

            if ecode in ("4688", "4624", "4698"):
                if channel != "Security" or source != "Microsoft-Windows-Security-Auditing":
                    errors.append(
                        f"Event {eid} ({ecode}) has inconsistent channel '{channel}' or source '{source}'"
                    )
                    channel_errors += 1
            elif ecode in ("1", "3", "11"):
                if channel != "Microsoft-Windows-Sysmon/Operational" or source != "Microsoft-Windows-Sysmon":
                    errors.append(
                        f"Event {eid} ({ecode}) has inconsistent channel '{channel}' or source '{source}'"
                    )
                    channel_errors += 1
            elif ecode in ("100", "200"):
                if channel != "Microsoft-Windows-TaskScheduler/Operational" or source != "Microsoft-Windows-TaskScheduler":
                    errors.append(
                        f"Event {eid} ({ecode}) has inconsistent channel '{channel}' or source '{source}'"
                    )
                    channel_errors += 1

        if channel_errors == 0:
            print("[PASS] Channel and event-source information verified across Windows subsystems")

        # 9. Authentication Source IP Realism
        auth_events = [e for e in events if e.get("event_type") == "authentication"]
        auth_errors = 0
        for ae in auth_events:
            eid = ae.get("event_id")
            ecode = str(ae.get("event_code", ""))
            logon_type = ae.get("logon_type")
            src_ip = ae.get("source_ip", "")

            if ecode == "4624" and logon_type == 2:
                if src_ip != "-":
                    errors.append(
                        f"Authentication event {eid}: Interactive logon (LogonType 2) should use '-' for source_ip (Found '{src_ip}')"
                    )
                    auth_errors += 1

        if auth_errors == 0:
            print("[PASS] Authentication source IP verified (standard '-' for local interactive logons)")

    # 10. Parent PID and Hostname Consistency
    host_pids: Dict[str, Dict[int, tuple]] = {}
    parent_host_errors = 0
    for evt in events:
        host = evt.get("hostname") or evt.get("host") or ""
        if host not in host_pids:
            host_pids[host] = {}

        if evt.get("event_type") in PROCESS_EVENT_TYPES:
            pid = evt.get("process_id")
            pname = evt.get("process_name")
            ts = evt.get("timestamp")

            if pid in host_pids[host]:
                existing_pname, _ = host_pids[host][pid]
                if existing_pname != pname:
                    errors.append(
                        f"Event {evt.get('event_id')}: Contradictory PID reuse for PID {pid} on {host} "
                        f"('{existing_pname}' vs '{pname}')"
                    )
                    parent_host_errors += 1
            else:
                host_pids[host][pid] = (pname, ts)

    if parent_host_errors == 0:
        print("[PASS] Parent PID and hostname consistency verified")

    # 11. Process Creation Before Child Execution & Baseline Telemetry Check
    creation_order_errors = 0
    created_processes: Dict[tuple, tuple] = {}

    for evt in events:
        if evt.get("event_type") in PROCESS_EVENT_TYPES:
            host = evt.get("hostname") or evt.get("host")
            pid = evt.get("process_id")
            pname = evt.get("process_name")
            ppid_raw = evt.get("parent_process_id")
            ppid = int(ppid_raw) if ppid_raw is not None else None
            ppname = evt.get("parent_process_name")
            child_ts = datetime.fromisoformat(evt.get("timestamp").replace("Z", "+00:00"))

            if ppid is not None:
                if (host, ppid) in created_processes:
                    parent_name, parent_ts = created_processes[(host, ppid)]
                    if parent_name != ppname:
                        errors.append(
                            f"Event {evt.get('event_id')}: Parent process mismatch for PPID {ppid}. "
                            f"Expected '{parent_name}', but event specifies '{ppname}'"
                        )
                        creation_order_errors += 1
                    is_same_process_dual_channel = (
                        evt.get("event_type") == "sysmon_process_create" and (host, pid) in created_processes
                    )
                    if parent_ts >= child_ts and not is_same_process_dual_channel:
                        errors.append(
                            f"Event {evt.get('event_id')}: Child process {pname} (PID {pid}) executed "
                            f"at {child_ts} before or equal to parent {parent_name} creation at {parent_ts}"
                        )
                        creation_order_errors += 1
                elif ppid in baseline_processes:
                    expected_baseline_name = baseline_processes[ppid]
                    if ppname != expected_baseline_name:
                        errors.append(
                            f"Event {evt.get('event_id')}: Documented baseline PPID {ppid} expects '{expected_baseline_name}', "
                            f"but found '{ppname}'"
                        )
                        creation_order_errors += 1
                else:
                    missing_telemetry.append(
                        f"Event {evt.get('event_id')}: PPID {ppid} ('{ppname}') is outside telemetry and not documented in baseline."
                    )

            if (host, pid) not in created_processes:
                created_processes[(host, pid)] = (pname, child_ts)

    if creation_order_errors == 0:
        print("[PASS] Process creation before child execution verified across process hierarchy")

    if has_windows_telemetry:
        # 12. Scheduled-Task Registration, Execution Identity, and Action-Start Correlation
        schtasks_events = [
            e for e in events
            if e.get("event_type") in PROCESS_EVENT_TYPES and e.get("process_name") == "schtasks.exe"
        ]
        task_4698_events = [
            e for e in events
            if e.get("event_type") == "scheduled_task" and str(e.get("event_code")) == "4698"
        ]
        task_100_events = [
            e for e in events
            if e.get("event_type") == "scheduled_task" and str(e.get("event_code")) == "100"
        ]
        task_200_events = [
            e for e in events
            if e.get("event_type") == "scheduled_task" and str(e.get("event_code")) == "200"
        ]
        scheduled_executions = [
            e for e in events
            if e.get("event_type") in PROCESS_EVENT_TYPES
            and e.get("parent_process_name") == "svchost.exe"
            and "update.ps1" in e.get("command_line", "")
        ]

        task_xsd_path = Path(schema_path).parent / "task_scheduler.xsd"
        if not task_4698_events:
            errors.append("Missing Windows Security Event ID 4698 (Scheduled task created)")
        else:
            for t4698 in task_4698_events:
                tcontent = t4698.get("task_content")
                if not tcontent:
                    errors.append(f"Event {t4698.get('event_id')}: Missing TaskContent XML in Event 4698")
                    continue

                if task_xsd_path.exists():
                    try:
                        task_xsd = xmlschema.XMLSchema(str(task_xsd_path))
                        task_xsd.validate(tcontent)
                    except Exception as ex:
                        errors.append(
                            f"Event {t4698.get('event_id')}: TaskContent XML failed Windows Task Scheduler XSD validation: {ex}"
                        )

                try:
                    root = ET.fromstring(tcontent)
                    ns = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}
                    tag_name = root.tag.split("}")[-1] if "}" in root.tag else root.tag
                    if tag_name != "Task":
                        errors.append(f"Event {t4698.get('event_id')}: Root element of TaskContent XML must be <Task>")

                    triggers_el = root.find("t:Triggers", ns)
                    if triggers_el is None or len(triggers_el) == 0:
                        errors.append(f"Event {t4698.get('event_id')}: TaskContent XML missing <Triggers> or trigger elements")
                    else:
                        time_trigger = triggers_el.find("t:TimeTrigger", ns)
                        if time_trigger is None:
                            errors.append(f"Event {t4698.get('event_id')}: TaskContent XML missing <TimeTrigger>")
                        else:
                            sb_el = time_trigger.find("t:StartBoundary", ns)
                            if sb_el is None or not sb_el.text:
                                errors.append(f"Event {t4698.get('event_id')}: TaskContent XML missing <StartBoundary>")
                            rep_el = time_trigger.find("t:Repetition", ns)
                            if rep_el is None:
                                errors.append(f"Event {t4698.get('event_id')}: TaskContent XML missing <Repetition>")
                            else:
                                int_el = rep_el.find("t:Interval", ns)
                                if int_el is None or not int_el.text:
                                    errors.append(f"Event {t4698.get('event_id')}: TaskContent XML missing <Interval> in <Repetition>")

                    principals_el = root.find("t:Principals", ns)
                    if principals_el is None or len(principals_el) == 0:
                        errors.append(f"Event {t4698.get('event_id')}: TaskContent XML missing <Principals> or principal element")
                    else:
                        principal = principals_el.find("t:Principal", ns)
                        if principal is None:
                            errors.append(f"Event {t4698.get('event_id')}: TaskContent XML missing <Principal>")
                        else:
                            uid_el = principal.find("t:UserId", ns)
                            if uid_el is None or not uid_el.text:
                                errors.append(f"Event {t4698.get('event_id')}: TaskContent XML missing <UserId> in <Principal>")

                    actions_el = root.find("t:Actions", ns)
                    if actions_el is None or len(actions_el) == 0:
                        errors.append(f"Event {t4698.get('event_id')}: TaskContent XML missing <Actions> or action element")
                    else:
                        exec_el = actions_el.find("t:Exec", ns)
                        if exec_el is None:
                            errors.append(f"Event {t4698.get('event_id')}: TaskContent XML missing <Exec> in <Actions>")
                        else:
                            cmd_el = exec_el.find("t:Command", ns)
                            if cmd_el is None or not cmd_el.text:
                                errors.append(f"Event {t4698.get('event_id')}: TaskContent XML missing <Command> in <Exec>")
                except Exception as ex:
                    errors.append(f"Event {t4698.get('event_id')}: TaskContent XML failed parsing: {ex}")

                sb_match = re.search(r"<StartBoundary>([^<]+)</StartBoundary>", tcontent)
                if not sb_match:
                    errors.append(f"Event {t4698.get('event_id')}: Missing StartBoundary in TaskContent XML")
                else:
                    sb_str = sb_match.group(1).strip()
                    reg_ts = t4698.get("timestamp")
                    reg_dt = datetime.fromisoformat(reg_ts.replace("Z", "+00:00")) if reg_ts else None
                    try:
                        sb_dt = datetime.fromisoformat(sb_str.replace("Z", "+00:00"))
                    except Exception:
                        errors.append(f"Event {t4698.get('event_id')}: Invalid StartBoundary timestamp format '{sb_str}'")
                        sb_dt = None

                    if reg_dt and sb_dt and sb_dt < reg_dt:
                        errors.append(
                            f"Event {t4698.get('event_id')}: StartBoundary '{sb_str}' cannot precede task registration timestamp '{reg_ts}'"
                        )

                    if schtasks_events and sb_dt:
                        sch_cmd = schtasks_events[0].get("command_line", "")
                        st_match = re.search(r"/ST\s+([0-9]{2}:[0-9]{2}(?::[0-9]{2})?)", sch_cmd, re.IGNORECASE)
                        if not st_match:
                            errors.append(
                                f"schtasks.exe command line missing /ST parameter matching StartBoundary '{sb_str}'"
                            )
                        else:
                            st_val = st_match.group(1)
                            expected_st = sb_dt.strftime("%H:%M")
                            if st_val != expected_st and st_val != sb_dt.strftime("%H:%M:%S"):
                                errors.append(
                                    f"schtasks.exe /ST '{st_val}' does not match StartBoundary time '{expected_st}'"
                                )

                    exec_list = task_100_events if task_100_events else scheduled_executions
                    if exec_list and sb_dt:
                        first_exec = exec_list[0]
                        exec_ts = first_exec.get("timestamp")
                        exec_dt = datetime.fromisoformat(exec_ts.replace("Z", "+00:00"))
                        if exec_dt < sb_dt:
                            errors.append(
                                f"Scheduled task execution at '{exec_ts}' occurred before StartBoundary '{sb_str}'"
                            )
                        else:
                            exec_delay = (exec_dt - sb_dt).total_seconds()
                            if exec_delay > 900:
                                errors.append(
                                    f"Scheduled task execution at '{exec_ts}' occurred too late after StartBoundary '{sb_str}' ({exec_delay:.1f}s delay)"
                                )

                sub_user = t4698.get("subject_user_name")
                if not sub_user:
                    errors.append(f"Event {t4698.get('event_id')}: Missing subject_user_name in Event 4698")

                sub_sid = t4698.get("subject_user_sid")
                if not sub_sid or not sub_sid.startswith("S-1-5-21-"):
                    errors.append(
                        f"Event {t4698.get('event_id')}: Missing or invalid subject_user_sid in Event 4698 (found '{sub_sid}')"
                    )

                tname = t4698.get("task_name")
                if not tname:
                    errors.append(f"Event {t4698.get('event_id')}: Missing task_name in Event 4698")

                act = t4698.get("normalized_action") or t4698.get("action_name") or t4698.get("command_line")
                if not act or "powershell.exe" not in act:
                    errors.append(f"Event {t4698.get('event_id')}: Missing or invalid task action details in Event 4698")

            print("[PASS] Windows Security Event 4698 TaskContent verified against task_scheduler.xsd schema subset, StartBoundary, triggers, principals, and actions")

        if task_4698_events and task_100_events and scheduled_executions:
            reg_user = task_4698_events[0].get("username")
            start_user = task_100_events[0].get("username")
            exec_user = scheduled_executions[0].get("username")

            if start_user != reg_user or exec_user != reg_user:
                errors.append(
                    f"Task execution identity mismatch: registered as '{reg_user}', but executed as '{start_user}' / '{exec_user}'"
                )
            else:
                print(f"[PASS] Scheduled-task execution identity consistent ({reg_user})")

        if not task_100_events or not task_200_events:
            errors.append("Missing TaskScheduler Operational Event 100 or Event 200 for task execution.")
        else:
            id_100 = task_100_events[0].get("task_instance_id")
            id_200 = task_200_events[0].get("task_instance_id")
            if not id_100 or id_100 != id_200:
                errors.append(f"Task instance GUID mismatch between Event 100 ('{id_100}') and Event 200 ('{id_200}')")
            else:
                print(f"[PASS] Task Scheduler instance correlation verified ({id_100})")

            act_name = task_200_events[0].get("action_name", "")
            act_args = task_200_events[0].get("arguments", "")
            if act_name != "powershell.exe":
                errors.append(f"Event 200 action_name must be 'powershell.exe' without arguments (found '{act_name}')")
            if not act_args or "update.ps1" not in act_args:
                errors.append(f"Event 200 missing or invalid arguments: '{act_args}'")
            if act_name == "powershell.exe" and act_args and "update.ps1" in act_args:
                print(f"[PASS] Task Scheduler action-start event (Event ID 200) verified: ActionName='{act_name}', Arguments='{act_args}'")

        if task_200_events and scheduled_executions:
            evt_200 = task_200_events[0]
            evt_4688 = scheduled_executions[0]
            ts_200 = datetime.fromisoformat(evt_200["timestamp"].replace("Z", "+00:00"))
            ts_4688 = datetime.fromisoformat(evt_4688["timestamp"].replace("Z", "+00:00"))

            if ts_200 >= ts_4688:
                errors.append(
                    f"Task execution ordering violation: Event 200 ({evt_200['timestamp']}) must strictly precede Event 4688 ({evt_4688['timestamp']})"
                )
            else:
                print("[PASS] Task execution ordering verified: Event 200 strictly precedes Event 4688")

            proc_task_guid = evt_4688.get("normalized_task_instance_id")
            expected_task_guid = evt_200.get("task_instance_id")
            if not proc_task_guid or proc_task_guid != expected_task_guid:
                errors.append(
                    f"Event {evt_4688.get('event_id')} missing or mismatched normalized_task_instance_id: "
                    f"'{proc_task_guid}' vs expected '{expected_task_guid}'"
                )
            else:
                print(f"[PASS] Process-to-task correlation verified via normalized_task_instance_id ({proc_task_guid})")

        if task_4698_events and scheduled_executions:
            reg_evt = task_4698_events[0]
            exec_evt = scheduled_executions[0]
            reg_dt = datetime.fromisoformat(reg_evt["timestamp"].replace("Z", "+00:00"))
            exec_dt = datetime.fromisoformat(exec_evt["timestamp"].replace("Z", "+00:00"))
            elapsed_minutes = (exec_dt - reg_dt).total_seconds() / 60.0

            if elapsed_minutes < 15.0:
                errors.append(
                    f"Scheduled task executed too early ({elapsed_minutes:.1f} mins < 15.0 mins interval from Event 4698)"
                )
            else:
                print(f"[PASS] Scheduled-task first execution timing verified from Event 4698 ({elapsed_minutes:.1f}m >= 15m; dataset captures first execution within collection window)")

        identity_errors = 0
        for evt in events:
            if evt.get("event_type") in PROCESS_EVENT_TYPES:
                tgt_u = evt.get("target_user_name")
                u = evt.get("username")
                if tgt_u and tgt_u != u:
                    errors.append(
                        f"Event {evt.get('event_id')}: target_user_name '{tgt_u}' does not match username '{u}'"
                    )
                    identity_errors += 1

        if scheduled_executions and task_4698_events:
            exec_p = scheduled_executions[0]
            sub_u = exec_p.get("subject_user_name")
            tgt_u = exec_p.get("target_user_name")
            reg_u = task_4698_events[0].get("username")
            if sub_u not in ("SYSTEM", reg_u):
                errors.append(f"Event {exec_p.get('event_id')}: invalid subject_user_name '{sub_u}' for scheduled task process creation")
                identity_errors += 1
            if tgt_u != reg_u:
                errors.append(f"Event {exec_p.get('event_id')}: target_user_name '{tgt_u}' must match task registering user '{reg_u}'")
                identity_errors += 1

        if identity_errors == 0:
            print("[PASS] Process identity relationships verified (subject vs target execution context)")

    # 13. Network Connection Correlation & Protocol Integrity
    net_events = [e for e in events if e.get("event_type") in ("network_connection", "outbound_exfiltration")]
    net_errors = 0

    for raw, ne in zip(raw_events, events):
        raw_data = raw.get("data", {}) if isinstance(raw.get("data"), dict) else {}
        if ne.get("event_type") == "network_connection" and str(ne.get("protocol", "")).upper() == "ICMP":
            if ne.get("destination_port") is not None or "destination_port" in raw_data:
                errors.append(
                    f"ICMP network event {ne.get('event_id')} must not include destination_port"
                )
                net_errors += 1
        if ne.get("event_type") == "file_event":
            fsize = raw_data.get("file_size_bytes")
            sha = raw_data.get("sha256")
            if isinstance(fsize, int) and fsize > 0 and sha == EMPTY_SHA256:
                errors.append(
                    f"File event {ne.get('event_id')} reports non-empty size ({fsize} bytes) with empty-string SHA-256"
                )

    for ne in net_events:
        host = ne.get("hostname") or ne.get("host")
        pid = ne.get("process_id")
        pname = ne.get("process_name")
        if pid is None:
            continue
        net_ts = datetime.fromisoformat(ne["timestamp"].replace("Z", "+00:00"))

        if (host, pid) not in created_processes:
            errors.append(f"Network event {ne.get('event_id')} has no active process {pname} (PID {pid}) on {host}")
            net_errors += 1
        else:
            proc_name, proc_ts = created_processes[(host, pid)]
            if proc_name != pname:
                errors.append(
                    f"Network event {ne.get('event_id')} PID {pid} expects process '{proc_name}', but found '{pname}'"
                )
                net_errors += 1
            if proc_ts > net_ts:
                errors.append(
                    f"Network event {ne.get('event_id')} occurred before process {pname} (PID {pid}) was created"
                )
                net_errors += 1

    if has_windows_telemetry:
        for evt in events:
            if str(evt.get("event_code")) == "4688" and evt.get("channel") == "Security":
                if evt.get("process_guid") is not None:
                    errors.append(
                        f"Event {evt.get('event_id')}: Security Event ID 4688 must not contain Sysmon ProcessGuid"
                    )

        sysmon_process_map: Dict[tuple, Dict[str, Any]] = {}
        for e in events:
            if (
                e.get("event_type") in PROCESS_EVENT_TYPES
                and str(e.get("event_code")) == "1"
                and e.get("channel") == "Microsoft-Windows-Sysmon/Operational"
            ):
                h = e.get("hostname") or e.get("host")
                p = e.get("process_id")
                guid = e.get("process_guid")
                pname = e.get("process_name")
                if not guid:
                    errors.append(f"Event {e.get('event_id')}: Sysmon Event ID 1 for '{pname}' missing process_guid")
                else:
                    sysmon_process_map[(h, p)] = {"process_name": pname, "process_guid": guid, "event_id": e.get("event_id")}

        if not any(v["process_name"] == "powershell.exe" for v in sysmon_process_map.values()):
            errors.append("Missing Sysmon Event ID 1 (Process creation) for powershell.exe")
        if not any(v["process_name"] == "chrome.exe" for v in sysmon_process_map.values()):
            errors.append("Missing Sysmon Event ID 1 (Process creation) for chrome.exe")

        sysmon_correlation_errors = 0
        sysmon_correlated_count = 0
        for evt in events:
            ecode = str(evt.get("event_code", ""))
            channel = evt.get("channel", "")
            if channel == "Microsoft-Windows-Sysmon/Operational" and ecode in ("3", "11"):
                eid = evt.get("event_id")
                host = evt.get("hostname") or evt.get("host")
                pid = evt.get("process_id")
                pname = evt.get("process_name")
                pguid = evt.get("process_guid")

                if not pguid:
                    errors.append(f"Sysmon Event {eid} (Event ID {ecode}) for '{pname}' missing process_guid")
                    sysmon_correlation_errors += 1
                    continue

                if (host, pid) not in sysmon_process_map:
                    errors.append(
                        f"Sysmon Event {eid} (Event ID {ecode}) for '{pname}' (PID {pid}) has process_guid '{pguid}', "
                        f"but no corresponding Sysmon Event ID 1 was found (collection filter not documented)"
                    )
                    sysmon_correlation_errors += 1
                else:
                    expected_pguid = sysmon_process_map[(host, pid)]["process_guid"]
                    expected_pname = sysmon_process_map[(host, pid)]["process_name"]
                    if pguid != expected_pguid:
                        errors.append(
                            f"Sysmon Event {eid} (Event ID {ecode}) for '{pname}' (PID {pid}) ProcessGuid mismatch: "
                            f"'{pguid}' vs expected '{expected_pguid}'"
                        )
                        sysmon_correlation_errors += 1
                    elif pname != expected_pname:
                        errors.append(
                            f"Sysmon Event {eid} (Event ID {ecode}) process name mismatch: '{pname}' vs Event ID 1 '{expected_pname}'"
                        )
                        sysmon_correlation_errors += 1
                    else:
                        sysmon_correlated_count += 1

        if sysmon_correlation_errors == 0:
            print(f"[PASS] Sysmon ProcessGuid correlation verified for every Sysmon network & file event ({sysmon_correlated_count} events correlated to Event ID 1)")

    if net_errors == 0:
        print(f"[PASS] Network connection correlation verified ({len(net_events)} correlated connections)")

    # 14. Disallowed Analyst Conclusion Labels & Keywords Check
    leaks = []
    word_boundary_terms = {"attack", "flag", "c2", "hack"}
    for raw in raw_events:
        eid = raw.get("event_id")
        etype = str(raw.get("event_type", "")).lower()
        if etype not in CONTRACT_EVENT_TYPES:
            for term in FORBIDDEN_EVENT_TYPE_TERMS:
                if term in etype:
                    errors.append(
                        f"Attack-identifying event_type '{raw.get('event_type')}' in event {eid} contains forbidden term '{term}'"
                    )
        scan_payload = {k: v for k, v in raw.items() if not (k == "event_type" and etype in CONTRACT_EVENT_TYPES)}
        serialized = json.dumps(scan_payload).lower()
        for kw in DISALLOWED_KEYWORDS:
            if kw in word_boundary_terms:
                if re.search(rf"\b{re.escape(kw)}\b", serialized):
                    leaks.append((eid, kw))
            elif kw in serialized:
                leaks.append((eid, kw))

    if leaks:
        for eid, kw in leaks:
            errors.append(f"Forbidden analyst keyword '{kw}' found in event {eid}")
    else:
        print("[PASS] Zero forbidden analyst conclusion labels or attack keywords exposed in logs")

    # 15. Scenario-Specific Declarative Evidence Requirements Check
    evidence_reqs = scenario_cfg.get("evidence_requirements", [])
    for req in evidence_reqs:
        req_id = req.get("id", "Evidence")
        desc = req.get("description", "")
        match_criteria = req.get("match", {})

        found = False
        for evt in events:
            if all(evt.get(k) == v for k, v in match_criteria.items()):
                found = True
                break

        if found:
            print(f"[PASS] Scenario Evidence verified: {desc} ({req_id})")
        else:
            errors.append(f"Missing mandatory scenario evidence: {desc} ({req_id})")

    # 16. Question Evidence Selector Verification (Strict single-match check)
    selectors_path = scenario_config_path.parent / "evidence_selectors.json" if scenario_config_path else None
    if selectors_path and selectors_path.exists():
        selectors = json.loads(selectors_path.read_text(encoding="utf-8-sig"))
        for entry in selectors:
            qid = entry.get("question_id")
            rule = entry.get("evidence_selector", {})
            answer_fields = entry.get("answer_fields", [])

            if "event_id" in rule or "id" in rule:
                errors.append(f"Selector for {qid} illegally hardcodes event_id/id")
                continue

            matches = [evt for evt in events if all(evt.get(k) == v for k, v in rule.items())]
            if len(matches) == 0:
                errors.append(f"Question {qid}: evidence selector {rule} matched 0 events")
            elif len(matches) > 1:
                errors.append(f"Question {qid}: evidence selector {rule} matched {len(matches)} events (expected exactly 1)")
            else:
                matched_evt = matches[0]
                missing_fields = [f for f in answer_fields if matched_evt.get(f) in (None, "")]
                if missing_fields:
                    errors.append(f"Question {qid}: matched event {matched_evt.get('event_id')} missing answer fields {missing_fields}")
                else:
                    print(f"[PASS] Question {qid} selector uniquely matched 1 event ({matched_evt.get('event_id')}) with answer fields {answer_fields}")

    # 17. Consistent Scenario ID Check Across All Events
    expected_sid = scenario_cfg.get("scenario_id")
    if expected_sid:
        mismatched_sids = [r.get("event_id") for r in raw_events if r.get("scenario_id") != expected_sid]
        if mismatched_sids:
            errors.append(f"Events {mismatched_sids} do not match expected scenario_id '{expected_sid}'")
        else:
            print(f"[PASS] Every event matches scenario_id '{expected_sid}'")

    # 18. Phase Plan Export & Replay Field Preservation Check (when sibling phase-01.json exists)
    phase_plan_paths = sorted(events_path.parent.glob("phase-[0-9][0-9].json"))
    for phase_plan_path in phase_plan_paths:
        plan = json.loads(phase_plan_path.read_text(encoding="utf-8"))
        if not isinstance(plan, dict) or "scenario_id" not in plan:
            continue
        plan_sid = plan.get("scenario_id")
        plan_host = plan.get("hostname")
        if expected_sid and plan_sid != expected_sid:
            errors.append(f"{phase_plan_path.name} scenario_id '{plan_sid}' != '{expected_sid}'")
        elif not plan_host:
            errors.append(f"{phase_plan_path.name} missing top-level hostname")
        else:
            plan_events = plan.get("events", [])
            proc_missing = []
            for idx, pe in enumerate(plan_events, start=1):
                pdata = pe.get("data", {}) if isinstance(pe.get("data"), dict) else {}
                if pe.get("event_type") in PROCESS_EVENT_TYPES:
                    if pdata.get("process_id") is None or pdata.get("host") is None or not pdata.get("command_line"):
                        proc_missing.append((idx, pe.get("event_id")))
                    if pe.get("parent_process_name") is None or pe.get("parent_process_id") is None:
                        proc_missing.append((idx, pe.get("event_id")))
            if proc_missing:
                errors.append(f"{phase_plan_path.name} missing required process fields on entries: {proc_missing}")
            elif selectors_path and selectors_path.exists():
                norm_plan_events = normalize_events_for_evaluator(plan_events, default_host=plan_host)
                sel_list = json.loads(selectors_path.read_text(encoding="utf-8-sig"))
                phase_sel_ok = True
                for entry in sel_list:
                    rule = entry.get("evidence_selector", {})
                    afields = entry.get("answer_fields", [])
                    p_matches = [ev for ev in norm_plan_events if all(ev.get(k) == v for k, v in rule.items())]
                    if len(p_matches) != 1 or any(p_matches[0].get(f) in (None, "") for f in afields):
                        errors.append(f"{phase_plan_path.name} failed selector {entry.get('question_id')}: matches={len(p_matches)}")
                        phase_sel_ok = False
                if phase_sel_ok:
                    print(f"[PASS] {phase_plan_path.name} preserves host and process fields and passes all {len(sel_list)} selectors")

    # 19. Hints Schema Verification (strings array matching Nagasai hint.schema.json)
    hints_path = scenario_config_path.parent / "hints.json" if scenario_config_path else None
    if hints_path and hints_path.exists():
        hints_obj = json.loads(hints_path.read_text(encoding="utf-8-sig"))
        if not isinstance(hints_obj, dict) or not all(
            isinstance(v, list) and all(isinstance(item, str) for item in v)
            for v in hints_obj.values()
        ):
            errors.append(f"hints.json in {hints_path} must map question IDs to arrays of strings")
        else:
            print("[PASS] hints.json conforms to string-array schema")

    # 20. Normalized Evaluator Copy Verification (when sibling evaluator_events.json exists)
    eval_json_path = events_path.parent / "evaluator_events.json"
    if eval_json_path.exists():
        eval_logs = json.loads(eval_json_path.read_text(encoding="utf-8"))
        if not isinstance(eval_logs, list) or len(eval_logs) != len(raw_events):
            errors.append(f"evaluator_events.json count ({len(eval_logs) if isinstance(eval_logs, list) else 'invalid'}) != events.jsonl ({len(raw_events)})")
        elif any(not ev.get("host") or not ev.get("hostname") for ev in eval_logs):
            errors.append("evaluator_events.json missing top-level host or hostname on one or more events")
        elif selectors_path and selectors_path.exists():
            sel_list = json.loads(selectors_path.read_text(encoding="utf-8-sig"))
            eval_ok = True
            for entry in sel_list:
                rule = entry.get("evidence_selector", {})
                afields = entry.get("answer_fields", [])
                e_matches = [ev for ev in eval_logs if all(ev.get(k) == v for k, v in rule.items())]
                if len(e_matches) != 1 or any(e_matches[0].get(f) in (None, "") for f in afields):
                    errors.append(f"evaluator_events.json failed selector {entry.get('question_id')}: matches={len(e_matches)}")
                    eval_ok = False
            if eval_ok:
                print(f"[PASS] evaluator_events.json flat normalized export passes all {len(sel_list)} selectors directly")

    # Summary
    print("\n-------------------------------------------")
    if missing_telemetry:
        print(f"[INFO] Missing Telemetry / Outside Scope Notice ({len(missing_telemetry)}):")
        for m in missing_telemetry:
            print(f"  ? {m}")

    if warnings:
        print(f"[WARN] Warnings ({len(warnings)}):")
        for w in warnings:
            print(f"  ! {w}")

    if errors:
        print(f"[FAIL] Validation failed with {len(errors)} error(s):")
        for err in errors:
            print(f"  X {err}")
        return False
    else:
        print("[SUCCESS] All validation checks passed cleanly (0 errors).")
        return True


def main():
    parser = argparse.ArgumentParser(description="SOC Arena Event Validator")
    parser.add_argument(
        "--events",
        default=None,
        help="Path to events.jsonl",
    )
    parser.add_argument(
        "--schema",
        default=str(PROJECT_ROOT / "config" / "event_schema.json"),
        help="Path to event_schema.json",
    )
    parser.add_argument(
        "--settings",
        default=str(PROJECT_ROOT / "config" / "settings.yaml"),
        help="Path to settings.yaml",
    )
    parser.add_argument(
        "--scenario",
        default=None,
        help="Path to scenario_config.json",
    )
    parser.add_argument(
        "--scenario-id",
        default=None,
        help="Scenario ID to validate (e.g., SOC-TEST-001, SOC-AI-001, SOC-WEB-001)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Validate all configured scenarios",
    )
    args = parser.parse_args()

    if args.all or (args.events is None and args.scenario is None and args.scenario_id is None):
        scenarios_dir = PROJECT_ROOT / "scenarios"
        scenario_ids = sorted(
            d.name for d in scenarios_dir.iterdir()
            if d.is_dir() and (d / "scenario_config.json").exists()
        )
        all_ok = True
        for sid in scenario_ids:
            print(f"\n>>> Validating Scenario: {sid}")
            ok = validate_events(
                PROJECT_ROOT / "output" / sid / "events.jsonl",
                Path(args.schema),
                Path(args.settings),
                scenarios_dir / sid / "scenario_config.json",
            )
            if not ok:
                all_ok = False
        sys.exit(0 if all_ok else 1)

    if args.scenario and not Path(args.scenario).is_file() and not args.scenario_id:
        if (PROJECT_ROOT / "scenarios" / args.scenario).is_dir():
            args.scenario_id = args.scenario

    if args.scenario_id:
        sid = args.scenario_id
        events_p = PROJECT_ROOT / "output" / sid / "events.jsonl"
        scenario_p = PROJECT_ROOT / "scenarios" / sid / "scenario_config.json"
    else:
        events_p = Path(args.events or (PROJECT_ROOT / "output" / "SOC-TEST-001" / "events.jsonl"))
        scenario_p = Path(args.scenario or (PROJECT_ROOT / "scenarios" / "SOC-TEST-001" / "scenario_config.json"))

    success = validate_events(
        events_p,
        Path(args.schema),
        Path(args.settings),
        scenario_p,
    )
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
