"""
tests/test_event_schema.py - Backend ingestion schema compliance and validation tests.
"""

import sys
import json
from pathlib import Path
import pytest
import jsonschema

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from simulation.event_generator import EventGenerator


@pytest.fixture
def schema():
    schema_path = PROJECT_ROOT / "config" / "event_schema.json"
    with schema_path.open("r", encoding="utf-8") as f:
        return json.load(f)


class TestEventSchema:
    @pytest.mark.parametrize("scenario_id", ["SOC-TEST-001", "SOC-AI-001", "SOC-WEB-001"])
    def test_generated_events_comply_with_schema(self, schema, scenario_id):
        cfg_path = PROJECT_ROOT / "scenarios" / scenario_id / "scenario_config.json"
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        gen = EventGenerator(scenario_config=cfg)
        events = gen.generate()
        for evt in events:
            jsonschema.validate(instance=evt.to_dict(), schema=schema)

    def test_missing_required_field_rejected(self, schema):
        invalid_evt = {
            "id": "SOC-TEST-001-PHASE-01-0001",
            "event_id": "EVT-1001",
            "timestamp": "2026-11-07T08:00:00Z",
        }
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=invalid_evt, schema=schema)

    def test_invalid_pid_rejected(self, schema):
        """PIDs must be positive integers (minimum 1)."""
        invalid_evt = {
            "id": "SOC-TEST-001-PHASE-01-0001",
            "scenario_id": "SOC-TEST-001",
            "phase_id": "PHASE-01",
            "event_id": "EVT-1001",
            "timestamp": "2026-11-07T08:00:00Z",
            "event_type": "process_creation",
            "hostname": "WS-014",
            "username": "analyst-user",
            "process_name": "cmd.exe",
            "parent_process_name": "explorer.exe",
            "parent_process_id": "1120",
            "message": "Process cmd.exe started",
            "sequence": 1,
            "data": {
                "host": "WS-014",
                "channel": "Security",
                "event_source": "Microsoft-Windows-Security-Auditing",
                "process_id": -10,
                "command_line": "cmd.exe",
            },
        }
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=invalid_evt, schema=schema)

    def test_zero_pid_rejected(self, schema):
        """User process PIDs cannot be 0."""
        invalid_evt = {
            "id": "SOC-TEST-001-PHASE-01-0001",
            "scenario_id": "SOC-TEST-001",
            "phase_id": "PHASE-01",
            "event_id": "EVT-1001",
            "timestamp": "2026-11-07T08:00:00Z",
            "event_type": "process_creation",
            "hostname": "WS-014",
            "username": "analyst-user",
            "process_name": "cmd.exe",
            "parent_process_name": "explorer.exe",
            "parent_process_id": "1120",
            "message": "Process cmd.exe started",
            "sequence": 1,
            "data": {
                "host": "WS-014",
                "channel": "Security",
                "event_source": "Microsoft-Windows-Security-Auditing",
                "process_id": 0,
                "command_line": "cmd.exe",
            },
        }
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=invalid_evt, schema=schema)

    def test_invalid_timestamp_rejected(self, schema):
        invalid_evt = {
            "id": "SOC-TEST-001-PHASE-01-0001",
            "scenario_id": "SOC-TEST-001",
            "phase_id": "PHASE-01",
            "event_id": "EVT-1001",
            "timestamp": "2026/11/07 08:00:00",
            "event_type": "process_creation",
            "hostname": "WS-014",
            "username": "analyst-user",
            "process_name": "cmd.exe",
            "parent_process_name": "explorer.exe",
            "parent_process_id": "1120",
            "message": "Process cmd.exe started",
            "sequence": 1,
            "data": {
                "host": "WS-014",
                "process_id": 2200,
                "command_line": "cmd.exe",
            },
        }
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=invalid_evt, schema=schema)

    def test_invalid_event_id_rejected(self, schema):
        invalid_evt = {
            "id": "SOC-TEST-001-PHASE-01-0001",
            "scenario_id": "SOC-TEST-001",
            "phase_id": "PHASE-01",
            "event_id": "INVALID-1",
            "timestamp": "2026-11-07T08:00:00Z",
            "event_type": "process_creation",
            "hostname": "WS-014",
            "username": "analyst-user",
            "process_name": "cmd.exe",
            "parent_process_name": "explorer.exe",
            "parent_process_id": "1120",
            "message": "Process cmd.exe started",
            "sequence": 1,
            "data": {
                "host": "WS-014",
                "process_id": 2200,
                "command_line": "cmd.exe",
            },
        }
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=invalid_evt, schema=schema)

    def test_network_event_schema_validation(self, schema):
        net_evt = {
            "id": "SOC-TEST-001-PHASE-01-0011",
            "scenario_id": "SOC-TEST-001",
            "phase_id": "PHASE-01",
            "event_id": "EVT-1011",
            "timestamp": "2026-11-07T08:02:44Z",
            "event_type": "network_connection",
            "severity": "medium",
            "hostname": "WS-014",
            "username": "analyst-user",
            "source_ip": "192.168.1.14",
            "destination_ip": "192.168.1.50",
            "process_name": "powershell.exe",
            "message": "Network TCP outbound powershell.exe 192.168.1.14:50561 -> 192.168.1.50:80",
            "sequence": 11,
            "data": {
                "host": "WS-014",
                "channel": "Microsoft-Windows-Sysmon/Operational",
                "event_source": "Microsoft-Windows-Sysmon",
                "process_id": 4500,
                "source_port": 50561,
                "destination_port": 80,
                "protocol": "TCP",
                "direction": "outbound",
                "event_code": "3",
            },
        }
        jsonschema.validate(instance=net_evt, schema=schema)

    def test_auth_event_schema_validation(self, schema):
        auth_evt = {
            "id": "SOC-TEST-001-PHASE-01-0001",
            "scenario_id": "SOC-TEST-001",
            "phase_id": "PHASE-01",
            "event_id": "EVT-1001",
            "timestamp": "2026-11-07T08:00:00Z",
            "event_type": "authentication",
            "severity": "low",
            "hostname": "WS-014",
            "username": "analyst-user",
            "source_ip": "-",
            "message": "Authentication event 4624 for analyst-user on WS-014",
            "sequence": 1,
            "data": {
                "host": "WS-014",
                "channel": "Security",
                "event_source": "Microsoft-Windows-Security-Auditing",
                "logon_type": 2,
                "auth_package": "Negotiate",
                "workstation_name": "WS-014",
                "event_code": "4624",
            },
        }
        jsonschema.validate(instance=auth_evt, schema=schema)

    def test_file_event_schema_validation(self, schema):
        file_evt = {
            "id": "SOC-TEST-001-PHASE-01-0012",
            "scenario_id": "SOC-TEST-001",
            "phase_id": "PHASE-01",
            "event_id": "EVT-1012",
            "timestamp": "2026-11-07T08:02:46Z",
            "event_type": "file_event",
            "severity": "high",
            "hostname": "WS-014",
            "username": "analyst-user",
            "process_name": "powershell.exe",
            "message": "File create on C:\\ProgramData\\update.ps1",
            "sequence": 12,
            "data": {
                "host": "WS-014",
                "channel": "Microsoft-Windows-Sysmon/Operational",
                "event_source": "Microsoft-Windows-Sysmon",
                "process_id": 4500,
                "file_path": "C:\\ProgramData\\update.ps1",
                "action": "create",
                "event_code": "11",
            },
        }
        jsonschema.validate(instance=file_evt, schema=schema)

    def test_scheduled_task_event_schema_validation(self, schema):
        task_4698_evt = {
            "id": "SOC-TEST-001-PHASE-01-0015",
            "scenario_id": "SOC-TEST-001",
            "phase_id": "PHASE-01",
            "event_id": "EVT-1015",
            "timestamp": "2026-11-07T08:04:12Z",
            "event_type": "scheduled_task",
            "severity": "medium",
            "hostname": "WS-014",
            "username": "analyst-user",
            "message": "Scheduled task \\SecurityCheck (Event 4698)",
            "sequence": 15,
            "data": {
                "host": "WS-014",
                "subject_user_name": "analyst-user",
                "subject_user_sid": "S-1-5-21-2947285623-3829104857-1948291048-1001",
                "channel": "Security",
                "event_source": "Microsoft-Windows-Security-Auditing",
                "task_name": "\\SecurityCheck",
                "task_content": "<Task><Triggers><TimeTrigger><StartBoundary>2026-11-07T08:19:00Z</StartBoundary><Repetition><Interval>PT15M</Interval></Repetition></TimeTrigger></Triggers><Actions><Exec><Command>powershell.exe</Command></Exec></Actions></Task>",
                "normalized_action": "powershell.exe -W Hidden -File C:\\ProgramData\\update.ps1",
                "normalized_schedule_interval": "PT15M",
                "event_code": "4698",
            },
        }
        jsonschema.validate(instance=task_4698_evt, schema=schema)

        task_200_evt = {
            "id": "SOC-TEST-001-PHASE-01-0018",
            "scenario_id": "SOC-TEST-001",
            "phase_id": "PHASE-01",
            "event_id": "EVT-1018",
            "timestamp": "2026-11-07T08:19:14Z",
            "event_type": "scheduled_task",
            "severity": "medium",
            "hostname": "WS-014",
            "username": "analyst-user",
            "message": "Scheduled task \\SecurityCheck (Event 200)",
            "sequence": 18,
            "data": {
                "host": "WS-014",
                "channel": "Microsoft-Windows-TaskScheduler/Operational",
                "event_source": "Microsoft-Windows-TaskScheduler",
                "task_name": "\\SecurityCheck",
                "task_instance_id": "{690F9553-098C-48D6-9FAA-B3A07FB2C007}",
                "action_name": "powershell.exe",
                "arguments": "-W Hidden -File C:\\ProgramData\\update.ps1",
                "event_code": "200",
            },
        }
        jsonschema.validate(instance=task_200_evt, schema=schema)

    def test_icmp_with_destination_port_rejected(self, schema):
        """ICMP network_connection events must not carry destination_port."""
        bad_icmp = {
            "id": "SOC-WEB-001-PHASE-01-0012",
            "scenario_id": "SOC-WEB-001",
            "phase_id": "PHASE-01",
            "event_id": "EVT-1012",
            "timestamp": "2026-11-09T15:39:56Z",
            "event_type": "network_connection",
            "severity": "low",
            "hostname": "WEB-SRV-01",
            "username": "www-data",
            "source_ip": "10.20.1.15",
            "destination_ip": "127.0.0.1",
            "process_name": "apache2",
            "message": "ICMP echo request",
            "sequence": 12,
            "data": {
                "host": "WEB-SRV-01",
                "process_id": 1102,
                "protocol": "ICMP",
                "destination_port": 0,
                "icmp_type": 8,
                "icmp_code": 0,
            },
        }
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=bad_icmp, schema=schema)

    def test_icmp_without_destination_port_accepted(self, schema):
        """Valid ICMP network_connection uses icmp_type and icmp_code without destination_port."""
        good_icmp = {
            "id": "SOC-WEB-001-PHASE-01-0012",
            "scenario_id": "SOC-WEB-001",
            "phase_id": "PHASE-01",
            "event_id": "EVT-1012",
            "timestamp": "2026-11-09T15:39:56Z",
            "event_type": "network_connection",
            "severity": "low",
            "hostname": "WEB-SRV-01",
            "username": "www-data",
            "source_ip": "10.20.1.15",
            "destination_ip": "127.0.0.1",
            "process_name": "apache2",
            "message": "ICMP echo request (type 8, code 0)",
            "sequence": 12,
            "data": {
                "host": "WEB-SRV-01",
                "process_id": 1102,
                "protocol": "ICMP",
                "icmp_type": 8,
                "icmp_code": 0,
            },
        }
        jsonschema.validate(instance=good_icmp, schema=schema)

    @pytest.mark.parametrize("bad_type", ["custom_exploit", "attacker_beacon"])
    def test_forbidden_event_types_rejected(self, schema, bad_type):
        """Attack-identifying event_type names must be rejected by schema."""
        bad_evt = {
            "id": "SOC-AI-001-PHASE-01-0001",
            "scenario_id": "SOC-AI-001",
            "phase_id": "PHASE-01",
            "event_id": "EVT-1001",
            "timestamp": "2026-11-10T10:00:00Z",
            "event_type": bad_type,
            "hostname": "AI-AGENT-NODE01",
            "source_ip": "198.51.100.45",
            "destination_ip": "172.17.0.5",
            "message": "API request",
            "sequence": 1,
            "data": {
                "host": "AI-AGENT-NODE01",
                "src_ip": "198.51.100.45",
                "user_agent": "Python-urllib/3.10",
                "destination_domain": "drop-relay.example",
            },
        }
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(instance=bad_evt, schema=schema)

    @pytest.mark.parametrize("scenario_id", ["SOC-TEST-001", "SOC-AI-001", "SOC-WEB-001"])
    def test_hints_file_present_and_string_array_schema(self, scenario_id):
        """Every scenario must include hints.json mapping question IDs to arrays of strings."""
        hint_schema = {
            "$schema": "http://json-schema.org/draft-07/schema#",
            "type": "object",
            "additionalProperties": {"type": "array", "items": {"type": "string"}},
        }
        hints_path = PROJECT_ROOT / "scenarios" / scenario_id / "hints.json"
        assert hints_path.exists(), f"Missing hints.json for {scenario_id}"
        hints_data = json.loads(hints_path.read_text(encoding="utf-8-sig"))
        jsonschema.validate(instance=hints_data, schema=hint_schema)

    def test_investigation_clues_do_not_leak_answers(self):
        """AI prompt_text and WEB POST payload must not spell out exact answers directly."""
        ai_cfg = json.loads((PROJECT_ROOT / "scenarios" / "SOC-AI-001" / "scenario_config.json").read_text(encoding="utf-8"))
        ai_events = [e.to_dict() for e in EventGenerator(scenario_config=ai_cfg).generate()]
        prompt_evt = [e for e in ai_events if e["event_type"] == "participant_stream_event"][0]
        prompt_text = prompt_evt["data"].get("prompt_text", "")
        assert "203.0.113.45" not in prompt_text
        assert "CustomAI-Bot" not in prompt_text
        assert "notes-relay.external.example" not in prompt_text

        web_cfg = json.loads((PROJECT_ROOT / "scenarios" / "SOC-WEB-001" / "scenario_config.json").read_text(encoding="utf-8"))
        web_events = [e.to_dict() for e in EventGenerator(scenario_config=web_cfg).generate()]
        post_evt = [e for e in web_events if e["event_type"] == "web_access" and e["data"].get("method") == "POST"][0]
        assert ";whoami" not in json.dumps(post_evt)
