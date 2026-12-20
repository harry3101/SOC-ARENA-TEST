# SOC-IDS-001: 5-Phase Cyber Kill Chain - IDS Compromise & Lateral Pivot

## Scenario Overview
This scenario models a complete 5-phase cyber kill chain investigation:
- **Phase 1: Initial Access & Foothold (`WS-014`):** PowerShell scripting automation foothold established on workstation `WS-014`, uncovering credentials for internal network services.
- **Phase 2: IDS Access & Signature Suppression (`IDS-SENSOR-01`):** The adversary accesses `IDS-SENSOR-01` via SSH, disables alert rules (SID 2018932), suppresses lateral movement signatures (SID 2024101) in `/etc/suricata/threshold.config`, and triggers a non-blocking ruleset reload.
- **Phase 3: Internal Server Pivot & Privilege Modification (`SRV-INT-01`):** Authentication from the IDS sensor to internal server `SRV-INT-01` over SSH, followed by privilege alteration (`usermod -aG sudo srv_admin`).
- **Phase 4: Database Query & Data Export (`DB-SRV-01` & `SRV-INT-01`):** Service-account authentication (`db_backup_svc`) to PostgreSQL on `DB-SRV-01`, running a client-side `\copy` to extract customer records to `/tmp/customer_export.csv` on `SRV-INT-01`.
- **Phase 5: Staging & Unauthorized Exfiltration (`SRV-INT-01`):** Archive staging of exported records into `/tmp/archive.tar.gz` and an outbound HTTP transfer attempt to external destination `203.0.113.80:8080`.

---

## Infrastructure & Hosts
| Hostname | IP Address | Operating System | Primary Role |
| :--- | :--- | :--- | :--- |
| `WS-014` | 10.20.1.14 | Windows 10 Workstation | Initial Foothold Workstation |
| `IDS-SENSOR-01` | 10.20.1.50 | Ubuntu Linux 22.04 LTS | Suricata IDS Sensor |
| `SRV-INT-01` | 10.20.2.10 | Ubuntu Linux 22.04 LTS | Internal Application Server |
| `DB-SRV-01` | 10.20.2.20 | Debian Linux 12 | PostgreSQL Database Server |
| *External Target* | 203.0.113.80 | External Host | Exfiltration Destination (`:8080`) |

---

## Scenario Definitions & Phase Files
Located in `simulation/scenarios/SOC-IDS-001/`:
- `SOC-IDS-001.json` & `SOC-IDS-001-v2.json`: Unified scenario specifications containing the complete 5-phase timeline (100 events).
- `questions.json`: Player-facing investigation questions specifically targeting Phase 2 (Q001–Q005: SSH connection, authentication, rule search, threshold file modification, and rule reload).
- `hints.json`: Multi-tier analyst hints for Phase 2 questions.
- `evidence_selectors.json`: Automated evaluation selector rules for Phase 2 questions (Q001–Q005).
- `scenario_config.json`: Confidential configuration, scoring, and weights for the Phase 2 challenge.
- `phases/`:
  - `SOC-IDS-001-PHASE-01.json`: Phase 1 event definitions (Foothold on `WS-014`, 20 events).
  - `SOC-IDS-001-PHASE-02.json`: Phase 2 event definitions (IDS compromise on `IDS-SENSOR-01`, 20 events - scored via Q001–Q005).
  - `SOC-IDS-001-PHASE-03.json`: Phase 3 event definitions (Internal pivot to `SRV-INT-01`, 20 events).
  - `SOC-IDS-001-PHASE-04.json`: Phase 4 event definitions (Database query & export on `DB-SRV-01`, 20 events).
  - `SOC-IDS-001-PHASE-05.json`: Phase 5 event definitions (Staging & exfiltration attempt on `SRV-INT-01`, 20 events).
  - `PHASE-01/` to `PHASE-05/`: Subphase directories containing log files partitioned into the Cyber Kill Chain stages (`RECON`, `INITIAL_ACCESS`, `EXECUTION`, `EXFILTRATION`) as tracked in the Analyst Console.
- `subphases_manifest.json`: Manifest indexing every event ID to its parent phase, subphase, and file path.

> **Note on Question Bank Scope:** The automated question bank (`questions.json`) and selectors (`evidence_selectors.json`) in this release specifically assess **Phase 2 (IDS Detection Rule Suppression)**. Phases 1, 3, 4, and 5 provide the complete 100-event scenario telemetry for end-to-end investigation and narrative continuity, but do not contain standalone scored question/selector sets in this project.

---

## Ingestion & Telemetry Artifacts Guide

### Which file should be ingested?

Depending on your backend integration target, select the appropriate file:

1. **For the Scored Phase 2 Challenge (`Q001`–`Q005` Evaluation):**
   - **`output/SOC-IDS-001/events.jsonl`** (identical to `phase-02-events.jsonl`): 20 events in `IngestEventRequest` format covering the foothold-to-sensor pivot and detection rule suppression. This file satisfies all 5 evidence selectors for `Q001`–`Q005`.
   - **`output/SOC-IDS-001/evaluator_events.json`** (identical to `phase-02-evaluator_events.json`): Flat normalized format for `ChallengeEvaluator`.
   - **`output/SOC-IDS-001/phase-02.json`**: Replay plan for the attacker playback engine.
   - **`output/SOC-IDS-001/SOC-IDS-001-phase-02.json`**: Backend investigation integration wrapper with question prompt and exit gate metadata.

2. **For Full 5-Phase Scenario Ingestion (Complete 100-Event Kill Chain):**
   - **`scenarios/SOC-IDS-001/SOC-IDS-001.json`** (or `SOC-IDS-001-v2.json`): Complete unified scenario containing all 100 chronologically ordered events across all 5 phases.
   - **`scenarios/SOC-IDS-001/phases/`**: Individual 20-event phase source files:
     - `SOC-IDS-001-PHASE-01.json` (Phase 1, 20 events)
     - `SOC-IDS-001-PHASE-02.json` (Phase 2, 20 events)
     - `SOC-IDS-001-PHASE-03.json` (Phase 3, 20 events)
     - `SOC-IDS-001-PHASE-04.json` (Phase 4, 20 events)
     - `SOC-IDS-001-PHASE-05.json` (Phase 5, 20 events)
   - **`output/SOC-IDS-001/SOC-IDS-001-phase-0X-integration.json`**: Output wrappers for phases 02 through 05 with dedicated investigation prompts and exit gate definitions.

> [!IMPORTANT]
> `output/SOC-IDS-001/events.jsonl` intentionally contains the **20 Phase 2 events** required by the scoring suite (`validate_events.py` and `questions.json`). To ingest the complete 100-event sequence into a SIEM or database, ingest the array from `scenarios/SOC-IDS-001/SOC-IDS-001.json` or iterate over `scenarios/SOC-IDS-001/phases/*.json`.

---

## Cyber Kill Chain Subphase Hierarchy
Each parent phase's 20 logs are subdivided into the relevant Cyber Kill Chain subphases displayed in the SOC Arena Analyst Console (`RECON`, `INITIAL ACCESS`, `EXECUTION`, `EXFILTRATION`):

| Parent Phase | Subphases Present | Subphase Files | Event Count |
| :--- | :--- | :--- | :--- |
| **`PHASE-01`** | `INITIAL_ACCESS`, `RECON`, `EXECUTION`, `EXFILTRATION` | `01-INITIAL_ACCESS.json`, `02-RECON.json`, `03-EXECUTION.json`, `04-EXFILTRATION.json` | 3 + 10 + 7 + 0 = 20 |
| **`PHASE-02`** | `INITIAL_ACCESS`, `RECON`, `EXECUTION`, `EXFILTRATION` | `01-INITIAL_ACCESS.json`, `02-RECON.json`, `03-EXECUTION.json`, `04-EXFILTRATION.json` | 6 + 8 + 6 + 0 = 20 |
| **`PHASE-03`** | `INITIAL_ACCESS`, `RECON`, `EXECUTION`, `EXFILTRATION` | `01-INITIAL_ACCESS.json`, `02-RECON.json`, `03-EXECUTION.json`, `04-EXFILTRATION.json` | 5 + 10 + 5 + 0 = 20 |
| **`PHASE-04`** | `INITIAL_ACCESS`, `RECON`, `EXECUTION`, `EXFILTRATION` | `01-INITIAL_ACCESS.json`, `02-RECON.json`, `03-EXECUTION.json`, `04-EXFILTRATION.json` | 4 + 10 + 6 + 0 = 20 |
| **`PHASE-05`** | `RECON`, `INITIAL_ACCESS`, `EXECUTION`, `EXFILTRATION` | `01-RECON.json`, `02-INITIAL_ACCESS.json`, `03-EXECUTION.json`, `04-EXFILTRATION.json` | 10 + 0 + 8 + 2 = 20 |

To inspect or validate the full Phase → Subphase → Logs hierarchy in order:
```bash
python simulation/scripts/soc_ids_001_ai_simulator.py --validate-dir simulation/scenarios/SOC-IDS-001/phases/ --display-hierarchy
```

---

## Validation
To validate `SOC-IDS-001` across all phases, selectors, and causality requirements:
```bash
python simulation/scripts/validate_events.py --scenario SOC-IDS-001
```
Or validate all scenarios across the entire repository:
```bash
python simulation/scripts/validate_events.py --all
```
