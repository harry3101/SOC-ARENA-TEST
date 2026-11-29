# SOC-IDS-001

5-phase cyber kill chain: IDS compromise and lateral pivot.

Source design file: repo-root `SOC-IDS-001.json` (integrated into this package).

## Files

| File | Purpose |
| --- | --- |
| `scenario.json` | Scenario metadata + full phase kill-chain definition |
| `questions.json` | Public questions Q001–Q005 (one per phase) |
| `hints.json` | Participant hints |
| `evidence_selectors.json` | Answer field shapes / evidence selectors (local/confidential) |
| `scenario_config.json` | Simulation host + evidence requirements stub |

## Phase map

| Phase | Status in source | Question |
| --- | --- | --- |
| PHASE-01 Initial PowerShell Foothold | COMPLETED | Q001 |
| PHASE-02 IDS Compromise | ACTIVE | Q002 |
| PHASE-03 Internal Server Compromise | LOCKED | Q003 |
| PHASE-04 App & DB Compromise | LOCKED | Q004 |
| PHASE-05 Data Exfiltration Attempt | LOCKED | Q005 |

`expected_verification` values remain conceptual placeholders until Story/Logs publish real evaluator answers and events.

## API check

```bash
curl http://127.0.0.1:8000/api/scenarios/SOC-IDS-001
curl "http://127.0.0.1:8000/api/questions?scenario_id=SOC-IDS-001&participant_id=analyst-01"
```
