"""
noise_generator.py - Generates realistic benign workstation telemetry.
Simulates authentication, process lineage, background network connections, and system services
with authentic channel, event-source, Sysmon process GUIDs, and standardized interactive logon fields.
"""

from __future__ import annotations
import random
from typing import Dict, Any, List

from .guid_utils import generate_deterministic_guid


class NoiseGenerator:
    """Provides realistic background telemetry for enterprise Windows endpoints."""

    def __init__(
        self,
        host: str = "WS-014",
        username: str = "analyst-user",
        host_ip: str = "192.168.1.14",
        seed: int = 42,
    ):
        self.host = host
        self.username = username
        self.host_ip = host_ip
        self.seed = seed
        self.rng = random.Random(seed)
        self.user_sid = "S-1-5-21-2947285623-3829104857-1948291048-1001"

    def get_benign_telemetry(self, count: int = 7) -> List[Dict[str, Any]]:
        """
        Generates realistic benign activity establishing:
          - User interactive authentication (Event 4624 with standard source_ip '-' for local console logon)
          - Core background services (Task Scheduler svchost.exe PID 1044)
          - User desktop session initialization (explorer.exe PID 1120)
          - Standard workplace applications (Chrome, Notepad, VS Code, Slack, Calc)
          - Correlated benign HTTPS network telemetry (Sysmon Event ID 3)
        """
        chrome_port = 52000 + self.rng.randint(100, 2000)
        slack_port = 54000 + self.rng.randint(100, 2000)
        chrome_guid = generate_deterministic_guid(self.seed, "process", "chrome_2840")

        # Essential session baseline (must always be present to establish parent-child lineage)
        baseline = [
            # 1. Interactive Successful Console Logon (Windows Security Event 4624)
            # Source IP for local console interactive logon (LogonType 2) is '-'
            {
                "event_type": "authentication",
                "host": self.host,
                "username": self.username,
                "channel": "Security",
                "event_source": "Microsoft-Windows-Security-Auditing",
                "logon_type": 2,  # Interactive logon
                "auth_package": "Negotiate",
                "workstation_name": self.host,
                "source_ip": "-",  # Standard Windows value for local console logon
                "event_code": "4624",
                "time_offset_seconds": 0,
            },
            # 2. Task Scheduler service initialization (svchost.exe PID 1044 spawned by services.exe PID 640)
            {
                "event_type": "process_creation",
                "host": self.host,
                "username": "SYSTEM",
                "subject_user_name": "SYSTEM",
                "target_user_name": "SYSTEM",
                "subject_domain_name": "NT AUTHORITY",
                "subject_logon_id": "0x3E7",
                "subject_user_sid": "S-1-5-18",
                "channel": "Security",
                "event_source": "Microsoft-Windows-Security-Auditing",
                "process_name": "svchost.exe",
                "process_id": 1044,
                "parent_process_name": "services.exe",
                "parent_process_id": 640,
                "command_line": "C:\\Windows\\system32\\svchost.exe -k netsvcs -s Schedule",
                "event_code": "4688",
                "time_offset_seconds": 5,
            },
            # 3. User desktop shell initialization (explorer.exe PID 1120 spawned by userinit.exe PID 1080)
            {
                "event_type": "process_creation",
                "host": self.host,
                "username": self.username,
                "subject_user_name": self.username,
                "target_user_name": self.username,
                "subject_domain_name": self.host,
                "subject_logon_id": "0x14A2B",
                "subject_user_sid": self.user_sid,
                "channel": "Security",
                "event_source": "Microsoft-Windows-Security-Auditing",
                "process_name": "explorer.exe",
                "process_id": 1120,
                "parent_process_name": "userinit.exe",
                "parent_process_id": 1080,
                "command_line": "C:\\Windows\\explorer.exe",
                "event_code": "4688",
                "time_offset_seconds": 15,
            },
        ]

        # Routine benign activities that can scale up to meet required counts
        routine_pool = [
            # 4. Chrome browser launched by user (Security Event ID 4688)
            {
                "event_type": "process_creation",
                "host": self.host,
                "username": self.username,
                "subject_user_name": self.username,
                "target_user_name": self.username,
                "subject_domain_name": self.host,
                "subject_logon_id": "0x14A2B",
                "subject_user_sid": self.user_sid,
                "channel": "Security",
                "event_source": "Microsoft-Windows-Security-Auditing",
                "process_name": "chrome.exe",
                "process_id": 2840,
                "parent_process_name": "explorer.exe",
                "parent_process_id": 1120,
                "command_line": "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe --profile-directory=Default",
                "event_code": "4688",
                "time_offset_seconds": 45,
            },
            # 4b. Corresponding Sysmon Event ID 1 (Process Creation) with ProcessGuid for Chrome PID 2840
            {
                "event_type": "sysmon_process_create",
                "host": self.host,
                "username": self.username,
                "channel": "Microsoft-Windows-Sysmon/Operational",
                "event_source": "Microsoft-Windows-Sysmon",
                "process_name": "chrome.exe",
                "process_id": 2840,
                "process_guid": chrome_guid,
                "parent_process_name": "explorer.exe",
                "parent_process_id": 1120,
                "command_line": "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe --profile-directory=Default",
                "event_code": "1",
                "time_offset_seconds": 45,
            },
            # 5. Chrome HTTPS connection to web service (Sysmon Event ID 3)
            {
                "event_type": "network_connection",
                "host": self.host,
                "username": self.username,
                "channel": "Microsoft-Windows-Sysmon/Operational",
                "event_source": "Microsoft-Windows-Sysmon",
                "process_name": "chrome.exe",
                "process_id": 2840,
                "process_guid": chrome_guid,
                "source_ip": self.host_ip,
                "source_port": chrome_port,
                "destination_ip": "142.250.190.46",
                "destination_port": 443,
                "protocol": "TCP",
                "direction": "outbound",
                "event_code": "3",
                "time_offset_seconds": 52,
            },
            # 6. Notepad opened by user
            {
                "event_type": "process_creation",
                "host": self.host,
                "username": self.username,
                "subject_user_name": self.username,
                "target_user_name": self.username,
                "subject_domain_name": self.host,
                "subject_logon_id": "0x14A2B",
                "subject_user_sid": self.user_sid,
                "channel": "Security",
                "event_source": "Microsoft-Windows-Security-Auditing",
                "process_name": "notepad.exe",
                "process_id": 3100,
                "parent_process_name": "explorer.exe",
                "parent_process_id": 1120,
                "command_line": f"C:\\Windows\\System32\\notepad.exe C:\\Users\\{self.username}\\Documents\\notes.txt",
                "event_code": "4688",
                "time_offset_seconds": 80,
            },
            # 7. VS Code developer environment launched
            {
                "event_type": "process_creation",
                "host": self.host,
                "username": self.username,
                "subject_user_name": self.username,
                "target_user_name": self.username,
                "subject_domain_name": self.host,
                "subject_logon_id": "0x14A2B",
                "subject_user_sid": self.user_sid,
                "channel": "Security",
                "event_source": "Microsoft-Windows-Security-Auditing",
                "process_name": "code.exe",
                "process_id": 3420,
                "parent_process_name": "explorer.exe",
                "parent_process_id": 1120,
                "command_line": f"C:\\Users\\{self.username}\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe",
                "event_code": "4688",
                "time_offset_seconds": 500,
            },
            # 8. Calculator opened by user (interactive foreground app around execution window)
            {
                "event_type": "process_creation",
                "host": self.host,
                "username": self.username,
                "subject_user_name": self.username,
                "target_user_name": self.username,
                "subject_domain_name": self.host,
                "subject_logon_id": "0x14A2B",
                "subject_user_sid": self.user_sid,
                "channel": "Security",
                "event_source": "Microsoft-Windows-Security-Auditing",
                "process_name": "calc.exe",
                "process_id": 2540,
                "parent_process_name": "explorer.exe",
                "parent_process_id": 1120,
                "command_line": "C:\\Windows\\System32\\calc.exe",
                "event_code": "4688",
                "time_offset_seconds": 145,
            },
            # 9. Slack enterprise messenger opened
            {
                "event_type": "process_creation",
                "host": self.host,
                "username": self.username,
                "subject_user_name": self.username,
                "target_user_name": self.username,
                "subject_domain_name": self.host,
                "subject_logon_id": "0x14A2B",
                "subject_user_sid": self.user_sid,
                "channel": "Security",
                "event_source": "Microsoft-Windows-Security-Auditing",
                "process_name": "slack.exe",
                "process_id": 3652,
                "parent_process_name": "explorer.exe",
                "parent_process_id": 1120,
                "command_line": f"C:\\Users\\{self.username}\\AppData\\Local\\slack\\slack.exe",
                "event_code": "4688",
                "time_offset_seconds": 720,
            },
            # 10. Slack HTTPS outbound sync (Sysmon Event ID 3)
            {
                "event_type": "network_connection",
                "host": self.host,
                "username": self.username,
                "channel": "Microsoft-Windows-Sysmon/Operational",
                "event_source": "Microsoft-Windows-Sysmon",
                "process_name": "slack.exe",
                "process_id": 3652,
                "source_ip": self.host_ip,
                "source_port": slack_port,
                "destination_ip": "44.234.184.148",
                "destination_port": 443,
                "protocol": "TCP",
                "direction": "outbound",
                "event_code": "3",
                "time_offset_seconds": 735,
            },
        ]

        if count <= len(baseline):
            return baseline[:count]

        needed_from_routine = count - len(baseline)
        selected_routine = routine_pool[:needed_from_routine]
        return baseline + selected_routine
