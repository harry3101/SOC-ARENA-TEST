"""
tests/test_event_exporter.py - Tests for backend-compatible JSONL export, PhasePlan export, and reporting.
"""

import sys
import json
from pathlib import Path
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from simulation.event_generator import EventGenerator
from simulation.event_exporter import EventExporter


class TestEventExporter:
    def test_export_jsonl(self, tmp_path):
        gen = EventGenerator(seed=42, target_count=12)
        events = gen.generate()

        out_file = tmp_path / "events.jsonl"
        EventExporter.export_jsonl(events, out_file)

        assert out_file.exists()
        lines = out_file.read_text(encoding="utf-8").strip().split("\n")
        assert len(lines) == 12

        first_event = json.loads(lines[0])
        assert first_event["id"] == "SOC-TEST-001-PHASE-01-0001"
        assert first_event["scenario_id"] == "SOC-TEST-001"
        assert first_event["phase_id"] == "PHASE-01"
        assert first_event["event_id"] == "EVT-1001"
        assert "event_type" in first_event
        assert "hostname" in first_event
        assert "host" in first_event["data"]
        assert "message" in first_event
        assert first_event["sequence"] == 1
        assert "username" in first_event

    def test_export_phase_plan(self, tmp_path):
        cfg = json.loads((PROJECT_ROOT / "scenarios" / "SOC-AI-001" / "scenario_config.json").read_text(encoding="utf-8"))
        gen = EventGenerator(scenario_config=cfg)
        events = gen.generate()

        plan_file = tmp_path / "phase-01.json"
        EventExporter.export_phase_plan(events, cfg, plan_file)

        assert plan_file.exists()
        plan = json.loads(plan_file.read_text(encoding="utf-8"))
        assert plan["scenario_id"] == "SOC-AI-001"
        assert plan["phase_id"] == "PHASE-01"
        assert len(plan["events"]) == 18
        assert all(0.0 <= e["offset"] <= 1.0 for e in plan["events"])
        assert plan["events"][0]["data"]["hostname"] == "AI-AGENT-NODE01"

    def test_generate_report(self, tmp_path):
        gen = EventGenerator(seed=42, target_count=15)
        events = gen.generate()

        report_file = tmp_path / "generation_report.json"
        report = EventExporter.generate_report(events, "SOC-TEST-001", report_file)

        assert report_file.exists()
        assert report["total_events"] == 15
        assert report["scenario_id"] == "SOC-TEST-001"
        assert "WS-014" in report["hosts"]
        assert "question_evidence_mapping" not in report

    def test_soc_test_001_phase_plan_and_normalizer_preserve_selectors(self, tmp_path):
        """SOC-TEST-001 events & phase-01.json must preserve host/process fields and resolve Q001/Q002."""
        from simulation.evaluator_normalizer import (
            normalize_event_for_evaluator,
            normalize_events_for_evaluator,
        )

        sc_dir = PROJECT_ROOT / "scenarios" / "SOC-TEST-001"
        cfg = json.loads((sc_dir / "scenario_config.json").read_text(encoding="utf-8"))
        selectors = json.loads((sc_dir / "evidence_selectors.json").read_text(encoding="utf-8-sig"))
        gen = EventGenerator(scenario_config=cfg)
        events = gen.generate()

        jsonl_file = tmp_path / "events.jsonl"
        plan_file = tmp_path / "phase-01.json"
        EventExporter.export_jsonl(events, jsonl_file)
        EventExporter.export_phase_plan(events, cfg, plan_file)

        raw_logs = [json.loads(line) for line in jsonl_file.read_text(encoding="utf-8").strip().splitlines()]
        assert all(log["scenario_id"] == "SOC-TEST-001" for log in raw_logs)
        assert all("hostname" in log and "host" in log["data"] for log in raw_logs)

        plan = json.loads(plan_file.read_text(encoding="utf-8"))
        assert plan["scenario_id"] == "SOC-TEST-001"
        assert plan["hostname"] == "WS-014"

        ps_plan = [e for e in plan["events"] if e["event_type"] == "process_creation" and e["process_name"] == "powershell.exe"]
        assert len(ps_plan) == 1
        assert ps_plan[0]["parent_process_name"] == "cmd.exe"
        assert ps_plan[0]["parent_process_id"] == "2200"
        assert ps_plan[0]["data"]["process_id"] == 4500
        assert ps_plan[0]["data"]["host"] == "WS-014"
        assert ps_plan[0]["data"]["command_line"].startswith("powershell.exe")

        # Test fallback resolution from top-level hostname when data.host is omitted
        fallback_evt = normalize_event_for_evaluator({"event_type": "process_creation", "hostname": "WS-014", "data": {"process_id": 4500}})
        assert fallback_evt["host"] == "WS-014"
        assert fallback_evt["process_id"] == 4500

        # Verify normalized JSONL and PhasePlan logs satisfy Q001 and Q002 selectors cleanly
        for source_logs in (normalize_events_for_evaluator(raw_logs), normalize_events_for_evaluator(plan["events"], default_host=plan["hostname"])):
            q1_matches = [l for l in source_logs if all(l.get(k) == v for k, v in selectors[0]["evidence_selector"].items())]
            q2_matches = [l for l in source_logs if all(l.get(k) == v for k, v in selectors[1]["evidence_selector"].items())]
            assert len(q1_matches) == 1 and q1_matches[0]["host"] == "WS-014"
            assert len(q2_matches) == 1
            assert q2_matches[0]["parent_process_name"] == "cmd.exe"
            assert q2_matches[0]["parent_process_id"] == "2200"

    def test_host_mapping_edge_cases_and_actual_generated_outputs(self):
        """Verify data.host precedence, hostname fallback/preservation, and actual SOC-TEST-001 outputs."""
        from simulation.evaluator_normalizer import (
            normalize_event_for_evaluator,
            normalize_events_for_evaluator,
        )

        # 1. data.host takes precedence while preserving top-level hostname
        ev_primary = normalize_event_for_evaluator({
            "hostname": "WS-014",
            "host": "stale-top-host",
            "data": {"host": "WS-014"},
        })
        assert ev_primary["host"] == "WS-014"
        assert ev_primary["hostname"] == "WS-014"

        # 2. Fallback to top-level hostname when data.host is missing or blank
        for blank_val in (None, "", "   "):
            ev_fb = normalize_event_for_evaluator({
                "hostname": "WS-014",
                "data": {"host": blank_val, "process_id": 4500},
            })
            assert ev_fb["host"] == "WS-014"
            assert ev_fb["hostname"] == "WS-014"
            assert ev_fb["process_id"] == 4500

        # 3. Validate directly against existing generated SOC-TEST-001 outputs on disk
        out_dir = PROJECT_ROOT / "output" / "SOC-TEST-001"
        sel_path = PROJECT_ROOT / "scenarios" / "SOC-TEST-001" / "evidence_selectors.json"
        selectors = json.loads(sel_path.read_text(encoding="utf-8-sig"))
        raw_logs = [json.loads(line) for line in (out_dir / "events.jsonl").read_text(encoding="utf-8").strip().splitlines()]
        assert all("hostname" in r and "host" in r["data"] for r in raw_logs)

        norm_logs = normalize_events_for_evaluator(raw_logs)
        q1 = [e for e in norm_logs if all(e.get(k) == v for k, v in selectors[0]["evidence_selector"].items())]
        q2 = [e for e in norm_logs if all(e.get(k) == v for k, v in selectors[1]["evidence_selector"].items())]
        assert len(q1) == 1 and q1[0]["host"] == "WS-014" and q1[0]["hostname"] == "WS-014"
        assert len(q2) == 1 and q2[0]["parent_process_name"] == "cmd.exe" and q2[0]["parent_process_id"] == "2200"

    def test_export_evaluator_json_preserves_backend_outputs(self, tmp_path):
        """Separate evaluator_events.json must normalize flat fields while keeping events.jsonl & phase-01.json intact."""
        for sid in ("SOC-TEST-001", "SOC-AI-001", "SOC-WEB-001"):
            sc_dir = PROJECT_ROOT / "scenarios" / sid
            cfg = json.loads((sc_dir / "scenario_config.json").read_text(encoding="utf-8"))
            selectors = json.loads((sc_dir / "evidence_selectors.json").read_text(encoding="utf-8-sig"))
            events = EventGenerator(scenario_config=cfg).generate()

            jsonl_p = tmp_path / sid / "events.jsonl"
            plan_p = tmp_path / sid / "phase-01.json"
            eval_p = tmp_path / sid / "evaluator_events.json"
            EventExporter.export_jsonl(events, jsonl_p)
            EventExporter.export_phase_plan(events, cfg, plan_p)
            EventExporter.export_evaluator_json(events, eval_p)

            # Backend JSONL keeps top-level hostname and nested data.host
            raw_rows = [json.loads(l) for l in jsonl_p.read_text(encoding="utf-8").strip().splitlines()]
            assert all("hostname" in r and "host" not in r and "host" in r["data"] for r in raw_rows)
            # Separate normalized file keeps both top-level host & hostname and matches selectors directly
            eval_rows = json.loads(eval_p.read_text(encoding="utf-8"))
            assert len(eval_rows) == len(raw_rows)
            assert all(r.get("host") and r.get("hostname") for r in eval_rows)
            for entry in selectors:
                rule = entry["evidence_selector"]
                fields = entry["answer_fields"]
                matches = [r for r in eval_rows if all(r.get(k) == v for k, v in rule.items())]
                assert len(matches) == 1
                for f in fields:
                    assert matches[0].get(f) not in (None, "")
