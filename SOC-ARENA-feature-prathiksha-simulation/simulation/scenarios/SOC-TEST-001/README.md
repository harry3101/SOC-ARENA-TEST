# Scenario SOC-TEST-001: Suspicious PowerShell Execution

## 1. Scenario Briefing
A security alert was triggered indicating anomalous script execution on a corporate workstation endpoint (`WS-014`).
As a SOC Analyst investigating the event telemetry in the SOC Arena Event Explorer, analyze the Windows endpoint security logs, correlate process lineage and network connections, and reconstruct the incident.

## 2. Investigation Questions
- **Q001:** Identify the hostname of the endpoint where the PowerShell process execution occurred.
- **Q002:** Identify the parent process name and PID that launched the PowerShell executable.

## 3. Investigation Scope & Guidance
- Review the provided security event logs (`events.jsonl`).
- Examine process creation hierarchies, command-line arguments, parent process IDs, and associated network/file events.
- Draw conclusions strictly from the captured telemetry evidence.
- **Collection Scope & Recurrence:** The investigation dataset covers an endpoint triage capture window from `08:00:00Z` to `08:19:15Z` (20 events). The persistence scheduled task configured with a 15-minute recurrence (`PT15M`) exhibits its initial scheduled execution at `08:19:13Z`; subsequent recurrence cycles (e.g., `08:34:13Z`) fall beyond this initial triage capture window.

> **Confidentiality Notice:** Scenario configuration (`scenario_config.json`), evidence selectors (`evidence_selectors.json`), ground-truth answers, and evaluator grading keys are confidential developer/backend-only assets and are not included in player-facing telemetry outputs.

> **Backend Conflict Check:** In this workspace, `SOC-TEST-001` aligns with Nagasai's Windows PowerShell scenario definition (`process_execution_analysis`). Note that the unmodified reference backend (`SOC-ARENA/backend/app/scenarios/soc_test_001.py`) assigns `SOC-TEST-001` to *Operation Silent Shell* (SSH brute-force); resolve that backend slot before deploying `phase-01.json` there.
