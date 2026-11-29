"""
ids_phase2_generator.py - Dedicated telemetry generator for SOC-IDS-001 Phase 2.
Generates 20 backend-compatible telemetry events, scenario configuration,
questions, hints, and evidence selectors for the Phase 2 challenge.
"""

from __future__ import annotations
import json
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

from .evaluator_normalizer import normalize_events_for_evaluator

SCENARIO_ID = "SOC-IDS-001"
PHASE_ID = "PHASE-02"

# 1. scenario.json
SCENARIO_META = {
    "scenario_id": SCENARIO_ID,
    "title": "5-Phase Cyber Kill Chain: IDS Compromise & Lateral Pivot",
    "description": "Investigate defensive telemetry for Phase 2: Direct Access & Compromise of IDS. Using the initial PowerShell foothold on WS-014, trace how the IDS sensor was accessed, modified, and alert rules suppressed.",
    "difficulty": "Medium",
    "version": "1.0",
    "template_type": "ids_compromise_investigation"
}

# 2. questions.json (Phase 2 assessment)
QUESTIONS = [
    {
        "question_id": "Q001",
        "prompt": "What is the destination IP address of the Intrusion Detection System (IDS) sensor accessed via SSH from the initial foothold host WS-014?",
        "description": "Inspect network connection events originating from the initial foothold workstation to identify the remote sensor IP.",
        "answer_type": "string",
        "difficulty": "Easy"
    },
    {
        "question_id": "Q002",
        "prompt": "What username was used to authenticate to the IDS sensor via SSH?",
        "description": "Analyze authentication telemetry on the IDS sensor to identify the account used for remote access.",
        "answer_type": "string",
        "difficulty": "Easy"
    },
    {
        "question_id": "Q003",
        "prompt": "What command line was executed by the user on the IDS sensor to locate the alert rule before modifying it?",
        "description": "Review process creation events on IDS-SENSOR-01 for rule inspection commands.",
        "answer_type": "string",
        "difficulty": "Medium"
    },
    {
        "question_id": "Q004",
        "prompt": "Which threshold configuration file on the IDS sensor was modified to suppress detection alerts?",
        "description": "Examine file modification telemetry on the sensor to identify changes to alert threshold and suppression settings.",
        "answer_type": "string",
        "difficulty": "Medium"
    },
    {
        "question_id": "Q005",
        "prompt": "What command was executed to reload the Suricata IDS service rules without restarting the entire daemon?",
        "description": "Trace management commands executed to apply the modified rule configuration.",
        "answer_type": "string",
        "difficulty": "Medium"
    }
]

# 3. hints.json
HINTS = {
    "Q001": [
        "Check network connection events on WS-014 for connections targeting port 22.",
        "Identify the destination IP associated with the outbound SSH client process."
    ],
    "Q002": [
        "Examine authentication records on host IDS-SENSOR-01.",
        "Look for successful publickey logins matching the source IP of the workstation."
    ],
    "Q003": [
        "Search process creation logs on IDS-SENSOR-01 for pattern searching utilities like grep.",
        "Check for commands inspecting rule definitions under /var/lib/suricata/rules/."
    ],
    "Q004": [
        "Inspect file modification events under /etc/suricata/.",
        "Look for modifications to files that control rule suppression or thresholds."
    ],
    "Q005": [
        "Look for rule management or socket control commands on IDS-SENSOR-01.",
        "Check suricatasc executions used to reload rules without restarting the daemon."
    ]
}

# 4. evidence_selectors.json
EVIDENCE_SELECTORS = [
    {
        "question_id": "Q001",
        "evidence_selector": {
            "event_type": "network_connection",
            "process_name": "ssh.exe",
            "destination_port": 22
        },
        "answer_fields": ["destination_ip"],
        "answer_type": "string"
    },
    {
        "question_id": "Q002",
        "evidence_selector": {
            "event_type": "authentication",
            "host": "IDS-SENSOR-01",
            "auth_package": "ssh-publickey"
        },
        "answer_fields": ["username"],
        "answer_type": "string"
    },
    {
        "question_id": "Q003",
        "evidence_selector": {
            "event_type": "process_creation",
            "host": "IDS-SENSOR-01",
            "process_name": "grep"
        },
        "answer_fields": ["command_line"],
        "answer_type": "string"
    },
    {
        "question_id": "Q004",
        "evidence_selector": {
            "event_type": "file_event",
            "host": "IDS-SENSOR-01",
            "action": "modify",
            "file_path": "/etc/suricata/threshold.config"
        },
        "answer_fields": ["file_path"],
        "answer_type": "string"
    },
    {
        "question_id": "Q005",
        "evidence_selector": {
            "event_type": "process_creation",
            "host": "IDS-SENSOR-01",
            "process_name": "suricatasc"
        },
        "answer_fields": ["command_line"],
        "answer_type": "string"
    }
]

# 5. scenario_config.json
SCENARIO_CONFIG = {
    "scenario_id": SCENARIO_ID,
    "phase_id": PHASE_ID,
    "phase_name": "Direct Access & Compromise of IDS",
    "title": "5-Phase Cyber Kill Chain: IDS Compromise & Lateral Pivot",
    "version": "1.0",
    "description": "Defensive telemetry for Phase 2: Direct Access & Compromise of IDS. Covers pivot from WS-014 PowerShell foothold via SSH to IDS-SENSOR-01, credential access from support backup, Suricata alert rule searching, rule disabling via disable.conf and sed, threshold suppression for lateral subnets, and non-blocking ruleset reload.",
    "seed": 42,
    "start_time": "2026-11-18T09:13:20Z",
    "target_event_count": 20,
    "hosts": [
        {
            "hostname": "WS-014",
            "primary_user": "analyst-user",
            "role": "workstation",
            "ip_address": "10.20.1.14"
        },
        {
            "hostname": "IDS-SENSOR-01",
            "primary_user": "ids_admin",
            "role": "ids_sensor",
            "ip_address": "10.20.1.50"
        }
    ],
    "baseline_processes": [
        {
            "pid": 1840,
            "process_name": "explorer.exe",
            "host": "WS-014",
            "description": "Windows Explorer shell process"
        },
        {
            "pid": 2200,
            "process_name": "cmd.exe",
            "host": "WS-014",
            "description": "Windows Command Processor (interactive terminal host)"
        },
        {
            "pid": 1,
            "process_name": "systemd",
            "host": "IDS-SENSOR-01",
            "description": "Linux system and service manager"
        },
        {
            "pid": 912,
            "process_name": "sshd",
            "host": "IDS-SENSOR-01",
            "description": "OpenSSH daemon service listener"
        }
    ],
    "evidence_requirements": [
        {
            "id": "ssh_outbound_connection",
            "description": "SSH network connection from foothold WS-014 to IDS sensor 10.20.1.50:22",
            "match": {
                "event_type": "network_connection",
                "process_name": "ssh.exe",
                "destination_ip": "10.20.1.50",
                "destination_port": 22
            }
        },
        {
            "id": "sensor_ssh_authentication",
            "description": "SSH publickey authentication accepted for ids_admin on IDS-SENSOR-01",
            "match": {
                "event_type": "authentication",
                "host": "IDS-SENSOR-01",
                "username": "ids_admin"
            }
        },
        {
            "id": "suricata_rule_grep",
            "description": "Grep process searching for SID 2018932 across Suricata rules",
            "match": {
                "event_type": "process_creation",
                "host": "IDS-SENSOR-01",
                "process_name": "grep"
            }
        },
        {
            "id": "threshold_file_modification",
            "description": "Modification of /etc/suricata/threshold.config to suppress alerts",
            "match": {
                "event_type": "file_event",
                "host": "IDS-SENSOR-01",
                "action": "modify",
                "file_path": "/etc/suricata/threshold.config"
            }
        },
        {
            "id": "suricata_service_reload",
            "description": "Execution of suricatasc to reload rules without daemon restart",
            "match": {
                "event_type": "process_creation",
                "host": "IDS-SENSOR-01",
                "process_name": "suricatasc"
            }
        }
    ]
}

# 6. Embedded 20 Events Dataset
EMBEDDED_EVENTS = [
    {
        "id": "SOC-IDS-001-PHASE-02-0001",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:13:20Z",
        "event_type": "process_creation",
        "event_id": "EVT-1001",
        "severity": "low",
        "hostname": "WS-014",
        "username": "analyst-user",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "powershell.exe",
        "parent_process_name": "cmd.exe",
        "parent_process_id": "2200",
        "message": "Process powershell.exe (PID 4500) spawned by cmd.exe (PID 2200) on WS-014",
        "sequence": 1,
        "data": {
            "host": "WS-014",
            "process_id": 4500,
            "parent_process_id": "2200",
            "command_line": "powershell.exe -NoProfile -ExecutionPolicy Bypass",
            "subject_user_name": "analyst-user"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0002",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:13:45Z",
        "event_type": "file_event",
        "event_id": "EVT-1002",
        "severity": "low",
        "hostname": "WS-014",
        "username": "analyst-user",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "powershell.exe",
        "parent_process_name": None,
        "parent_process_id": None,
        "message": "File read C:\\ProgramData\\SupportBackup\\backup_manifest.json by powershell.exe (PID 4500)",
        "sequence": 2,
        "data": {
            "host": "WS-014",
            "process_id": 4500,
            "file_path": "C:\\ProgramData\\SupportBackup\\backup_manifest.json",
            "action": "access"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0003",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:14:10Z",
        "event_type": "file_event",
        "event_id": "EVT-1003",
        "severity": "low",
        "hostname": "WS-014",
        "username": "analyst-user",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "powershell.exe",
        "parent_process_name": None,
        "parent_process_id": None,
        "message": "File read C:\\Users\\analyst-user\\.ssh\\id_rsa by powershell.exe (PID 4500)",
        "sequence": 3,
        "data": {
            "host": "WS-014",
            "process_id": 4500,
            "file_path": "C:\\Users\\analyst-user\\.ssh\\id_rsa",
            "action": "access"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0004",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:14:30Z",
        "event_type": "process_creation",
        "event_id": "EVT-1004",
        "severity": "low",
        "hostname": "WS-014",
        "username": "analyst-user",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "ssh.exe",
        "parent_process_name": "cmd.exe",
        "parent_process_id": "2200",
        "message": "Process ssh.exe (PID 5140) spawned by cmd.exe (PID 2200) on WS-014 (ssh.exe ids_admin@10.20.1.50 -i C:\\Users\\analyst-user\\.ssh\\id_rsa)",
        "sequence": 4,
        "data": {
            "host": "WS-014",
            "process_id": 5140,
            "parent_process_id": "2200",
            "command_line": "ssh.exe ids_admin@10.20.1.50 -i C:\\Users\\analyst-user\\.ssh\\id_rsa",
            "subject_user_name": "analyst-user"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0005",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:14:52Z",
        "event_type": "network_connection",
        "event_id": "EVT-1005",
        "severity": "low",
        "hostname": "WS-014",
        "username": "analyst-user",
        "source_ip": "10.20.1.14",
        "destination_ip": "10.20.1.50",
        "process_name": "ssh.exe",
        "parent_process_name": None,
        "parent_process_id": None,
        "message": "Outbound TCP connection from 10.20.1.14:49814 to 10.20.1.50:22 by ssh.exe (PID 5140)",
        "sequence": 5,
        "data": {
            "host": "WS-014",
            "process_id": 5140,
            "protocol": "TCP",
            "source_ip": "10.20.1.14",
            "destination_ip": "10.20.1.50",
            "source_port": 49814,
            "destination_port": 22,
            "direction": "outbound"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0006",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:14:55Z",
        "event_type": "authentication",
        "event_id": "EVT-1006",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": "10.20.1.14",
        "destination_ip": "10.20.1.50",
        "process_name": None,
        "parent_process_name": None,
        "parent_process_id": None,
        "message": "Accepted publickey for ids_admin from 10.20.1.14 port 49814 ssh2: RSA SHA256:7vQp9e1x9kLa8m3zP0",
        "sequence": 6,
        "data": {
            "host": "IDS-SENSOR-01",
            "logon_type": 10,
            "auth_package": "ssh-publickey",
            "workstation_name": "WS-014",
            "username": "ids_admin"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0007",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:15:00Z",
        "event_type": "process_creation",
        "event_id": "EVT-1007",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "root",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "sshd",
        "parent_process_name": "sshd",
        "parent_process_id": "912",
        "message": "Process sshd (PID 7810) spawned by sshd (PID 912) on IDS-SENSOR-01 (sshd: ids_admin [priv])",
        "sequence": 7,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7810,
            "parent_process_id": "912",
            "command_line": "sshd: ids_admin [priv]",
            "subject_user_name": "root"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0008",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:15:05Z",
        "event_type": "process_creation",
        "event_id": "EVT-1008",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "bash",
        "parent_process_name": "sshd",
        "parent_process_id": "7810",
        "message": "Process bash (PID 7820) spawned by sshd (PID 7810) on IDS-SENSOR-01 (-bash)",
        "sequence": 8,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7820,
            "parent_process_id": "7810",
            "command_line": "-bash",
            "subject_user_name": "ids_admin"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0009",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:15:20Z",
        "event_type": "process_creation",
        "event_id": "EVT-1009",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "whoami",
        "parent_process_name": "bash",
        "parent_process_id": "7820",
        "message": "Process whoami (PID 7830) spawned by bash (PID 7820) on IDS-SENSOR-01 (whoami)",
        "sequence": 9,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7830,
            "parent_process_id": "7820",
            "command_line": "whoami",
            "subject_user_name": "ids_admin"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0010",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:15:35Z",
        "event_type": "process_creation",
        "event_id": "EVT-1010",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "id",
        "parent_process_name": "bash",
        "parent_process_id": "7820",
        "message": "Process id (PID 7835) spawned by bash (PID 7820) on IDS-SENSOR-01 (id)",
        "sequence": 10,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7835,
            "parent_process_id": "7820",
            "command_line": "id",
            "subject_user_name": "ids_admin"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0011",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:15:50Z",
        "event_type": "process_creation",
        "event_id": "EVT-1011",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "uname",
        "parent_process_name": "bash",
        "parent_process_id": "7820",
        "message": "Process uname (PID 7840) spawned by bash (PID 7820) on IDS-SENSOR-01 (uname -a)",
        "sequence": 11,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7840,
            "parent_process_id": "7820",
            "command_line": "uname -a",
            "subject_user_name": "ids_admin"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0012",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:16:05Z",
        "event_type": "process_creation",
        "event_id": "EVT-1012",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "ls",
        "parent_process_name": "bash",
        "parent_process_id": "7820",
        "message": "Process ls (PID 7845) spawned by bash (PID 7820) on IDS-SENSOR-01 (ls -la /etc/suricata/rules/)",
        "sequence": 12,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7845,
            "parent_process_id": "7820",
            "command_line": "ls -la /etc/suricata/rules/",
            "subject_user_name": "ids_admin"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0013",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:16:20Z",
        "event_type": "file_event",
        "event_id": "EVT-1013",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "bash",
        "parent_process_name": None,
        "parent_process_id": None,
        "message": "File read /etc/suricata/suricata.yaml by bash (PID 7820) on IDS-SENSOR-01",
        "sequence": 13,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7820,
            "file_path": "/etc/suricata/suricata.yaml",
            "action": "access"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0014",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:16:30Z",
        "event_type": "process_creation",
        "event_id": "EVT-1014",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "grep",
        "parent_process_name": "bash",
        "parent_process_id": "7820",
        "message": "Process grep (PID 7890) spawned by bash (PID 7820) on IDS-SENSOR-01 (grep -rn 2018932 /var/lib/suricata/rules/)",
        "sequence": 14,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7890,
            "parent_process_id": "7820",
            "command_line": "grep -rn 2018932 /var/lib/suricata/rules/",
            "subject_user_name": "ids_admin"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0015",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:16:45Z",
        "event_type": "file_event",
        "event_id": "EVT-1015",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "bash",
        "parent_process_name": None,
        "parent_process_id": None,
        "message": "File modify /etc/suricata/rules/disable.conf by bash (PID 7820) on IDS-SENSOR-01",
        "sequence": 15,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7820,
            "file_path": "/etc/suricata/rules/disable.conf",
            "action": "modify"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0016",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:17:15Z",
        "event_type": "process_creation",
        "event_id": "EVT-1016",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "sed",
        "parent_process_name": "bash",
        "parent_process_id": "7820",
        "message": "Process sed (PID 7910) spawned by bash (PID 7820) on IDS-SENSOR-01 (sed -i s/^alert/#alert/ /etc/suricata/rules/suricata.rules -e /2018932/)",
        "sequence": 16,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7910,
            "parent_process_id": "7820",
            "command_line": "sed -i s/^alert/#alert/ /etc/suricata/rules/suricata.rules -e /2018932/",
            "subject_user_name": "ids_admin"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0017",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:17:40Z",
        "event_type": "file_event",
        "event_id": "EVT-1017",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "bash",
        "parent_process_name": None,
        "parent_process_id": None,
        "message": "File modify /etc/suricata/threshold.config by bash (PID 7820) on IDS-SENSOR-01 (suppress gen_id 1, sig_id 2024101, track by_src, ip 10.20.2.0/24)",
        "sequence": 17,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7820,
            "file_path": "/etc/suricata/threshold.config",
            "action": "modify"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0018",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:18:00Z",
        "event_type": "process_creation",
        "event_id": "EVT-1018",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "systemctl",
        "parent_process_name": "bash",
        "parent_process_id": "7820",
        "message": "Process systemctl (PID 7950) spawned by bash (PID 7820) on IDS-SENSOR-01 (sudo systemctl reload suricata.service)",
        "sequence": 18,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7950,
            "parent_process_id": "7820",
            "command_line": "sudo systemctl reload suricata.service",
            "subject_user_name": "ids_admin"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0019",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:18:10Z",
        "event_type": "process_creation",
        "event_id": "EVT-1019",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "ids_admin",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "suricatasc",
        "parent_process_name": "bash",
        "parent_process_id": "7820",
        "message": "Process suricatasc (PID 7970) spawned by bash (PID 7820) on IDS-SENSOR-01 (suricatasc -c reload-rules)",
        "sequence": 19,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7970,
            "parent_process_id": "7820",
            "command_line": "suricatasc -c reload-rules",
            "subject_user_name": "ids_admin"
        }
    },
    {
        "id": "SOC-IDS-001-PHASE-02-0020",
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-02",
        "timestamp": "2026-11-18T09:18:15Z",
        "event_type": "file_event",
        "event_id": "EVT-1020",
        "severity": "low",
        "hostname": "IDS-SENSOR-01",
        "username": "root",
        "source_ip": None,
        "destination_ip": None,
        "process_name": "suricatasc",
        "parent_process_name": None,
        "parent_process_id": None,
        "message": "File modify /var/log/suricata/suricata.log with rule reload status message",
        "sequence": 20,
        "data": {
            "host": "IDS-SENSOR-01",
            "process_id": 7970,
            "file_path": "/var/log/suricata/suricata.log",
            "action": "modify"
        }
    }
]


def generate_ids_phase2(base_dir: Optional[Path] = None) -> int:
    """
    Generate SOC-IDS-001 Phase 2 configuration, telemetry logs, and evaluation artifacts.
    Callable with zero side effects on import.
    """
    if base_dir is None:
        base_dir = Path(__file__).resolve().parent.parent.parent

    scenario_dir = base_dir / "scenarios" / SCENARIO_ID
    output_dir = base_dir / "output" / SCENARIO_ID

    scenario_dir.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"=== SOC Arena Event Generation Pipeline (Dedicated) ===")
    print(f"Scenario:     {SCENARIO_ID} (Phase 2 Scored Assessment)")
    print(f"Target Count: 20 events")
    print(f"Host:         WS-014 -> IDS-SENSOR-01")

    # Prefer loading from phases/SOC-IDS-001-PHASE-02.json if available
    phase_file = scenario_dir / "phases" / "SOC-IDS-001-PHASE-02.json"
    if phase_file.exists():
        try:
            p2_data = json.loads(phase_file.read_text(encoding="utf-8"))
            events_raw = p2_data.get("events", EMBEDDED_EVENTS)
        except Exception:
            events_raw = EMBEDDED_EVENTS
    else:
        events_raw = EMBEDDED_EVENTS

    # 1. Write scenario configuration files
    (scenario_dir / "scenario.json").write_text(json.dumps(SCENARIO_META, indent=2), encoding="utf-8")
    (scenario_dir / "questions.json").write_text(json.dumps(QUESTIONS, indent=2), encoding="utf-8")
    (scenario_dir / "hints.json").write_text(json.dumps(HINTS, indent=2), encoding="utf-8")
    (scenario_dir / "evidence_selectors.json").write_text(json.dumps(EVIDENCE_SELECTORS, indent=2), encoding="utf-8")
    (scenario_dir / "scenario_config.json").write_text(json.dumps(SCENARIO_CONFIG, indent=2), encoding="utf-8")
    print(f"[OK] Wrote scenario configuration files to {scenario_dir}")

    # 2. Prepare phase-02.json format
    t0 = datetime.fromisoformat(events_raw[0]["timestamp"].replace("Z", "+00:00"))
    phase_events = []
    for ev in events_raw:
        t_ev = datetime.fromisoformat(ev["timestamp"].replace("Z", "+00:00"))
        offset_sec = round((t_ev - t0).total_seconds(), 4)
        pe = {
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
            "data": ev["data"]
        }
        phase_events.append(pe)

    phase_plan = {
        "scenario_id": SCENARIO_ID,
        "phase_id": PHASE_ID,
        "phase_name": "Direct Access & Compromise of IDS",
        "hostname": "IDS-SENSOR-01",
        "source_ip": "10.20.1.14",
        "destination_ip": "10.20.1.50",
        "events": phase_events
    }

    # 3. Normalized evaluator format
    normalized_events = normalize_events_for_evaluator(events_raw, default_host="IDS-SENSOR-01")

    # 4. Report
    report = {
        "scenario_id": SCENARIO_ID,
        "phase_id": PHASE_ID,
        "generated_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "total_events": len(events_raw),
        "hosts": ["WS-014", "IDS-SENSOR-01"],
        "phase_artifacts": [
            "events.jsonl",
            "phase-02.json",
            "evaluator_events.json",
            "phase-02-investigation.json"
        ]
    }

    # 5. Write Phase 2 specific files
    phase_events_path = output_dir / "phase-02-events.jsonl"
    with open(phase_events_path, "w", encoding="utf-8") as f:
        for ev in events_raw:
            f.write(json.dumps(ev) + "\n")

    (output_dir / "phase-02.json").write_text(json.dumps(phase_plan, indent=2), encoding="utf-8")
    (output_dir / "phase-02-evaluator_events.json").write_text(json.dumps(normalized_events, indent=2), encoding="utf-8")
    (output_dir / "phase-02-generation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (output_dir / "generation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    # 6. Default compatibility files for validators and backend ingestion
    (output_dir / "events.jsonl").write_text(phase_events_path.read_text(encoding="utf-8"), encoding="utf-8")
    (output_dir / "evaluator_events.json").write_text((output_dir / "phase-02-evaluator_events.json").read_text(encoding="utf-8"), encoding="utf-8")

    # 7. Integration wrappers
    integration_payload = {
        "scenario_id": SCENARIO_ID,
        "phase_id": PHASE_ID,
        "phase": 2,
        "source_question_prompt": "Investigate direct access to IDS-SENSOR-01, identify alert suppression changes in /etc/suricata/threshold.config, and trace the rule reload command executed on the sensor.",
        "exit_gate": "Identification of threshold.config modification and suricatasc rule reload execution verified",
        "telemetry_dataset_classification": "Defensive Synthetic Telemetry",
        "logs": events_raw
    }
    (output_dir / "SOC-IDS-001-phase-02.json").write_text(json.dumps(integration_payload, indent=2), encoding="utf-8")
    (output_dir / "phase-02-investigation.json").write_text(json.dumps(integration_payload, indent=2), encoding="utf-8")

    # Remove any old contradictory phase-01.json if it exists in SOC-IDS-001
    old_p1 = output_dir / "phase-01.json"
    if old_p1.exists():
        old_p1.unlink()

    print(f"[OK] Wrote Phase 2 output files to {output_dir} ({len(events_raw)} events):")
    print("  - phase-02-events.jsonl")
    print("  - phase-02.json")
    print("  - phase-02-evaluator_events.json")
    print("  - phase-02-generation_report.json")
    print("  - generation_report.json")
    print("  - events.jsonl")
    print("  - evaluator_events.json")
    print("  - SOC-IDS-001-phase-02.json")
    print("  - phase-02-investigation.json")
    print("Generation completed successfully.\n")
    return 0
