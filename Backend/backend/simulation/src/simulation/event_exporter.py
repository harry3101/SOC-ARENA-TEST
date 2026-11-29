"""
event_exporter.py - Handles backend-compatible JSONL serialization,
attacker replay plan export (phase-01.json), and generation reporting.
"""

from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any

from .windows_events import WindowsTelemetryEvent
from .evaluator_normalizer import normalize_events_for_evaluator


class EventExporter:
    """Exports events in backend ingestion format and produces summary reports."""

    @staticmethod
    def export_jsonl(events: List[WindowsTelemetryEvent], output_path: Path) -> Path:
        """Write backend IngestEventRequest-compatible events as JSONL."""
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("w", encoding="utf-8") as f:
            for evt in events:
                f.write(json.dumps(evt.to_ingest_dict(), ensure_ascii=False) + "\n")
        return output_path

    @staticmethod
    def export_phase_plan(
        events: List[WindowsTelemetryEvent],
        scenario_cfg: Dict[str, Any],
        output_path: Path,
    ) -> Path:
        """Export deterministic PhasePlan JSON compatible with backend `attacker/engine.py`."""
        output_path.parent.mkdir(parents=True, exist_ok=True)

        scenario_id = scenario_cfg.get("scenario_id", events[0].scenario_id if events else "SOC-TEST-001")
        phase_id = scenario_cfg.get("phase_id", events[0].phase_id if events else "PHASE-01")
        phase_name = scenario_cfg.get("phase_name", phase_id)
        hosts = scenario_cfg.get("hosts", [])
        primary_host = hosts[0].get("hostname", events[0].host if events else "unknown-host") if hosts else (events[0].host if events else "unknown-host")
        primary_ip = hosts[0].get("ip_address", "0.0.0.0") if hosts else "0.0.0.0"

        parsed_ts = [datetime.fromisoformat(e.timestamp.replace("Z", "+00:00")) for e in events]
        t_start = parsed_ts[0] if parsed_ts else None
        t_end = parsed_ts[-1] if parsed_ts else None
        total_span = (t_end - t_start).total_seconds() if (t_start and t_end and t_end > t_start) else 1.0

        plan_events: List[Dict[str, Any]] = []
        for idx, evt in enumerate(events):
            ingest = evt.to_ingest_dict()
            cur_ts = parsed_ts[idx]
            offset = round(max(0.0, min(1.0, (cur_ts - t_start).total_seconds() / total_span)), 4) if t_start else 0.0

            data = dict(ingest["data"])
            if ingest.get("hostname") is not None:
                data.setdefault("hostname", ingest["hostname"])
            if ingest.get("source_ip") is not None:
                data.setdefault("source_ip", ingest["source_ip"])
            if ingest.get("destination_ip") is not None:
                data.setdefault("destination_ip", ingest["destination_ip"])

            plan_events.append({
                "offset": offset,
                "event_type": ingest["event_type"],
                "severity": ingest["severity"],
                "message": ingest["message"],
                "username": ingest["username"],
                "event_id": ingest["event_id"],
                "process_name": ingest["process_name"],
                "parent_process_name": ingest["parent_process_name"],
                "parent_process_id": ingest["parent_process_id"],
                "data": data,
            })

        plan_payload = {
            "scenario_id": scenario_id,
            "phase_id": phase_id,
            "phase_name": phase_name,
            "hostname": primary_host,
            "source_ip": primary_ip,
            "destination_ip": primary_ip,
            "description": scenario_cfg.get("description", ""),
            "events": plan_events,
        }

        with output_path.open("w", encoding="utf-8") as f:
            json.dump(plan_payload, f, indent=2, ensure_ascii=False)
        return output_path

    @staticmethod
    def export_evaluator_json(
        events: List[WindowsTelemetryEvent],
        output_path: Path,
    ) -> Path:
        """
        Export a separate flat, evaluator-normalized JSON array (evaluator_events.json)
        for direct ChallengeEvaluator consumption without altering backend events.jsonl
        or phase-01.json shapes.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        normalized = normalize_events_for_evaluator(e.to_ingest_dict() for e in events)
        with output_path.open("w", encoding="utf-8") as f:
            json.dump(normalized, f, indent=2, ensure_ascii=False)
        return output_path

    @staticmethod
    def generate_report(
        events: List[WindowsTelemetryEvent],
        scenario_id: str,
        report_path: Path,
    ) -> Dict[str, Any]:
        """Produce a non-leaking generation summary report (without question-to-event mappings)."""
        report_path.parent.mkdir(parents=True, exist_ok=True)

        hosts = sorted(list({e.host for e in events if e.host}))
        users = sorted(list({e.username for e in events if e.username}))
        timestamps = [e.timestamp for e in events]

        event_type_counts: Dict[str, int] = {}
        for e in events:
            event_type_counts[e.event_type] = event_type_counts.get(e.event_type, 0) + 1

        report: Dict[str, Any] = {
            "scenario_id": scenario_id,
            "total_events": len(events),
            "start_time": timestamps[0] if timestamps else None,
            "end_time": timestamps[-1] if timestamps else None,
            "hosts": hosts,
            "users": users,
            "event_types": event_type_counts,
            "output_format": "IngestEventRequest JSONL + PhasePlan JSON",
            "status": "success",
        }

        with report_path.open("w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        return report
