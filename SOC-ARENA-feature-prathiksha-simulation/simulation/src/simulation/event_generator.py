"""
event_generator.py - Multi-scenario telemetry generator orchestrator for SOC Arena.
Supports SOC-TEST-001 (Windows PowerShell), SOC-AI-001 (AI Service Telemetry),
and SOC-WEB-001 (Web Command Injection), exporting records compatible with the
SOC Arena backend ingestion schema (`IngestEventRequest`).
"""

from __future__ import annotations
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from .windows_events import WindowsTelemetryEvent
from .process_generator import ProcessGenerator
from .noise_generator import NoiseGenerator
from .ai_scenario_generator import AIScenarioGenerator
from .web_scenario_generator import WebScenarioGenerator


class EventGenerator:
    """Orchestrates generation of synthetic security events for SOC Arena scenarios."""

    def __init__(
        self,
        seed: int = 42,
        start_time: str = "2026-11-07T08:00:00Z",
        target_count: int = 18,
        primary_host: str = "WS-014",
        primary_user: str = "analyst-user",
        primary_host_ip: str = "192.168.1.14",
        event_id_start: int = 1001,
        scenario_config: Optional[Dict[str, Any]] = None,
        scenario_id: str = "SOC-TEST-001",
        phase_id: str = "PHASE-01",
    ):
        # Allow scenario_config to configure generator dynamically
        if scenario_config:
            scenario_id = scenario_config.get("scenario_id", scenario_id)
            phase_id = scenario_config.get("phase_id", phase_id)
            seed = scenario_config.get("seed", seed)
            start_time = scenario_config.get("start_time", start_time)
            target_count = scenario_config.get("target_event_count", target_count)
            hosts = scenario_config.get("hosts", [])
            if hosts:
                primary_host = hosts[0].get("hostname", primary_host)
                primary_user = hosts[0].get("primary_user", primary_user)
                primary_host_ip = hosts[0].get("ip_address", primary_host_ip)

        if not (10 <= target_count <= 20):
            raise ValueError(
                f"Invalid target_count: {target_count}. Scenario requires between 10 and 20 events."
            )

        self.scenario_id = scenario_id
        self.phase_id = phase_id
        self.seed = seed
        self.start_time = start_time
        self.target_count = target_count
        self.primary_host = primary_host
        self.primary_user = primary_user
        self.primary_host_ip = primary_host_ip
        self.event_id_start = event_id_start
        self.rng = random.Random(seed)

    def _build_scenario_items(self) -> List[Dict[str, Any]]:
        if self.scenario_id == "SOC-AI-001":
            ai_gen = AIScenarioGenerator(
                host=self.primary_host,
                username=self.primary_user,
                host_ip=self.primary_host_ip,
                seed=self.seed,
            )
            items = ai_gen.get_events()
            if self.target_count < len(items):
                raise ValueError(
                    f"target_count ({self.target_count}) cannot be less than mandatory SOC-AI-001 events ({len(items)})."
                )
            return items

        if self.scenario_id == "SOC-WEB-001":
            web_gen = WebScenarioGenerator(
                host=self.primary_host,
                username=self.primary_user,
                host_ip=self.primary_host_ip,
                seed=self.seed,
            )
            items = web_gen.get_events()
            if self.target_count < len(items):
                raise ValueError(
                    f"target_count ({self.target_count}) cannot be less than mandatory SOC-WEB-001 events ({len(items)})."
                )
            return items

        if self.scenario_id == "SOC-IDS-001":
            raise ValueError(
                "SOC-IDS-001 is a multi-phase scenario with a dedicated generator. "
                "Use generate_ids_phase2() or run_pipeline('SOC-IDS-001') instead of EventGenerator."
            )

        if self.scenario_id in ("SOC-TEST-001", "SOC-CUSTOM-001") or self.scenario_id.startswith("SOC-TEST") or self.scenario_id.startswith("SOC-CUSTOM"):
            # SOC-TEST-001 / Windows Endpoint Telemetry
            proc_gen = ProcessGenerator(
                host=self.primary_host,
                username=self.primary_user,
                host_ip=self.primary_host_ip,
                seed=self.seed,
                start_time=self.start_time,
            )
            intrusion_items = proc_gen.get_intrusion_sequence()

            mandatory_count = len(intrusion_items)
            if self.target_count < mandatory_count:
                raise ValueError(
                    f"target_count ({self.target_count}) cannot be less than mandatory attack events ({mandatory_count})."
                )

            noise_needed = self.target_count - mandatory_count
            noise_gen = NoiseGenerator(
                host=self.primary_host,
                username=self.primary_user,
                host_ip=self.primary_host_ip,
                seed=self.seed,
            )
            benign_items = noise_gen.get_benign_telemetry(count=noise_needed)
            return intrusion_items + benign_items

        raise ValueError(
            f"Unsupported scenario_id '{self.scenario_id}' in EventGenerator. "
            f"Supported generic scenarios: ['SOC-AI-001', 'SOC-TEST-001', 'SOC-WEB-001']. "
            f"Note: SOC-IDS-001 uses a dedicated generator (ids_phase2_generator)."
        )

    def generate(self) -> List[WindowsTelemetryEvent]:
        """
        Generate deterministically ordered list of WindowsTelemetryEvent objects.
        Guarantees mandatory attack evidence and question selectors are preserved.
        """
        base_dt = datetime.fromisoformat(self.start_time.replace("Z", "+00:00"))
        combined = self._build_scenario_items()
        combined.sort(key=lambda x: x.get("time_offset_seconds", 0))

        events: List[WindowsTelemetryEvent] = []
        current_id = self.event_id_start

        for seq, item in enumerate(combined, start=1):
            offset_secs = item.get("time_offset_seconds", 0)
            event_dt = base_dt + timedelta(seconds=offset_secs)
            ts_str = event_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            eid = f"EVT-{current_id}"
            current_id += 1

            is_windows = self.scenario_id in ("SOC-TEST-001", "SOC-WIN-001")
            event = WindowsTelemetryEvent(
                event_id=eid,
                timestamp=ts_str,
                host=item["host"],
                event_type=item["event_type"],
                username=item.get("username"),
                scenario_id=self.scenario_id,
                phase_id=self.phase_id,
                severity=item.get("severity", "low"),
                message=item.get("message"),
                sequence=seq,
                channel=item.get("channel", "Security" if is_windows else None),
                event_source=item.get(
                    "event_source",
                    "Microsoft-Windows-Security-Auditing" if is_windows else None,
                ),
                event_code=item.get("event_code"),
                # Process fields
                process_name=item.get("process_name"),
                process_id=item.get("process_id"),
                process_guid=item.get("process_guid"),
                parent_process_name=item.get("parent_process_name"),
                parent_process_id=item.get("parent_process_id"),
                command_line=item.get("command_line"),
                # Process identity attributes
                subject_user_name=item.get("subject_user_name"),
                subject_domain_name=item.get("subject_domain_name"),
                subject_logon_id=item.get("subject_logon_id"),
                subject_user_sid=item.get("subject_user_sid"),
                target_user_name=item.get("target_user_name"),
                # Scheduled Task fields
                task_name=item.get("task_name"),
                task_instance_id=item.get("task_instance_id"),
                action_name=item.get("action_name"),
                arguments=item.get("arguments"),
                task_content=item.get("task_content"),
                normalized_action=item.get("normalized_action"),
                normalized_schedule_interval=item.get("normalized_schedule_interval"),
                is_synthetic_normalized=item.get("is_synthetic_normalized"),
                normalized_task_instance_id=item.get("normalized_task_instance_id"),
                # Network fields
                source_ip=item.get("source_ip"),
                source_port=item.get("source_port"),
                destination_ip=item.get("destination_ip"),
                destination_port=item.get("destination_port"),
                protocol=item.get("protocol"),
                direction=item.get("direction"),
                # Auth fields
                logon_type=item.get("logon_type"),
                auth_package=item.get("auth_package"),
                workstation_name=item.get("workstation_name"),
                # File fields
                file_path=item.get("file_path"),
                action=item.get("action"),
                access_mask=item.get("access_mask"),
                object_type=item.get("object_type"),
                # Scenario-specific fields
                extra_data=item.get("extra_data"),
            )
            events.append(event)

        return events
