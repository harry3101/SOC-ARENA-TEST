# Scenario SOC-AI-001: AI-Driven Attack Detection in Meetings

## 1. Scenario Briefing
An enterprise video conferencing and AI meeting assistant gateway (`ConfBridgeAI`) running on `AI-AGENT-NODE01` (`172.17.0.5`) handles executive conference rooms, SAML participant sessions, automated agenda summarization, and media stream telemetry while external meeting participants, third-party transcription clients, and virtual-camera video feeds connect to live sessions.

## 2. Investigation Scope
- Inspect meeting gateway participant authentication (`web_auth`) and conference HTTP handshake logs (`participant_stream_event`, `api_access`).
- Correlate media-stream and virtual-camera telemetry (`api_access`), built-in assistant activity (`llm_inference`), and worker process creation (`process_creation`).
- Trace buffered transcript file creation (`file_event`), DNS lookups (`dns_query`), attendance database queries (`database_query`), and outbound relay connections (`network_connection`).
- All 18 events (`2026-11-10T10:00:00Z` to `2026-11-10T10:04:00Z`) are formatted for backend ingestion (`IngestEventRequest`).

> **Confidentiality Notice:** Scenario configuration (`scenario_config.json`), evidence selectors (`evidence_selectors.json`), ground-truth answers, and evaluator grading keys are strictly confidential backend/developer-only assets.
