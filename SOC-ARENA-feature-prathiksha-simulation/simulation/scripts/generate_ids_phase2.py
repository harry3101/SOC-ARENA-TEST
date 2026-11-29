#!/usr/bin/env python3
"""
scripts/generate_ids_phase2.py - Standalone CLI entrypoint for generating SOC-IDS-001 Phase 2 artifacts.
Usage:
    python scripts/generate_ids_phase2.py
"""

import sys
import argparse
from pathlib import Path

# Add src to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from simulation.ids_phase2_generator import generate_ids_phase2


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "SOC-IDS-001 Dedicated Phase 2 Synthetic Log Generator.\n"
            "Generates the 20-event Phase 2 scored challenge artifacts:\n"
            "  - output/SOC-IDS-001/phase-02-events.jsonl & events.jsonl\n"
            "  - output/SOC-IDS-001/phase-02.json\n"
            "  - output/SOC-IDS-001/phase-02-evaluator_events.json & evaluator_events.json\n"
            "  - output/SOC-IDS-001/SOC-IDS-001-phase-02.json & phase-02-investigation.json\n"
            "  - scenarios/SOC-IDS-001/ configuration files (questions.json, hints.json, evidence_selectors.json)\n\n"
            "Note: Full 5-phase telemetry is available in scenarios/SOC-IDS-001/phases/ (100 events total),\n"
            "while automated question/selector scoring covers Phase 2 only."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.parse_args()
    return generate_ids_phase2(base_dir=PROJECT_ROOT)


if __name__ == "__main__":
    sys.exit(main())
