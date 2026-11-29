"""
windows_events.py - Canonical telemetry event models for SOC Arena.
Supports multi-scenario telemetry (Windows endpoint, AI security, Web attack)
formatted for direct ingestion by the SOC Arena backend (`IngestEventRequest`).
"""

from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Optional, Dict, Any

from .evaluator_normalizer import normalize_event_for_evaluator


@dataclass
class WindowsTelemetryEvent:
    """Unified telemetry model supporting Windows, AI, and Web scenario events."""
    event_id: str
    timestamp: str
    host: str
    event_type: str
    username: Optional[str] = None
    scenario_id: str = "SOC-TEST-001"
    phase_id: str = "PHASE-01"
    severity: str = "low"
    message: Optional[str] = None
    sequence: int = 1

    # Windows Event Log attributes (inside data payload for backend ingestion)
    channel: Optional[str] = None
    event_source: Optional[str] = None
    event_code: Optional[str] = None

    # Process Creation attributes
    process_name: Optional[str] = None
    process_id: Optional[int] = None
    process_guid: Optional[str] = None
    parent_process_name: Optional[str] = None
    parent_process_id: Optional[int] = None
    command_line: Optional[str] = None

    # Subject & Target identity attributes (Windows Security 4688 / 4698)
    subject_user_name: Optional[str] = None
    subject_domain_name: Optional[str] = None
    subject_logon_id: Optional[str] = None
    subject_user_sid: Optional[str] = None
    target_user_name: Optional[str] = None

    # Scheduled Task attributes
    task_name: Optional[str] = None
    task_instance_id: Optional[str] = None
    action_name: Optional[str] = None
    arguments: Optional[str] = None
    task_content: Optional[str] = None
    normalized_action: Optional[str] = None
    normalized_schedule_interval: Optional[str] = None
    is_synthetic_normalized: Optional[bool] = None

    # Normalized process-task correlation
    normalized_task_instance_id: Optional[str] = None

    # Network Connection attributes
    source_ip: Optional[str] = None
    source_port: Optional[int] = None
    destination_ip: Optional[str] = None
    destination_port: Optional[int] = None
    protocol: Optional[str] = None
    direction: Optional[str] = None

    # Authentication attributes
    logon_type: Optional[int] = None
    auth_package: Optional[str] = None
    workstation_name: Optional[str] = None

    # File attributes
    file_path: Optional[str] = None
    action: Optional[str] = None
    access_mask: Optional[str] = None
    object_type: Optional[str] = None

    # Scenario-specific extension fields preserved inside `data`
    extra_data: Optional[Dict[str, Any]] = None

    def build_message(self) -> str:
        """Return explicit message or synthesize a neutral, factual log line."""
        if self.message:
            return self.message
        if self.event_type in ("process_creation", "sysmon_process_create", "scheduled_process_execution"):
            cmd = f" ({self.command_line})" if self.command_line else ""
            parent = (
                f" spawned by {self.parent_process_name} (PID {self.parent_process_id})"
                if self.parent_process_name
                else ""
            )
            return f"Process {self.process_name} (PID {self.process_id}){parent} on {self.host}{cmd}"
        if self.event_type == "network_connection":
            return (
                f"Network {self.protocol or 'TCP'} {self.direction or 'outbound'} "
                f"{self.process_name} {self.source_ip}:{self.source_port} -> "
                f"{self.destination_ip}:{self.destination_port} on {self.host}"
            )
        if self.event_type == "authentication":
            return (
                f"Authentication event {self.event_code or ''} for {self.username} "
                f"on {self.host} (LogonType {self.logon_type}, source {self.source_ip})"
            )
        if self.event_type == "file_event":
            return (
                f"File {self.action or 'operation'} on {self.file_path} "
                f"by {self.process_name} (PID {self.process_id}) on {self.host}"
            )
        if self.event_type == "scheduled_task":
            return (
                f"Scheduled task {self.task_name} (Event {self.event_code}) "
                f"under {self.username} on {self.host}"
            )
        return f"{self.event_type} event {self.event_id} on {self.host}"

    def to_ingest_dict(self) -> Dict[str, Any]:
        """Serialize to exact SOC-ARENA backend IngestEventRequest format."""
        raw = asdict(self)
        extra = raw.pop("extra_data", None) or {}
        record_id = f"{self.scenario_id}-{self.phase_id}-{self.sequence:04d}"

        excluded_from_data = {
            "scenario_id", "phase_id", "severity", "message", "sequence",
            "host", "event_id", "timestamp", "event_type", "username",
            "source_ip", "destination_ip", "process_name", "parent_process_name",
            "parent_process_id",
        }

        data: Dict[str, Any] = {"host": self.host}
        for k, v in raw.items():
            if v is not None and k not in excluded_from_data:
                data[k] = v

        if self.parent_process_id is not None:
            data["parent_process_id"] = str(self.parent_process_id)

        for ek, ev in extra.items():
            if ev is not None:
                data[ek] = ev

        return {
            "id": record_id,
            "scenario_id": self.scenario_id,
            "phase_id": self.phase_id,
            "timestamp": self.timestamp,
            "event_type": self.event_type,
            "event_id": self.event_id,
            "severity": self.severity,
            "hostname": self.host,
            "username": self.username,
            "source_ip": self.source_ip,
            "destination_ip": self.destination_ip,
            "process_name": self.process_name,
            "parent_process_name": self.parent_process_name,
            "parent_process_id": str(self.parent_process_id) if self.parent_process_id is not None else None,
            "message": self.build_message(),
            "sequence": self.sequence,
            "data": data,
        }

    def to_dict(self) -> Dict[str, Any]:
        """Default serialization matches backend ingestion format."""
        return self.to_ingest_dict()

    def to_flat_dict(self) -> Dict[str, Any]:
        """Normalize event into flat ChallengeEvaluator view resolving host from data.host or hostname."""
        return normalize_event_for_evaluator(self.to_ingest_dict(), default_host=self.host)


TelemetryEvent = WindowsTelemetryEvent


@dataclass
class WindowsProcessEvent:
    """Backwards-compatible convenience class for process creation events."""
    event_id: str
    timestamp: str
    host: str
    event_type: str = "process_creation"
    process_name: Optional[str] = None
    process_id: Optional[int] = None
    parent_process_name: Optional[str] = None
    parent_process_id: Optional[int] = None
    username: str = "analyst-user"
    command_line: Optional[str] = None
    channel: str = "Security"
    event_source: str = "Microsoft-Windows-Security-Auditing"
    event_code: Optional[str] = "4688"

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        return {k: v for k, v in data.items() if v is not None}
