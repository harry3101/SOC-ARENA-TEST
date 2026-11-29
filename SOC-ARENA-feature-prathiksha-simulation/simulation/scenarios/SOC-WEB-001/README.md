# Scenario SOC-WEB-001: Web Application Execution Investigation

## 1. Scenario Briefing
An Apache web server (`WEB-SRV-01`, `10.20.1.15`) running a PHP web application records routine static asset fetches, browsing, and authentication activity alongside HTTP form submissions and unexpected child processes spawned by `apache2`.

## 2. Investigation Scope
- Inspect HTTP access (`web_access`) and web authentication (`web_auth`) telemetry.
- Correlate `POST` request timestamps with Linux process creation (`process_creation`) and ICMP network telemetry (`network_connection`).
- All 16 events (`2026-11-09T15:36:40Z` to `2026-11-09T15:40:30Z`) are formatted for backend ingestion (`IngestEventRequest`).

> **Confidentiality Notice:** Scenario configuration (`scenario_config.json`), evidence selectors (`evidence_selectors.json`), ground-truth answers, and evaluator grading keys are strictly confidential backend/developer-only assets.
