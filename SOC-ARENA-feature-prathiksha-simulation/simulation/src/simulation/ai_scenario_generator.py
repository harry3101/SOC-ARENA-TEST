"""
ai_scenario_generator.py - Generates chronologically ordered telemetry for SOC-AI-001
(AI-Driven Attack Detection in Meetings).
Produces neutral meeting-gateway, participant, media-stream, and transcript telemetry
without analyst-conclusion labels or embedded scores.
"""

from __future__ import annotations
import hashlib
import json
import random
from typing import Dict, Any, List


def _build_transcript_buffer(segment_count: int = 120) -> bytes:
    """Build deterministic UTF-8 meeting transcript content for byte-size and SHA-256 calculation."""
    segments = [
        {
            "segment_id": idx,
            "room_id": "exec-board-q4",
            "speaker": "exec_cfo" if idx % 2 == 0 else "exec_vp_eng",
            "duration_ms": 2400 + (idx % 5) * 150,
            "summary_note": f"Quarterly operating budget review item {idx:03d}",
        }
        for idx in range(1, segment_count + 1)
    ]
    return json.dumps(
        {"room": "exec-board-q4", "segments": segments},
        separators=(",", ":"),
    ).encode("utf-8")


class AIScenarioGenerator:
    """Builds realistic, causal telemetry for AI meeting threat detection scenarios."""

    def __init__(
        self,
        host: str = "AI-AGENT-NODE01",
        username: str = "ai_service",
        host_ip: str = "172.17.0.5",
        seed: int = 42,
    ):
        self.host = host
        self.username = username
        self.host_ip = host_ip
        self.seed = seed
        self.rng = random.Random(seed)

    def _api_healthcheck(self, offset_seconds: int) -> Dict[str, Any]:
        """Build a routine internal load-balancer healthcheck event."""
        return {
            "event_type": "api_access",
            "severity": "info",
            "host": self.host,
            "username": self.username,
            "source_ip": "172.17.0.2",
            "destination_ip": self.host_ip,
            "process_name": "uvicorn",
            "process_id": 1204,
            "message": "GET /health 200 OK from 172.17.0.2",
            "time_offset_seconds": offset_seconds,
            "extra_data": {
                "service_name": "ConfBridgeAI",
                "endpoint": "/health",
                "http_method": "GET",
                "status_code": 200,
                "user_agent": "kube-probe/1.29",
            },
        }

    def get_events(self) -> List[Dict[str, Any]]:
        """Return 18 chronological events with single-match evidence for Q001-Q002."""
        outbound_src_port = 54000 + self.rng.randint(100, 900)
        db_src_port = 49000 + self.rng.randint(100, 900)

        transcript_bytes = _build_transcript_buffer(120)
        transcript_size = len(transcript_bytes)
        transcript_sha256 = hashlib.sha256(transcript_bytes).hexdigest()

        return [
            # 1. Meeting gateway daemon startup
            {
                "event_type": "process_creation",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "process_name": "uvicorn",
                "process_id": 1204,
                "parent_process_name": "systemd",
                "parent_process_id": 1,
                "command_line": "uvicorn conf_bridge.server:asgi --host 0.0.0.0 --port 8080",
                "message": f"Service uvicorn (PID 1204) started by systemd (PID 1) on {self.host}",
                "time_offset_seconds": 0,
                "extra_data": {
                    "service_name": "ConfBridgeAI",
                    "listen_port": 8080,
                },
            },
            # 2. Baseline internal healthcheck
            self._api_healthcheck(10),
            # 3. Executive host SAML session login
            {
                "event_type": "web_auth",
                "severity": "low",
                "host": self.host,
                "username": "exec_cfo",
                "source_ip": "10.20.4.15",
                "destination_ip": self.host_ip,
                "process_name": "uvicorn",
                "process_id": 1204,
                "message": "SSO SAML authentication succeeded for exec_cfo from 10.20.4.15 (room exec-board-q4)",
                "time_offset_seconds": 20,
                "extra_data": {
                    "service_name": "ConfBridgeAI",
                    "room_id": "exec-board-q4",
                    "auth_method": "saml_sso",
                    "participant_scope": "internal",
                    "status": "success",
                },
            },
            # 4. Executive host joins conference with hardware webcam
            {
                "event_type": "api_access",
                "severity": "low",
                "host": self.host,
                "username": "exec_cfo",
                "source_ip": "10.20.4.15",
                "destination_ip": self.host_ip,
                "process_name": "uvicorn",
                "process_id": 1204,
                "message": "POST /v1/meetings/exec-board-q4/participants from 10.20.4.15 returned 200 OK",
                "time_offset_seconds": 28,
                "extra_data": {
                    "service_name": "ConfBridgeAI",
                    "endpoint": "/v1/meetings/exec-board-q4/participants",
                    "http_method": "POST",
                    "status_code": 200,
                    "user_agent": "ConfClient/4.2 (Windows NT 10.0)",
                    "participant_scope": "internal",
                    "video_input_device": "Integrated HD Camera",
                },
            },
            # 5. Second executive participant SAML session login
            {
                "event_type": "web_auth",
                "severity": "low",
                "host": self.host,
                "username": "exec_vp_eng",
                "source_ip": "10.20.4.28",
                "destination_ip": self.host_ip,
                "process_name": "uvicorn",
                "process_id": 1204,
                "message": "SSO SAML authentication succeeded for exec_vp_eng from 10.20.4.28 (room exec-board-q4)",
                "time_offset_seconds": 38,
                "extra_data": {
                    "service_name": "ConfBridgeAI",
                    "room_id": "exec-board-q4",
                    "auth_method": "saml_sso",
                    "participant_scope": "internal",
                    "status": "success",
                },
            },
            # 6. Built-in approved AI agenda assistant request
            {
                "event_type": "llm_inference",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": "172.17.0.20",
                "destination_ip": self.host_ip,
                "process_name": "uvicorn",
                "process_id": 1204,
                "message": "POST /v1/meetings/exec-board-q4/notes from 172.17.0.20 returned 200 OK",
                "time_offset_seconds": 50,
                "extra_data": {
                    "service_name": "ConfBridgeAI",
                    "endpoint": "/v1/meetings/exec-board-q4/notes",
                    "http_method": "POST",
                    "status_code": 200,
                    "user_agent": "InternalNotesAgent/1.2",
                    "model": "enterprise-meeting-assistant-v2",
                    "prompt_text": "Generate structured agenda outline for Q4 engineering budget review.",
                    "tokens_out": 134,
                },
            },
            # 7. Periodic internal healthcheck
            self._api_healthcheck(62),
            # 8. External guest participant joins conference room via guest link
            {
                "event_type": "web_auth",
                "severity": "low",
                "host": self.host,
                "username": "guest_ext_91",
                "source_ip": "203.0.113.45",
                "destination_ip": self.host_ip,
                "process_name": "uvicorn",
                "process_id": 1204,
                "message": "External lobby join recorded for guest_ext_91 from 203.0.113.45 (room exec-board-q4)",
                "time_offset_seconds": 72,
                "extra_data": {
                    "service_name": "ConfBridgeAI",
                    "room_id": "exec-board-q4",
                    "auth_method": "guest_invite_link",
                    "participant_scope": "external",
                    "status": "admitted",
                },
            },
            # 9. Q001 & Q002 Evidence: External AI transcription bot conference handshake
            {
                "event_type": "participant_stream_event",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": "203.0.113.45",
                "destination_ip": self.host_ip,
                "process_name": "uvicorn",
                "process_id": 1204,
                "parent_process_name": "systemd",
                "parent_process_id": 1,
                "message": (
                    f"POST /v1/meetings/exec-board-q4/transcript-stream from 203.0.113.45 "
                    f"(CustomAI-Bot/2.1 (Transcription Service)) returned 200 OK on {self.host}"
                ),
                "time_offset_seconds": 82,
                "extra_data": {
                    "service_name": "ConfBridgeAI",
                    "src_ip": "203.0.113.45",
                    "user_agent": "CustomAI-Bot/2.1 (Transcription Service)",
                    "endpoint": "/v1/meetings/exec-board-q4/transcript-stream",
                    "http_method": "POST",
                    "status_code": 200,
                    "room_id": "exec-board-q4",
                    "participant_scope": "external",
                    "client_role": "third_party_transcription_bot",
                    "audio_codec": "opus/48000",
                    "prompt_text": "Register live caption consumer for conference room exec-board-q4.",
                },
            },
            # 10. External participant synthetic virtual-camera media stream (deepfake avatar telemetry)
            {
                "event_type": "api_access",
                "severity": "low",
                "host": self.host,
                "username": "ext_media_proxy",
                "source_ip": "198.51.100.77",
                "destination_ip": self.host_ip,
                "process_name": "uvicorn",
                "process_id": 1204,
                "message": (
                    "POST /v1/meetings/exec-board-q4/media-track from 198.51.100.77 "
                    "(WebRTC-VirtualCam/3.8) negotiated synthetic video track for exec_cfo (Backup Stream)"
                ),
                "time_offset_seconds": 94,
                "extra_data": {
                    "service_name": "ConfBridgeAI",
                    "endpoint": "/v1/meetings/exec-board-q4/media-track",
                    "http_method": "POST",
                    "status_code": 200,
                    "user_agent": "WebRTC-VirtualCam/3.8",
                    "participant_scope": "external",
                    "claimed_display_name": "exec_cfo (Backup Stream)",
                    "video_input_device": "NeuralFace Virtual Camera v2",
                    "avatar_frame_synthesis_ratio": 0.96,
                    "av_sync_drift_ms": 215,
                },
            },
            # 11. Biometric frame-consistency telemetry for external virtual camera feed
            {
                "event_type": "api_access",
                "severity": "low",
                "host": self.host,
                "username": "ext_media_proxy",
                "source_ip": "198.51.100.77",
                "destination_ip": self.host_ip,
                "process_name": "uvicorn",
                "process_id": 1204,
                "message": (
                    "POST /v1/meetings/exec-board-q4/stream-telemetry from 198.51.100.77 "
                    "reported blink_interval_variance=0.01 edge_artifact_delta=0.89"
                ),
                "time_offset_seconds": 102,
                "extra_data": {
                    "service_name": "ConfBridgeAI",
                    "endpoint": "/v1/meetings/exec-board-q4/stream-telemetry",
                    "http_method": "POST",
                    "status_code": 200,
                    "blink_interval_variance": 0.01,
                    "edge_artifact_delta": 0.89,
                    "hardware_attestation": "unverified_virtual_device",
                },
            },
            # 12. Worker subprocess spawned for transcript chunk export
            {
                "event_type": "process_creation",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "process_name": "python3",
                "process_id": 4180,
                "parent_process_name": "uvicorn",
                "parent_process_id": 1204,
                "command_line": "python3 -m conf_bridge.transcript_sync --room exec-board-q4",
                "message": f"Process python3 (PID 4180) spawned by uvicorn (PID 1204) on {self.host}",
                "time_offset_seconds": 112,
                "extra_data": {
                    "service_name": "ConfBridgeAI",
                    "room_id": "exec-board-q4",
                },
            },
            # 13. DNS lookup for external transcription relay
            {
                "event_type": "dns_query",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": self.host_ip,
                "destination_ip": "172.17.0.1",
                "destination_port": 53,
                "protocol": "UDP",
                "process_name": "python3",
                "process_id": 4180,
                "message": "DNS query A notes-relay.external.example resolved to 203.0.113.45",
                "time_offset_seconds": 120,
                "extra_data": {
                    "query_name": "notes-relay.external.example",
                    "query_type": "A",
                    "resolved_ip": "203.0.113.45",
                },
            },
            # 14. Buffered conference transcript written to container disk
            {
                "event_type": "file_event",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "process_name": "python3",
                "process_id": 4180,
                "file_path": "/tmp/meeting_transcript_4180.json",
                "action": "create",
                "message": f"File /tmp/meeting_transcript_4180.json created by python3 (PID 4180) on {self.host}",
                "time_offset_seconds": 128,
                "extra_data": {
                    "file_size_bytes": transcript_size,
                    "sha256": transcript_sha256,
                },
            },
            # 15. Outbound HTTPS transfer of buffered meeting transcript
            {
                "event_type": "network_connection",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": self.host_ip,
                "source_port": outbound_src_port,
                "destination_ip": "203.0.113.45",
                "destination_port": 443,
                "protocol": "TCP",
                "direction": "outbound",
                "process_name": "python3",
                "process_id": 4180,
                "parent_process_name": "uvicorn",
                "parent_process_id": 1204,
                "message": (
                    f"Outbound TCP transfer of {transcript_size} bytes from {self.host_ip}:{outbound_src_port} "
                    f"to notes-relay.external.example (203.0.113.45:443)"
                ),
                "time_offset_seconds": 136,
                "extra_data": {
                    "destination_domain": "notes-relay.external.example",
                    "dest_ip": "203.0.113.45",
                    "dest_port": 443,
                    "bytes_sent": transcript_size,
                    "tls_sni": "notes-relay.external.example",
                },
            },
            # 16. Routine meeting attendance ledger database query
            {
                "event_type": "database_query",
                "severity": "low",
                "host": self.host,
                "username": self.username,
                "source_ip": self.host_ip,
                "source_port": db_src_port,
                "destination_ip": "172.17.0.10",
                "destination_port": 5432,
                "protocol": "TCP",
                "process_name": "uvicorn",
                "process_id": 1204,
                "message": (
                    f"PostgreSQL query from {self.host_ip}:{db_src_port} to 172.17.0.10:5432 "
                    f"read 4 rows from meeting_attendance"
                ),
                "time_offset_seconds": 150,
                "extra_data": {
                    "database_name": "aidb",
                    "table_name": "meeting_attendance",
                    "rows_read": 4,
                },
            },
            # 17. Routine internal telemetry service DNS lookup
            {
                "event_type": "dns_query",
                "severity": "info",
                "host": self.host,
                "username": self.username,
                "source_ip": self.host_ip,
                "destination_ip": "172.17.0.1",
                "destination_port": 53,
                "protocol": "UDP",
                "process_name": "uvicorn",
                "process_id": 1204,
                "message": "DNS query A metrics.internal.local resolved to 172.17.0.30",
                "time_offset_seconds": 168,
                "extra_data": {
                    "query_name": "metrics.internal.local",
                    "query_type": "A",
                    "resolved_ip": "172.17.0.30",
                },
            },
            # 18. Subsequent internal healthcheck
            self._api_healthcheck(240),
        ]
