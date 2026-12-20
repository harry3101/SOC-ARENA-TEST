"""
tests/test_event_generator.py - Unit tests for EventGenerator, mandatory evidence preservation,
seed variation, channel & event-source info, and scenario reusability.
"""

import sys
from datetime import datetime
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from simulation.event_generator import EventGenerator
from simulation.windows_events import WindowsTelemetryEvent


class TestEventGenerator:
    def test_event_count_range(self):
        """Must generate between 10 and 20 events."""
        gen = EventGenerator(seed=42, target_count=18)
        events = gen.generate()
        assert 10 <= len(events) <= 20
        assert len(events) == 18

    def test_invalid_event_counts_raise_value_error(self):
        """Configuring target_count outside 10-20 must raise ValueError, not silently clamp."""
        with pytest.raises(ValueError, match="between 10 and 20"):
            EventGenerator(seed=42, target_count=5)

        with pytest.raises(ValueError, match="between 10 and 20"):
            EventGenerator(seed=42, target_count=25)

    def test_seed_determinism(self):
        """Identical seeds must produce identical sequences."""
        gen1 = EventGenerator(seed=123, target_count=14)
        gen2 = EventGenerator(seed=123, target_count=14)
        ev1 = [e.to_dict() for e in gen1.generate()]
        ev2 = [e.to_dict() for e in gen2.generate()]
        assert ev1 == ev2

    def test_seed_variation_produces_distinct_valid_datasets(self):
        """Different seeds must produce procedural variation while preserving mandatory evidence."""
        gen1 = EventGenerator(seed=42, target_count=18)
        gen2 = EventGenerator(seed=999, target_count=18)
        ev1 = gen1.generate()
        ev2 = gen2.generate()

        dict1 = [e.to_dict() for e in ev1]
        dict2 = [e.to_dict() for e in ev2]
        assert dict1 != dict2

        for evs in (ev1, ev2):
            ps_events = [e for e in evs if e.host == "WS-014" and e.process_name == "powershell.exe"]
            assert len(ps_events) >= 1
            cmd_ps_4688 = [
                e for e in evs
                if e.process_name == "powershell.exe" and e.parent_process_name == "cmd.exe" and str(e.event_code) == "4688"
            ]
            assert len(cmd_ps_4688) == 1
            cmd_ps_sysmon = [
                e for e in evs
                if e.process_name == "powershell.exe" and e.parent_process_name == "cmd.exe" and str(e.event_code) == "1"
            ]
            assert len(cmd_ps_sysmon) == 1
            net_c2 = [
                e for e in evs
                if e.event_type == "network_connection" and e.destination_ip == "192.168.1.50"
            ]
            assert len(net_c2) == 1

    def test_mandatory_attack_evidence_never_silently_removed(self):
        """Varying target count between 11 and 20 must preserve all mandatory intrusion events."""
        for count in (11, 14, 16, 18, 20):
            gen = EventGenerator(seed=42, target_count=count)
            events = gen.generate()
            assert len(events) == count

            procs = [e.process_name for e in events if e.event_type == "process_creation"]
            assert "cmd.exe" in procs
            assert "powershell.exe" in procs
            assert "whoami.exe" in procs
            assert "schtasks.exe" in procs

            assert any(e.event_type == "network_connection" and e.destination_ip == "192.168.1.50" for e in events)
            assert any(e.event_type == "file_event" and "update.ps1" in (e.file_path or "") for e in events)
            assert any(e.event_type == "scheduled_task" and str(e.event_code) == "4698" for e in events)

    def test_channel_and_event_source_present_on_all_events(self):
        """Every event must specify valid Windows channel and event-source telemetry."""
        gen = EventGenerator(seed=42, target_count=18)
        events = gen.generate()
        for e in events:
            assert e.channel in (
                "Security",
                "Microsoft-Windows-Sysmon/Operational",
                "Microsoft-Windows-TaskScheduler/Operational",
            )
            assert e.event_source in (
                "Microsoft-Windows-Security-Auditing",
                "Microsoft-Windows-Sysmon",
                "Microsoft-Windows-TaskScheduler",
            )

    def test_authentication_source_ip_is_standard_hyphen(self):
        """Interactive local console logon (LogonType 2) must use standard '-' for source_ip."""
        gen = EventGenerator(seed=42, target_count=18)
        events = gen.generate()
        auth_evs = [e for e in events if e.event_type == "authentication"]
        assert len(auth_evs) >= 1
        ae = auth_evs[0]
        assert ae.logon_type == 2
        assert ae.source_ip == "-"
        assert ae.channel == "Security"
        assert ae.event_source == "Microsoft-Windows-Security-Auditing"

    def test_task_scheduler_proper_registration_and_execution_events(self):
        """Must generate Security Event 4698 (Task Created) and TaskScheduler 100 (Task Started)."""
        gen = EventGenerator(seed=42, target_count=18)
        events = gen.generate()

        # 4698 registration
        reg_events = [e for e in events if e.event_type == "scheduled_task" and str(e.event_code) == "4698"]
        assert len(reg_events) == 1
        assert reg_events[0].task_name == "\\SecurityCheck"
        assert reg_events[0].channel == "Security"

        # 100 execution
        exec_events = [e for e in events if e.event_type == "scheduled_task" and str(e.event_code) == "100"]
        assert len(exec_events) == 1
        assert exec_events[0].task_name == "\\SecurityCheck"
        assert exec_events[0].channel == "Microsoft-Windows-TaskScheduler/Operational"

    def test_reusable_scenario_configuration(self):
        """EventGenerator must accept scenario_config dictionary dynamically."""
        custom_cfg = {
            "scenario_id": "SOC-CUSTOM-001",
            "seed": 77,
            "start_time": "2026-11-08T09:00:00Z",
            "target_event_count": 15,
            "hosts": [
                {
                    "hostname": "SRV-APPS-01",
                    "primary_user": "svc_admin",
                }
            ],
        }
        gen = EventGenerator(scenario_config=custom_cfg)
        assert gen.primary_host == "SRV-APPS-01"
        assert gen.primary_user == "svc_admin"
        assert gen.target_count == 15
        assert gen.start_time == "2026-11-08T09:00:00Z"
        events = gen.generate()
        assert len(events) == 15
        assert all(e.host == "SRV-APPS-01" for e in events)

    def test_all_pids_are_positive_integers(self):
        """Process IDs must be positive integers without artificial divisibility requirements."""
        gen = EventGenerator(seed=42, target_count=18)
        events = gen.generate()
        for e in events:
            if e.process_id is not None:
                assert isinstance(e.process_id, int)
                assert e.process_id > 0, f"Process ID {e.process_id} on {e.event_id} is not positive"
            if e.parent_process_id is not None:
                assert isinstance(e.parent_process_id, int)
                assert e.parent_process_id >= 0, f"Parent Process ID {e.parent_process_id} on {e.event_id} is invalid"

    def test_process_creation_before_child_execution(self):
        """Parent processes must be created prior to child execution."""
        gen = EventGenerator(seed=42, target_count=18)
        events = gen.generate()
        created = {}
        for e in events:
            if e.event_type == "process_creation":
                ts = datetime.fromisoformat(e.timestamp.replace("Z", "+00:00"))
                if (e.host, e.parent_process_id) in created:
                    parent_ts = created[(e.host, e.parent_process_id)]
                    assert ts > parent_ts, f"Child {e.process_name} ran before parent creation"
                created[(e.host, e.process_id)] = ts

    def test_scheduled_task_timing_and_execution(self):
        """Scheduled task execution must occur >= 15 minutes after registration (Event 4698 reference)."""
        gen = EventGenerator(seed=42, target_count=18)
        events = gen.generate()
        reg_ev = [e for e in events if str(e.event_code) == "4698"][0]
        exec_ev = [
            e for e in events
            if e.parent_process_name == "svchost.exe" and "update.ps1" in (e.command_line or "")
        ][0]
        evt_200 = [e for e in events if str(e.event_code) == "200"][0]

        assert reg_ev.task_content is not None
        assert "<Task" in reg_ev.task_content
        assert reg_ev.subject_user_name == "analyst-user"

        reg_dt = datetime.fromisoformat(reg_ev.timestamp.replace("Z", "+00:00"))
        exec_dt = datetime.fromisoformat(exec_ev.timestamp.replace("Z", "+00:00"))
        ts_200 = datetime.fromisoformat(evt_200.timestamp.replace("Z", "+00:00"))

        assert (exec_dt - reg_dt).total_seconds() >= 900  # 15 minutes
        assert ts_200 < exec_dt  # Event 200 must strictly precede Event 4688
        assert exec_ev.normalized_task_instance_id == evt_200.task_instance_id

    def test_deterministic_guid_generation_across_executions(self):
        """Different seeds must yield distinct GUIDs; same seed must yield reproducible GUIDs."""
        gen_seed42 = EventGenerator(seed=42, target_count=18)
        gen_seed99 = EventGenerator(seed=999, target_count=18)

        ev_42 = gen_seed42.generate()
        ev_99 = gen_seed99.generate()

        guid_42 = [e for e in ev_42 if str(e.event_code) == "200"][0].task_instance_id
        guid_99 = [e for e in ev_99 if str(e.event_code) == "200"][0].task_instance_id
        assert guid_42 != guid_99

        # Correlated events within same run must share exact same GUID
        ps_proc_guid = [e for e in ev_42 if e.process_name == "powershell.exe" and e.process_guid][0].process_guid
        ps_net_guid = [e for e in ev_42 if e.event_type == "network_connection" and e.process_name == "powershell.exe"][0].process_guid
        ps_file_guid = [e for e in ev_42 if e.event_type == "file_event" and e.process_name == "powershell.exe"][0].process_guid
        assert ps_proc_guid == ps_net_guid == ps_file_guid

    def test_no_forbidden_analyst_keywords(self):
        """Events must not expose subjective analyst tags like 'suspicious' or 'malicious'."""
        gen = EventGenerator(seed=42, target_count=18)
        events = gen.generate()
        forbidden = ["suspicious", "malicious", "attack", "flag", "c2"]
        for e in events:
            raw = str(e.to_dict()).lower()
            for kw in forbidden:
                assert kw not in raw, f"Found forbidden keyword '{kw}' in event {e.event_id}"

    def test_event_4698_start_boundary_and_subject_user_sid(self):
        """Event 4698 must contain valid StartBoundary matching scheduled execution and populated SubjectUserSid."""
        import xml.etree.ElementTree as ET
        gen = EventGenerator(seed=42, target_count=18)
        events = gen.generate()
        ev_4698 = [e for e in events if str(e.event_code) == "4698"][0]

        assert ev_4698.subject_user_sid == "S-1-5-21-2947285623-3829104857-1948291048-1001"
        assert ev_4698.task_content is not None
        assert "<StartBoundary>2026-11-07T08:19:00Z</StartBoundary>" in ev_4698.task_content
        assert f"<Date>{ev_4698.timestamp}</Date>" in ev_4698.task_content

        ev_sch = [e for e in events if e.process_name == "schtasks.exe"][0]
        assert "/ST 08:19" in ev_sch.command_line

        # Schema validation of Task XML
        root = ET.fromstring(ev_4698.task_content)
        tag_name = root.tag.split("}")[-1] if "}" in root.tag else root.tag
        assert tag_name == "Task"

    def test_event_200_action_name_and_arguments_separated(self):
        """Event 200 must separate ActionName (executable) and Arguments, with complete command line in Event 4688."""
        gen = EventGenerator(seed=42, target_count=18)
        events = gen.generate()
        ev_200 = [e for e in events if str(e.event_code) == "200"][0]
        ev_4688_exec = [
            e for e in events
            if e.parent_process_name == "svchost.exe" and "update.ps1" in (e.command_line or "")
        ][0]

        assert ev_200.action_name == "powershell.exe"
        assert ev_200.arguments == "-W Hidden -File C:\\ProgramData\\update.ps1"
        assert ev_4688_exec.command_line == "powershell.exe -W Hidden -File C:\\ProgramData\\update.ps1"

    def test_sysmon_event_1_process_guid_correlation(self):
        """Sysmon Event 1 must exist for powershell.exe with ProcessGuid, while Security 4688 must not have ProcessGuid."""
        gen = EventGenerator(seed=42, target_count=18)
        events = gen.generate()

        sec_4688 = [
            e for e in events
            if e.process_name == "powershell.exe" and e.parent_process_name == "cmd.exe" and str(e.event_code) == "4688"
        ][0]
        assert sec_4688.process_guid is None  # Security 4688 does NOT have ProcessGuid

        sys_1 = [
            e for e in events
            if e.process_name == "powershell.exe" and str(e.event_code) == "1" and e.channel == "Microsoft-Windows-Sysmon/Operational"
        ][0]
        assert sys_1.process_guid is not None

        sys_3 = [e for e in events if e.event_type == "network_connection" and e.process_name == "powershell.exe"][0]
        sys_11 = [e for e in events if e.event_type == "file_event" and e.process_name == "powershell.exe"][0]

        assert sys_1.process_guid == sys_3.process_guid == sys_11.process_guid

        # Verify Chrome Sysmon Event 1 and Event 3 ProcessGuid correlation
        chrome_sys_1 = [
            e for e in events
            if e.process_name == "chrome.exe" and str(e.event_code) == "1" and e.channel == "Microsoft-Windows-Sysmon/Operational"
        ][0]
        chrome_sys_3 = [
            e for e in events
            if e.process_name == "chrome.exe" and str(e.event_code) == "3" and e.channel == "Microsoft-Windows-Sysmon/Operational"
        ][0]
        assert chrome_sys_1.process_id == 2840
        assert chrome_sys_1.process_guid is not None
        assert chrome_sys_1.process_guid == chrome_sys_3.process_guid

    @pytest.mark.parametrize("scenario_id,expected_count", [
        ("SOC-TEST-001", 20),
        ("SOC-AI-001", 18),
        ("SOC-WEB-001", 16),
    ])
    def test_multi_scenario_generation_and_unique_selectors(self, scenario_id, expected_count):
        """All configured scenarios must generate valid logs with unique selector matches for every question."""
        import json
        from pathlib import Path
        scenario_dir = Path(__file__).resolve().parent.parent / "scenarios" / scenario_id
        cfg = json.loads((scenario_dir / "scenario_config.json").read_text(encoding="utf-8"))
        selectors = json.loads((scenario_dir / "evidence_selectors.json").read_text(encoding="utf-8"))

        gen = EventGenerator(scenario_config=cfg)
        events = gen.generate()
        assert len(events) == expected_count

        flat_events = [e.to_flat_dict() for e in events]
        for entry in selectors:
            rule = entry["evidence_selector"]
            fields = entry["answer_fields"]
            matches = [fe for fe in flat_events if all(fe.get(k) == v for k, v in rule.items())]
            assert len(matches) == 1, f"{scenario_id} {entry['question_id']} expected 1 match, got {len(matches)}"
            for f in fields:
                assert matches[0].get(f) not in (None, "")

    def test_run_pipeline_fails_on_broken_selector(self, tmp_path):
        """run_pipeline must fail fast if an evidence selector matches 0 or multiple events."""
        import json
        import shutil
        from simulation.main import run_pipeline

        shutil.copytree(PROJECT_ROOT / "config", tmp_path / "config")
        shutil.copytree(PROJECT_ROOT / "scenarios" / "SOC-WEB-001", tmp_path / "scenarios" / "SOC-WEB-001")

        sel_path = tmp_path / "scenarios" / "SOC-WEB-001" / "evidence_selectors.json"
        selectors = json.loads(sel_path.read_text(encoding="utf-8"))
        selectors[0]["evidence_selector"] = {"event_type": "web_access", "method": "GET"}
        sel_path.write_text(json.dumps(selectors), encoding="utf-8")

        with pytest.raises(ValueError, match="Evidence selector verification failed"):
            run_pipeline(scenario_id="SOC-WEB-001", base_dir=tmp_path)

    def test_run_pipeline_unsupported_scenario_fails(self):
        """run_pipeline must fail fast with a clear ValueError on unsupported scenario IDs."""
        from simulation.main import run_pipeline

        with pytest.raises(ValueError, match="Unsupported scenario_id 'SOC-INVALID-999'"):
            run_pipeline(scenario_id="SOC-INVALID-999")

    def test_event_generator_unsupported_scenario_fails(self):
        """EventGenerator must fail clearly when an unsupported scenario ID is given."""
        gen = EventGenerator(scenario_id="SOC-UNKNOWN-001")
        with pytest.raises(ValueError, match="Unsupported scenario_id 'SOC-UNKNOWN-001'"):
            gen.generate()

    def test_event_generator_ids_fails_in_generic_generator(self):
        """EventGenerator must fail clearly when SOC-IDS-001 is passed directly to generic generator."""
        gen = EventGenerator(scenario_id="SOC-IDS-001")
        with pytest.raises(ValueError, match="SOC-IDS-001 is a multi-phase scenario with a dedicated generator"):
            gen.generate()

    def test_run_pipeline_routes_soc_ids_001(self):
        """run_pipeline must route SOC-IDS-001 to its dedicated exporter and produce 100 Phase 2 hybrid events."""
        from simulation.main import run_pipeline
        import json

        rc = run_pipeline(scenario_id="SOC-IDS-001")
        assert rc == 0

        events_p = PROJECT_ROOT / "output" / "SOC-IDS-001" / "events.jsonl"
        assert events_p.exists()
        lines = [json.loads(line) for line in events_p.read_text(encoding="utf-8").splitlines() if line.strip()]
        assert len(lines) == 100

        # Verify Attack 2 key evidence (POST /api/upload and SSH lateral hop as svc_web)
        upload = next(
            (e for e in lines if e.get("event_type") == "web_access" and e.get("data", {}).get("uri_path") == "/api/upload"),
            None,
        )
        assert upload is not None
        assert upload.get("data", {}).get("http_status") == 200
        ssh_hop = next(
            (e for e in lines if e.get("event_type") == "authentication" and e.get("username") == "svc_web"),
            None,
        )
        assert ssh_hop is not None
        assert ssh_hop.get("hostname") == "SRV-APP-04"
