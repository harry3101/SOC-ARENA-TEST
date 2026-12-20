#!/usr/bin/env python3
"""
scripts/generate_ids_phase2.py - Standalone CLI entrypoint for exporting
SOC-IDS-001 Phase 2 (Attack Chain 2: Exposed Service-to-Lateral Pivot) artifacts.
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
            "SOC-IDS-001 Phase 2 Exporter (Hybrid Attack Chains).\n"
            "Exports the 100-event Phase 2 (Exposed Service-to-Lateral Pivot) artifacts in place:\n"
            "  - output/SOC-IDS-001/phase-02-events.jsonl & events.jsonl\n"
            "  - output/SOC-IDS-001/phase-02.json\n"
            "  - output/SOC-IDS-001/phase-02-evaluator_events.json & evaluator_events.json\n"
            "  - output/SOC-IDS-001/SOC-IDS-001-phase-02.json & phase-02-investigation.json\n"
            "  - output/SOC-IDS-001/generation_report.json & phase-02-generation_report.json\n\n"
            "Leaves questions.json, evidence_selectors.json, hints.json, legacy_baseline/,\n"
            "and soc_ids_001_ai_simulator.py unchanged."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.parse_args()
    return generate_ids_phase2(base_dir=PROJECT_ROOT)


if __name__ == "__main__":
    sys.exit(main())
