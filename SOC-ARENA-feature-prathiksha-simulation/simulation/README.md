# SOC Arena – Synthetic Log Generation Module

**Author:** Prathiksha  
**Scope:** Standalone Synthetic Security Log Generation, Validation & Backend-Compatible Export  
**Supported Scenarios:** `SOC-TEST-001`, `SOC-AI-001`, `SOC-WEB-001`, `SOC-IDS-001`

---

## 1. Objective
Generate realistic, chronologically ordered, technically consistent synthetic SOC logs across all assigned SOC Arena scenarios, formatted strictly for ingestion by the existing SOC Arena backend (`POST /api/internal/events` / `IngestEventRequest`) and replay via the backend attacker engine (`phase-01.json`).

> **Architecture Boundary (Log Generation Only):** This project intentionally contains **no** backend API server, database, authentication controller, answer-grading backend, or SIEM UI. All ingestion, storage, phase timing, evaluation, and display are handled by the existing SOC Arena backend and frontend.

> **Confidentiality & Developer-Only Assets:** `scenarios/<ID>/scenario_config.json` and `scenarios/<ID>/evidence_selectors.json` are confidential developer/backend-only configuration files used during generation and validation. Player-facing output artifacts (`events.jsonl`, `phase-01.json`, `generation_report.json`) never embed ground-truth answers or question-to-event ID mappings.

---

## 2. Scenario ID Alignment & Conflict Check
- **`SOC-TEST-001` (Nagasai Scenario Engine Alignment & Backend Conflict Check)**: In Nagasai's scenario definition (`scenarios/SOC-TEST-001`), **`SOC-TEST-001`** is **Suspicious PowerShell Execution Investigation** (`process_execution_analysis`, host `WS-014`). This generator produces the Windows scenario under **`SOC-TEST-001`** with `hostname` at the top level and `host` / `process_id` inside `data`, plus an evaluator normalization helper (`evaluator_normalizer.py`) so Nagasai's `ChallengeEvaluator` resolves `host` reliably from `data.host` or `hostname`.
  - **Conflict Warning:** In the unmodified reference backend (`SOC-ARENA/backend/app/scenarios/soc_test_001.py` and `attacker/scenarios/SOC-TEST-001/phase-01.json`), `SOC-TEST-001` is assigned to *Operation Silent Shell* (SSH brute-force). Do **not** blindly overwrite that backend definition—align the backend scenario registration to Nagasai's `SOC-TEST-001` (or map it explicitly) before replaying `output/SOC-TEST-001/phase-01.json` in the backend and SIEM dashboard.
- **`SOC-AI-001`**: AI-Driven Attack Detection in Meetings (conference gateway, external participant join, transcription bot handshake, synthetic virtual-camera telemetry, and transcript relay).
- **`SOC-WEB-001`**: Web Application Command Injection (Apache HTTP access, ICMP diagnostic, & Linux `apache2` process telemetry).
- **`SOC-IDS-001`**: 5-Phase Hybrid Attack Chains – Log Triage & Artifact Decryption (`SOC_Arena_Hackathon_Attack_Chains___Developer_Guide.pdf`): (1) Phishing-to-Session Hijack (`WS-014`, IdP/OAuth/Proxy), (2) Exposed Service-to-Lateral Pivot (`WEB-DMZ-01` → `SRV-APP-04`), (3) Secret Staging-to-Encoded Payload (`evidence/backup_helper.conf`), (4) Command Tunnel-to-Encrypted Artifact (`evidence/sync_decoder.py`), and (5) Data Exfiltration-to-Service Disruption (`DB-SRV-01` / `SRV-APP-04` → `203.0.113.80`). 500 events total (100/phase, 85% benign baseline).

---

## 3. Project Structure
```text
simulation/
├── README.md                              # Project documentation & backend integration notes
├── requirements.txt                       # Dependencies (pyyaml, jsonschema, pytest, xmlschema)
├── pytest.ini                             # Pytest configuration
│
├── config/
│   ├── settings.yaml                      # Global generator settings & Windows baseline processes
│   ├── event_schema.json                  # Backend IngestEventRequest + scenario telemetry schema
│   └── task_scheduler.xsd                 # Windows Task Scheduler XML auditing subset (Event 4698)
│
├── scenarios/
│   ├── SOC-TEST-001/                      # Windows PowerShell investigation (Nagasai scenario engine)
│   │   ├── scenario.json
│   │   ├── questions.json                 # Player-facing investigation prompts
│   │   ├── hints.json                     # Player-facing investigation hints
│   │   ├── evidence_selectors.json        # CONFIDENTIAL backend/developer-only selector definitions
│   │   ├── scenario_config.json           # CONFIDENTIAL backend/developer-only generator config
│   │   └── README.md
│   ├── SOC-AI-001/                        # AI agent investigation
│   │   ├── scenario.json
│   │   ├── questions.json                 # Player-facing investigation prompts
│   │   ├── hints.json                     # Player-facing investigation hints
│   │   ├── evidence_selectors.json        # CONFIDENTIAL backend/developer-only selector definitions
│   │   ├── scenario_config.json           # CONFIDENTIAL backend/developer-only generator config
│   │   └── README.md
│   ├── SOC-WEB-001/                       # Web command execution investigation
│   │   ├── scenario.json
│   │   ├── questions.json                 # Player-facing investigation prompts
│   │   ├── hints.json                     # Player-facing investigation hints
│   │   ├── evidence_selectors.json        # CONFIDENTIAL backend/developer-only selector definitions
│   │   ├── scenario_config.json           # CONFIDENTIAL backend/developer-only generator config
│   │   └── README.md
│   └── SOC-IDS-001/                       # 5-Phase Hybrid Attack Chains scenario (500 events)
│       ├── scenario.json
│       ├── scenario_config.json           # Phase 2 hybrid scenario configuration (100 events)
│       ├── questions.json                 # Player-facing investigation prompts
│       ├── hints.json                     # Player-facing investigation hints
│       ├── evidence_selectors.json        # Question-to-event selector definitions
│       ├── SOC-IDS-001.json               # Full unified 5-phase scenario (500 events)
│       ├── SOC-IDS-001-v2.json            # V2 unified 5-phase scenario (500 events)
│       ├── subphases_manifest.json        # Synchronized 500-event subphase index
│       ├── evidence/                      # Read-only challenge artifacts (backup_helper.conf, sync_decoder.py)
│       ├── phases/                        # Flat phase JSONs & PHASE-01..05 subphase directories
│       ├── legacy_baseline/               # Preserved snapshot of the original 100-event IDS storyline
│       └── README.md
│
├── src/
│   └── simulation/
│       ├── __init__.py
│       ├── main.py                        # Multi-scenario generation pipeline runner
│       ├── windows_events.py              # Backend-compatible telemetry event models
│       ├── event_generator.py             # Scenario generator orchestrator
│       ├── process_generator.py           # SOC-TEST-001 Windows process & scheduled task sequence
│       ├── noise_generator.py             # SOC-TEST-001 benign workstation baseline
│       ├── ai_scenario_generator.py       # SOC-AI-001 neutral AI service telemetry generator
│       ├── web_scenario_generator.py      # SOC-WEB-001 web server telemetry generator
│       ├── timestamp_generator.py         # UTC ISO-8601 timestamp helpers
│       ├── guid_utils.py                  # Deterministic GUID utilities
│       ├── evaluator_normalizer.py        # Resolves host from data.host or top-level hostname
│       └── event_exporter.py              # Exports events.jsonl, phase-01.json, generation_report.json
│
├── scripts/
│   ├── generate_events.py                 # Generate logs for one (--scenario) or --all scenarios
│   ├── generate_ids_phase2.py             # Dedicated exporter for SOC-IDS-001 Phase 2 (100 hybrid events)
│   ├── generate_hybrid_attack_chains.py   # Reproducible 5-phase hybrid generator (seed=20261219)
│   ├── verify_hybrid_chains.py            # Verifies 5 phases, manifests, read-only evidence & 5 flags
│   └── validate_events.py                 # Validates backend ingestion schema, selectors & causality
│
├── output/
│   ├── SOC-TEST-001/                      # events.jsonl, phase-01.json, evaluator_events.json, generation_report.json
│   ├── SOC-AI-001/                        # events.jsonl, phase-01.json, evaluator_events.json, generation_report.json
│   ├── SOC-WEB-001/                       # events.jsonl, phase-01.json, evaluator_events.json, generation_report.json
│   └── SOC-IDS-001/                       # events.jsonl, phase-02 replay, phases 03-05 outputs & integrations
│
└── tests/
    ├── test_event_exporter.py
    ├── test_event_generator.py
    ├── test_event_schema.py
    └── test_event_validator.py
```

---

## 4. Backend Ingestion & Attacker Replay Integration

### A. Direct Ingestion (`events.jsonl`)
Every line in `output/<SCENARIO_ID>/events.jsonl` conforms strictly to the SOC Arena backend `IngestEventRequest` Pydantic schema (`id`, `scenario_id`, `phase_id`, `timestamp`, `event_type`, `event_id`, `severity`, `hostname`, `username`, `source_ip`, `destination_ip`, `process_name`, `parent_process_name`, `parent_process_id`, `message`, `sequence`, `data`). Scenario-specific telemetry and custom selector fields live inside `data`, allowing backend `QuestionService` flattening (`{**event["data"], **event}`) to resolve every dynamic selector seamlessly.

> [!NOTE]
> **SOC-IDS-001 Ingestion Targets:**
> - For active **Phase 2 (Exposed Service-to-Lateral Pivot)** ingestion, use `output/SOC-IDS-001/events.jsonl` (100 events: 85 benign, 15 chain) and matching `phase-02.json`, `evaluator_events.json`, `SOC-IDS-001-phase-02.json`, and `phase-02-investigation.json`.
> - For the complete **500-event 5-phase Hybrid Attack Chains** dataset, ingest `scenarios/SOC-IDS-001/SOC-IDS-001.json` or iterate over `scenarios/SOC-IDS-001/phases/SOC-IDS-001-PHASE-*.json` (100 events each). Read-only decryption artifacts live in `scenarios/SOC-IDS-001/evidence/` and `output/SOC-IDS-001/evidence/`. The original snapshot is archived in `scenarios/SOC-IDS-001/legacy_baseline/`.

### B. Attacker Replay Plans (`phase-01.json`)
Each scenario also exports `output/{scenario_id}/phase-01.json` matching the backend attacker `PhasePlan` schema (`offset` in `0.0..1.0`, `events[]` with `data`, preserving per-event `hostname`, `source_ip`, and `destination_ip` inside `data`).

### C. Normalized Evaluator Export (`evaluator_events.json`)
Alongside the backend-compatible `events.jsonl` and `phase-01.json`, each scenario exports a separate flat copy (`output/{scenario_id}/evaluator_events.json`) produced by [`evaluator_normalizer.py`](src/simulation/evaluator_normalizer.py) so `ChallengeEvaluator` selectors (e.g., `host`, `src_ip`, `uri_path`) can read top-level fields directly without altering backend ingestion files.

> **Required Replay Step:** To replay any scenario using the existing backend attacker process (`python -m attacker.main --scenario {scenario_id}`), copy the generated `output/{scenario_id}/phase-01.json` file into the backend repository at:
> ```text
> attacker/scenarios/{scenario_id}/phase-01.json
> ```
> Example:
> ```bash
> cp output/SOC-AI-001/phase-01.json <BACKEND_REPO>/attacker/scenarios/SOC-AI-001/phase-01.json
> cp output/SOC-TEST-001/phase-01.json <BACKEND_REPO>/attacker/scenarios/SOC-TEST-001/phase-01.json
> cp output/SOC-WEB-001/phase-01.json <BACKEND_REPO>/attacker/scenarios/SOC-WEB-001/phase-01.json
> ```

---

## 5. Scenario Breakdown & Coverage Summary

| Scenario ID | Title | Events | Host / IP | Confidentiality & Selector Status |
| :--- | :--- | :---: | :--- | :--- |
| **SOC-TEST-001** | Suspicious PowerShell Execution Investigation | **20** | `WS-014` (`192.168.1.14`) | 2 question selectors verified unique single-match (Phase 1) |
| **SOC-AI-001** | AI-Driven Attack Detection in Meetings | **18** | `AI-AGENT-NODE01` (`172.17.0.5`) | 2 question selectors verified unique single-match (Phase 1) |
| **SOC-WEB-001** | Web Application Command Injection | **16** | `WEB-SRV-01` (`10.20.1.15`) | 2 question selectors verified unique single-match (Phase 1) |
| **SOC-IDS-001** | 5-Phase Hybrid Attack Chains: Log Triage & Artifact Decryption | **500** (100 per phase, 85% benign) | `WS-014`, `WEB-DMZ-01`, `SRV-APP-04`, `DB-SRV-01` | All 5 chains + read-only `evidence/` artifacts verified; legacy snapshot in `legacy_baseline/` |

- **`SOC-TEST-001` Telemetry Scope**: Includes `WS-014` baseline workstation activity (`chrome.exe` PID `2840` with Sysmon Event ID 1 & ID 3 sharing identical `ProcessGuid`, `notepad.exe` PID `3100`, `calc.exe` PID `2540`, `code.exe` PID `3420`), `cmd.exe` PID `2200` -> `powershell.exe` PID `4500`, Event 4698 Task Scheduler XML (`<?xml version="1.0"?>`, `StartBoundary` `08:19:00Z` -> first execution `08:19:13Z–08:19:15Z`, validated against `config/task_scheduler.xsd` subset and tested against live Windows `Schedule.Service` COM API).
- **`SOC-IDS-001` Telemetry Scope**: Models the 5-phase Hybrid Attack Chains storyline (500 events total, 100 per phase, 85% benign baseline / 15% chain telemetry) with read-only artifacts in `evidence/` (`backup_helper.conf`, `sync_decoder.py`) and synchronized subphase folders and manifests. Active Phase 2 output files (`events.jsonl`, `phase-02.json`, `evaluator_events.json`, `SOC-IDS-001-phase-02.json`, `phase-02-investigation.json`) reflect Attack Chain 2 (Exposed Service-to-Lateral Pivot).

---

## 6. Quickstart & Usage

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Generate Logs

#### Generate All Scenarios
```bash
python scripts/generate_events.py --all
```
Automatically generates logs for all 4 scenarios (`SOC-TEST-001`, `SOC-AI-001`, `SOC-WEB-001`, and `SOC-IDS-001`), routing each scenario to its appropriate generator.

#### Generate a Single Scenario
```bash
python scripts/generate_events.py --scenario SOC-TEST-001
# Or:
python scripts/generate_events.py --scenario SOC-IDS-001
```
Unsupported scenario IDs fail fast with an explicit error listing all supported scenarios.

#### Dedicated Exporter for SOC-IDS-001 Phase 2
```bash
python scripts/generate_ids_phase2.py
```
Direct entrypoint re-exporting the 100-event Phase 2 (Exposed Service-to-Lateral Pivot) active artifacts from `scenarios/SOC-IDS-001/phases/SOC-IDS-001-PHASE-02.json`.

#### Full 5-Phase Hybrid Attack Chains Generator & Verifier
```bash
python scripts/generate_hybrid_attack_chains.py
python scripts/verify_hybrid_chains.py
```

If you extracted a ZIP on Windows with `Expand-Archive`, `ZipFile.ExtractToDirectory`, `tar.exe`, or Python `zipfile.extractall` (which ignore ZIP read-only attribute bits; **Windows Explorer "Extract All…"** preserves them automatically), mark the four evidence files read-only and verify strictly:
```cmd
attrib +R scenarios\SOC-IDS-001\evidence\backup_helper.conf
attrib +R scenarios\SOC-IDS-001\evidence\sync_decoder.py
attrib +R output\SOC-IDS-001\evidence\backup_helper.conf
attrib +R output\SOC-IDS-001\evidence\sync_decoder.py
python scripts/verify_hybrid_chains.py --strict-readonly
```
*(Alternatively, run `python scripts/verify_hybrid_chains.py --fix-readonly`.)*

### Step 3: Run Complete Validation Suite (Including Task Scheduler XML/XSD Validation)
```bash
python scripts/validate_events.py --all
```

### Step 4: Run Automated Tests
```bash
pytest tests/
```
