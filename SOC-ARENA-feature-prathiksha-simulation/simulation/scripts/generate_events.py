#!/usr/bin/env python3
"""
scripts/generate_events.py - Standalone CLI entrypoint for generating synthetic SOC logs.
Usage:
    python scripts/generate_events.py [--scenario SOC-TEST-001] [--all]
"""

import sys
import argparse
from pathlib import Path

# Add src to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from simulation.main import run_pipeline, run_all_scenarios


def main():
    parser = argparse.ArgumentParser(
        description=(
            "SOC Arena Synthetic Log Generator.\n\n"
            "Supported Scenarios:\n"
            "  - SOC-TEST-001: Suspicious PowerShell execution on WS-014 (Phase 1, 20 events)\n"
            "  - SOC-AI-001:   AI meeting bot prompt injection on AI-AGENT-NODE01 (Phase 1, 18 events)\n"
            "  - SOC-WEB-001:  Web command injection on WEB-SRV-01 (Phase 1, 16 events)\n"
            "  - SOC-IDS-001:  5-Phase cyber kill chain; generates the Phase 2 scored challenge (20 events)\n"
            "                  (Note: Phases 1 and 3-5 telemetry definitions are in scenarios/SOC-IDS-001/phases/)"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--scenario",
        default=None,
        help="Specific Scenario ID to generate (SOC-TEST-001, SOC-AI-001, SOC-WEB-001, or SOC-IDS-001)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Generate logs for all configured scenarios (routes each scenario to its appropriate generator)",
    )
    args = parser.parse_args()

    if args.scenario:
        exit_code = run_pipeline(scenario_id=args.scenario, base_dir=PROJECT_ROOT)
    else:
        exit_code = run_all_scenarios(base_dir=PROJECT_ROOT)
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
