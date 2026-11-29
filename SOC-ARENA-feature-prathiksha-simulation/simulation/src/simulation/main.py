"""
main.py - Log generation pipeline orchestrator for SOC Arena.
Generates scenario-specific logs in backend-compatible format (IngestEventRequest + PhasePlan).
"""

from __future__ import annotations
import json
import yaml
from pathlib import Path
from typing import Optional, List, Dict, Any

from .event_generator import EventGenerator
from .event_exporter import EventExporter
from .ids_phase2_generator import generate_ids_phase2

SUPPORTED_SCENARIOS = {
    "SOC-TEST-001",
    "SOC-AI-001",
    "SOC-WEB-001",
    "SOC-IDS-001",
}


def discover_scenarios(base_dir: Path) -> List[str]:
    """Discover all valid scenario directories with scenario_config.json."""
    scenarios_dir = base_dir / "scenarios"
    if not scenarios_dir.exists():
        return []
    return sorted(
        d.name for d in scenarios_dir.iterdir()
        if d.is_dir() and (d / "scenario_config.json").exists()
    )


def verify_evidence_selectors(
    events: List[Any], selectors_path: Path
) -> List[str]:
    """Verify every selector matches exactly one event and contains all required answer_fields."""
    if not selectors_path.exists():
        return []
    selectors = json.loads(selectors_path.read_text(encoding="utf-8-sig"))
    flat_events = [e.to_flat_dict() for e in events]
    errors: List[str] = []
    for entry in selectors:
        qid = entry["question_id"]
        rule = entry["evidence_selector"]
        fields = entry["answer_fields"]
        matches = [
            fe for fe in flat_events
            if all(fe.get(k) == v for k, v in rule.items())
        ]
        if len(matches) != 1:
            errors.append(
                f"Question {qid}: expected exactly 1 matching event for {rule}, found {len(matches)}"
            )
            continue
        missing = [f for f in fields if matches[0].get(f) in (None, "")]
        if missing:
            errors.append(
                f"Question {qid}: matched event {matches[0].get('event_id')} missing answer_fields {missing}"
            )
    return errors


def run_pipeline(
    scenario_id: str = "SOC-TEST-001",
    base_dir: Optional[Path] = None,
) -> int:
    if base_dir is None:
        base_dir = Path(__file__).resolve().parent.parent.parent

    # Fail fast on unsupported scenarios
    if scenario_id not in SUPPORTED_SCENARIOS and not scenario_id.startswith("SOC-CUSTOM"):
        raise ValueError(
            f"Unsupported scenario_id '{scenario_id}'. Supported scenarios: "
            f"{sorted(SUPPORTED_SCENARIOS)}"
        )

    # Route SOC-IDS-001 directly to dedicated Phase 2 generator
    if scenario_id == "SOC-IDS-001":
        return generate_ids_phase2(base_dir=base_dir)

    config_path = base_dir / "config" / "settings.yaml"
    scenario_dir = base_dir / "scenarios" / scenario_id
    scenario_path = scenario_dir / "scenario_config.json"
    selectors_path = scenario_dir / "evidence_selectors.json"
    output_dir = base_dir / "output" / scenario_id

    if not scenario_path.exists():
        raise FileNotFoundError(f"Scenario configuration not found: {scenario_path}")

    with config_path.open("r", encoding="utf-8") as f:
        settings = yaml.safe_load(f)

    with scenario_path.open("r", encoding="utf-8") as f:
        scenario_cfg = json.load(f)

    target_count = scenario_cfg.get("target_event_count", 18)
    seed = scenario_cfg.get("seed", 42)
    start_time = scenario_cfg.get("start_time", "2026-11-07T08:00:00Z")
    hosts = scenario_cfg.get("hosts", [])
    primary_host = hosts[0].get("hostname", "WS-014") if hosts else "WS-014"
    primary_user = hosts[0].get("primary_user", "analyst-user") if hosts else "analyst-user"
    primary_host_ip = hosts[0].get("ip_address", "192.168.1.14") if hosts else "192.168.1.14"

    print(f"=== SOC Arena Event Generation Pipeline ===")
    print(f"Scenario:     {scenario_id}")
    print(f"Target Count: {target_count} events (Allowed: 10-20)")
    print(f"Seed:         {seed}")
    print(f"Start Time:   {start_time}")
    print(f"Host:         {primary_host} ({primary_host_ip})")
    print(f"User:         {primary_user}")

    generator = EventGenerator(
        seed=seed,
        start_time=start_time,
        target_count=target_count,
        primary_host=primary_host,
        primary_user=primary_user,
        primary_host_ip=primary_host_ip,
        event_id_start=settings["generation"]["starting_event_id"],
        scenario_config=scenario_cfg,
        scenario_id=scenario_id,
    )

    events = generator.generate()
    print(f"\nGenerated {len(events)} events.")

    selector_errors = verify_evidence_selectors(events, selectors_path)
    if selector_errors:
        raise ValueError(
            f"Evidence selector verification failed for {scenario_id}: "
            + "; ".join(selector_errors)
        )

    # Export backend IngestEventRequest JSONL
    jsonl_path = output_dir / "events.jsonl"
    EventExporter.export_jsonl(events, jsonl_path)
    print(f"Exported JSONL:      {jsonl_path}")

    # Export attacker PhasePlan JSON
    phase_filename = f"{scenario_cfg.get('phase_id', 'PHASE-01').lower()}.json"
    phase_path = output_dir / phase_filename
    EventExporter.export_phase_plan(events, scenario_cfg, phase_path)
    print(f"Exported Phase Plan: {phase_path}")

    # Export separate normalized copy for flat evaluator consumption
    evaluator_path = output_dir / "evaluator_events.json"
    EventExporter.export_evaluator_json(events, evaluator_path)
    print(f"Exported Evaluator:  {evaluator_path}")

    # Generate Report (without exposing evidence mappings or plaintext answers)
    report_path = output_dir / "generation_report.json"
    EventExporter.generate_report(events, scenario_id, report_path)
    print(f"Exported Report:     {report_path}")

    print("\nSample Generated Event (Ingest Format):")
    print(json.dumps(events[0].to_ingest_dict(), indent=2))
    print("\nGeneration completed successfully.\n")
    return 0


def run_all_scenarios(base_dir: Optional[Path] = None) -> int:
    if base_dir is None:
        base_dir = Path(__file__).resolve().parent.parent.parent
    scenarios = discover_scenarios(base_dir)
    if not scenarios:
        print("No scenarios found to generate.")
        return 1
    for sid in scenarios:
        rc = run_pipeline(scenario_id=sid, base_dir=base_dir)
        if rc != 0:
            return rc
    return 0
