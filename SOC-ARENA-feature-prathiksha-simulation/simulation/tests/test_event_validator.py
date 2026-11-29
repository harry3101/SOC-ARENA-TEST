"""
tests/test_event_validator.py - Comprehensive unit and negative tests for validate_events.py rules
across SOC-TEST-001, SOC-AI-001, and SOC-WEB-001.
"""

import sys
import json
import re
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from validate_events import validate_events


@pytest.fixture
def valid_events_file():
    return PROJECT_ROOT / "output" / "SOC-TEST-001" / "events.jsonl"


@pytest.fixture
def schema_file():
    return PROJECT_ROOT / "config" / "event_schema.json"


@pytest.fixture
def settings_file():
    return PROJECT_ROOT / "config" / "settings.yaml"


@pytest.fixture
def scenario_config_file():
    return PROJECT_ROOT / "scenarios" / "SOC-TEST-001" / "scenario_config.json"


class TestEventValidator:
    def test_validator_passes_on_valid_dataset(self, valid_events_file, schema_file, settings_file, scenario_config_file):
        """Standard valid generated events must pass validation cleanly."""
        assert validate_events(valid_events_file, schema_file, settings_file, scenario_config_file) is True

    @pytest.mark.parametrize("scenario_id", ["SOC-AI-001", "SOC-WEB-001"])
    def test_validator_passes_on_ai_and_web_scenarios(self, schema_file, settings_file, scenario_id):
        """Generated SOC-AI-001 and SOC-WEB-001 datasets must pass all validation checks cleanly."""
        events_f = PROJECT_ROOT / "output" / scenario_id / "events.jsonl"
        cfg_f = PROJECT_ROOT / "scenarios" / scenario_id / "scenario_config.json"
        assert validate_events(events_f, schema_file, settings_file, cfg_f) is True

    def test_validator_rejects_duplicate_event_ids(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Duplicate event IDs must be caught and rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        ev1 = json.loads(lines[0])
        ev2 = json.loads(lines[1])
        ev2["event_id"] = ev1["event_id"]
        lines[1] = json.dumps(ev2)

        bad_file = tmp_path / "dup_id.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_duplicate_events(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Duplicate identical events must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        lines.append(lines[0])

        bad_file = tmp_path / "dup_event.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_negative_pid(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Negative process IDs must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        ev = json.loads(lines[1])
        ev["data"]["process_id"] = -50
        lines[1] = json.dumps(ev)

        bad_file = tmp_path / "neg_pid.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_invalid_timestamp_order(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Out of order timestamps must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        ev1 = json.loads(lines[0])
        ev2 = json.loads(lines[1])
        ev1["timestamp"], ev2["timestamp"] = ev2["timestamp"], ev1["timestamp"]
        lines[0] = json.dumps(ev1)
        lines[1] = json.dumps(ev2)

        bad_file = tmp_path / "bad_time.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_contradictory_pid_reuse(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Contradictory PID assignments for different executables on the same host must fail."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if ev.get("process_name") == "chrome.exe":
                ev["data"]["process_id"] = 1044
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "pid_conflict.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_unusual_interactive_logon_source_ip(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Interactive logon (LogonType 2) with non-standard source IP must fail."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        ev = json.loads(lines[0])
        ev["source_ip"] = "198.51.100.24"
        lines[0] = json.dumps(ev)

        bad_file = tmp_path / "unusual_ip.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_inconsistent_channel_info(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Security events must not have inconsistent channel or source metadata."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        ev = json.loads(lines[0])
        ev["data"]["channel"] = "Microsoft-Windows-Sysmon/Operational"
        lines[0] = json.dumps(ev)

        bad_file = tmp_path / "bad_channel.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_scheduled_task_interval_violation(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Executing scheduled task before interval must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if ev.get("parent_process_name") == "svchost.exe" and "update.ps1" in ev["data"].get("command_line", ""):
                ev["timestamp"] = "2026-11-07T08:05:10Z"
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "task_timing.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_scenario_evidence(self, valid_events_file, schema_file, settings_file, tmp_path):
        """If mandatory scenario evidence is missing, validator must fail."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        filtered_lines = [l for l in lines if "powershell.exe" not in l]

        bad_file = tmp_path / "no_ps.jsonl"
        bad_file.write_text("\n".join(filtered_lines), encoding="utf-8")

        sc_cfg_path = PROJECT_ROOT / "scenarios" / "SOC-TEST-001" / "scenario_config.json"
        assert validate_events(bad_file, schema_file, settings_file, sc_cfg_path) is False

    def test_validator_rejects_missing_task_xml(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Event 4698 missing TaskContent XML must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4698":
                ev["data"].pop("task_content", None)
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "no_xml.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_subject_details(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Event 4698 missing subject identity details must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4698":
                ev["data"].pop("subject_user_name", None)
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "no_subject.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_mismatched_task_instance_ids(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Mismatched task_instance_id between Event 100 and Event 200 must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "200":
                ev["data"]["task_instance_id"] = "{00000000-0000-0000-0000-000000000000}"
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "bad_task_guid.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_action_names(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Event 200 missing action_name must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "200":
                ev["data"]["action_name"] = ""
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "no_action.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_invalid_host_configuration(self, valid_events_file, schema_file, settings_file, tmp_path):
        """Telemetry with events outside declared scenario hosts must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        ev = json.loads(lines[0])
        ev["hostname"] = "ROGUE-WORKSTATION"
        ev["data"]["host"] = "ROGUE-WORKSTATION"
        lines[0] = json.dumps(ev)

        bad_file = tmp_path / "bad_host.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")

        sc_cfg_path = PROJECT_ROOT / "scenarios" / "SOC-TEST-001" / "scenario_config.json"
        assert validate_events(bad_file, schema_file, settings_file, sc_cfg_path) is False

    def test_validator_rejects_invalid_identity_relationships(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Scheduled task execution target identity mismatch must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if ev.get("parent_process_name") == "svchost.exe" and "update.ps1" in ev["data"].get("command_line", ""):
                ev["data"]["target_user_name"] = "root-admin"
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "bad_identity.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_incorrect_task_execution_ordering(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Event 200 must strictly precede Event 4688; reverse or equal ordering must fail."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        idx_200 = None
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "200":
                idx_200 = i
                break

        assert idx_200 is not None
        ev_200 = json.loads(lines[idx_200])
        ev_200["timestamp"] = "2026-11-07T08:19:20Z"
        lines[idx_200] = json.dumps(ev_200)

        bad_file = tmp_path / "bad_task_order.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_combined_action_name_and_arguments(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Event 200 combining executable and arguments in ActionName must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "200":
                ev["data"]["action_name"] = "powershell.exe -W Hidden -File C:\\ProgramData\\update.ps1"
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "combined_action.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_event_200_arguments(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Event 200 missing arguments must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "200":
                ev["data"].pop("arguments", None)
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "no_args.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_start_boundary(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Event 4698 TaskContent XML missing StartBoundary must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4698":
                xml = ev["data"]["task_content"]
                ev["data"]["task_content"] = re.sub(r"<StartBoundary>[^<]+</StartBoundary>", "", xml)
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "no_sb.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_mismatched_start_boundary_timestamp(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Event 4698 StartBoundary preceding registration timestamp must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4698":
                xml = ev["data"]["task_content"]
                ev["data"]["task_content"] = re.sub(
                    r"<StartBoundary>[^<]+</StartBoundary>",
                    "<StartBoundary>2020-01-01T00:00:00Z</StartBoundary>",
                    xml,
                )
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "bad_sb.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_subject_user_sid(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Event 4698 missing subject_user_sid must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4698":
                ev["data"].pop("subject_user_sid", None)
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "no_sid.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_process_guid_on_security_4688(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Security Event ID 4688 having ProcessGuid must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4688" and ev["data"].get("channel") == "Security":
                ev["data"]["process_guid"] = "{077DA79C-9069-478D-9C52-7744D21AB342}"
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "4688_with_guid.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_sysmon_event_1(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Missing Sysmon Event ID 1 for process creation must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        filtered_lines = [
            l for l in lines
            if str(json.loads(l)["data"].get("event_code")) != "1"
        ]

        bad_file = tmp_path / "no_sysmon_1.jsonl"
        bad_file.write_text("\n".join(filtered_lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_chrome_sysmon_event_1(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Removing Chrome's Sysmon Event ID 1 while retaining Chrome Sysmon Event 3 must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        filtered_lines = [
            l for l in lines
            if not (
                json.loads(l).get("process_name") == "chrome.exe"
                and str(json.loads(l)["data"].get("event_code")) == "1"
            )
        ]

        bad_file = tmp_path / "no_chrome_sysmon_1.jsonl"
        bad_file.write_text("\n".join(filtered_lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_sysmon_process_guid_mismatch(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Sysmon Event 3 network event with mismatched ProcessGuid must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if ev.get("process_name") == "chrome.exe" and str(ev["data"].get("event_code")) == "3":
                ev["data"]["process_guid"] = "{00000000-0000-0000-0000-000000000000}"
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "mismatched_chrome_guid.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_invalid_task_xml_structure(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """TaskContent XML violating Task Scheduler XSD schema must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4698":
                xml = ev["data"]["task_content"]
                ev["data"]["task_content"] = xml.replace("<Triggers>", "<Triggers><InvalidElement>Malformed</InvalidElement>")
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "invalid_xml_xsd.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_triggers_element(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """TaskContent XML missing Triggers element must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4698":
                xml = ev["data"]["task_content"]
                ev["data"]["task_content"] = re.sub(r"<Triggers>.*?</Triggers>", "", xml, flags=re.DOTALL)
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "no_triggers.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_repetition_element(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """TaskContent XML missing Repetition element in TimeTrigger must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4698":
                xml = ev["data"]["task_content"]
                ev["data"]["task_content"] = re.sub(r"<Repetition>.*?</Repetition>", "", xml, flags=re.DOTALL)
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "no_repetition.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_principals_element(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """TaskContent XML missing Principals element must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4698":
                xml = ev["data"]["task_content"]
                ev["data"]["task_content"] = re.sub(r"<Principals>.*?</Principals>", "", xml, flags=re.DOTALL)
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "no_principals.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_actions_element(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """TaskContent XML missing Actions element must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4698":
                xml = ev["data"]["task_content"]
                ev["data"]["task_content"] = re.sub(r"<Actions.*?</Actions>", "", xml, flags=re.DOTALL)
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "no_actions.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_missing_action_command(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """TaskContent XML missing Command element in Exec action must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4698":
                xml = ev["data"]["task_content"]
                ev["data"]["task_content"] = re.sub(r"<Command>[^<]+</Command>", "", xml)
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "no_command.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_task_execution_before_start_boundary(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Task execution occurring before configured StartBoundary must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if str(ev["data"].get("event_code")) == "4698":
                xml = ev["data"]["task_content"]
                ev["data"]["task_content"] = re.sub(
                    r"<StartBoundary>[^<]+</StartBoundary>",
                    "<StartBoundary>2026-11-07T08:30:00Z</StartBoundary>",
                    xml,
                )
                lines[i] = json.dumps(ev)
            elif ev.get("process_name") == "schtasks.exe":
                ev["data"]["command_line"] = ev["data"]["command_line"].replace("/ST 08:19", "/ST 08:30")
                lines[i] = json.dumps(ev)

        bad_file = tmp_path / "exec_before_sb.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_schtasks_missing_st_parameter(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """schtasks.exe command line missing /ST parameter matching StartBoundary must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if ev.get("process_name") == "schtasks.exe":
                ev["data"]["command_line"] = re.sub(r"/ST\s+[0-9]{2}:[0-9]{2}\s+", "", ev["data"]["command_line"])
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "schtasks_no_st.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False

    def test_validator_rejects_duplicate_question_evidence_match(self, schema_file, settings_file, tmp_path):
        """If an evidence selector matches more than 1 event, validator must fail."""
        ai_events_f = PROJECT_ROOT / "output" / "SOC-AI-001" / "events.jsonl"
        ai_cfg_dir = tmp_path / "SOC-AI-001"
        ai_cfg_dir.mkdir(parents=True)
        (ai_cfg_dir / "scenario_config.json").write_text(
            (PROJECT_ROOT / "scenarios" / "SOC-AI-001" / "scenario_config.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (ai_cfg_dir / "evidence_selectors.json").write_text(
            (PROJECT_ROOT / "scenarios" / "SOC-AI-001" / "evidence_selectors.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )

        lines = ai_events_f.read_text(encoding="utf-8").strip().split("\n")
        # Duplicate injection event type on another event with different ID/timestamp
        ev = json.loads(lines[-1])
        ev["event_type"] = "participant_stream_event"
        ev["source_ip"] = "198.51.100.99"
        ev["data"]["src_ip"] = "198.51.100.99"
        ev["data"]["user_agent"] = "curl/8.0"
        lines[-1] = json.dumps(ev)

        bad_file = tmp_path / "dup_selector_ai.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, ai_cfg_dir / "scenario_config.json") is False

    def test_validator_rejects_missing_question_answer_field(self, schema_file, settings_file, tmp_path):
        """If matched evidence event lacks a required answer field, validator must fail."""
        ai_events_f = PROJECT_ROOT / "output" / "SOC-AI-001" / "events.jsonl"
        ai_cfg_dir = tmp_path / "SOC-AI-001"
        ai_cfg_dir.mkdir(parents=True)
        (ai_cfg_dir / "scenario_config.json").write_text(
            (PROJECT_ROOT / "scenarios" / "SOC-AI-001" / "scenario_config.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (ai_cfg_dir / "evidence_selectors.json").write_text(
            (PROJECT_ROOT / "scenarios" / "SOC-AI-001" / "evidence_selectors.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )

        lines = ai_events_f.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if ev.get("event_type") == "participant_stream_event":
                ev["data"].pop("user_agent", None)
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "missing_answer_field.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, ai_cfg_dir / "scenario_config.json") is False

    def test_validator_rejects_attack_conclusion_in_message(self, schema_file, settings_file, tmp_path):
        """Raw logs containing analyst conclusion wording like boundary override must be rejected."""
        ai_events_f = PROJECT_ROOT / "output" / "SOC-AI-001" / "events.jsonl"
        lines = ai_events_f.read_text(encoding="utf-8").strip().split("\n")
        ev = json.loads(lines[0])
        ev["message"] = ev["message"] + " triggered boundary override"
        lines[0] = json.dumps(ev)

        bad_file = tmp_path / "conclusion_leak.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(
            bad_file, schema_file, settings_file,
            PROJECT_ROOT / "scenarios" / "SOC-AI-001" / "scenario_config.json",
        ) is False

    def test_validator_rejects_icmp_destination_port(self, schema_file, settings_file, tmp_path):
        """ICMP events containing destination_port must be rejected."""
        web_events_f = PROJECT_ROOT / "output" / "SOC-WEB-001" / "events.jsonl"
        lines = web_events_f.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if ev.get("event_type") == "network_connection" and ev.get("data", {}).get("protocol") == "ICMP":
                ev["data"]["destination_port"] = 0
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "bad_icmp.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(
            bad_file, schema_file, settings_file,
            PROJECT_ROOT / "scenarios" / "SOC-WEB-001" / "scenario_config.json",
        ) is False

    def test_validator_rejects_empty_sha256_on_nonempty_file(self, schema_file, settings_file, tmp_path):
        """file_event with size > 0 and empty-string SHA-256 hash must fail validation."""
        ai_events_f = PROJECT_ROOT / "output" / "SOC-AI-001" / "events.jsonl"
        lines = ai_events_f.read_text(encoding="utf-8").strip().split("\n")
        for i, line in enumerate(lines):
            ev = json.loads(line)
            if ev.get("event_type") == "file_event":
                ev["data"]["sha256"] = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
                lines[i] = json.dumps(ev)
                break

        bad_file = tmp_path / "empty_hash.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(
            bad_file, schema_file, settings_file,
            PROJECT_ROOT / "scenarios" / "SOC-AI-001" / "scenario_config.json",
        ) is False

    def test_validator_rejects_mismatched_scenario_id(self, valid_events_file, schema_file, settings_file, scenario_config_file, tmp_path):
        """Events whose scenario_id does not match scenario_config.json must be rejected."""
        lines = valid_events_file.read_text(encoding="utf-8").strip().split("\n")
        ev = json.loads(lines[0])
        ev["scenario_id"] = "SOC-OTHER-999"
        lines[0] = json.dumps(ev)

        bad_file = tmp_path / "wrong_sid.jsonl"
        bad_file.write_text("\n".join(lines), encoding="utf-8")
        assert validate_events(bad_file, schema_file, settings_file, scenario_config_file) is False
