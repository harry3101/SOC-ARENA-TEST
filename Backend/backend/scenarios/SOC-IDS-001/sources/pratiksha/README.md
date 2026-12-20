# SOC-IDS-001: Hybrid Attack Chains — Log Triage & Artifact Decryption

## Scenario Overview
This scenario implements the 5-phase hybrid attack-chain storyline from **`SOC_Arena_Hackathon_Attack_Chains___Developer_Guide.pdf`**, deterministically generated with fixed seed `20261219` (**500 total events**: 100 events per phase with **85% benign baseline traffic** and **15% connected attack-chain telemetry**):

1. **Phase 1 — Phishing-to-Session Hijack (`PHASE-01`):**
   IdP `SignInLogs`, OAuth `AuditLogs`, and proxy logs correlating impossible travel (`103.21.44.10` / `AS9498` Bengaluru → `185.220.101.8` / `AS205100` Frankfurt, 163s, 7,420 km), `TokenReplay` on `sess_98f2a`, and `MailboxRuleCreated -> ForwardAll`.
2. **Phase 2 — Exposed Service-to-Lateral Pivot (`PHASE-02`):**
   Edge `POST /api/upload` HTTP `200` on `WEB-DMZ-01` (`10.20.0.15`), `nginx -> /bin/sh` child shell and host recon, Zeek/NetFlow internal port scan of `10.20.4.0/24`, and accepted SSH lateral hop as `svc_web` to `SRV-APP-04` (`10.20.4.10`).
3. **Phase 3 — Secret Staging-to-Encoded Payload (`PHASE-03`):**
   PowerShell EID `4104` / `auditd` scriptblock capturing an encrypted `$blob` paired with read-only artifact `evidence/backup_helper.conf` (`AES-128-CBC` + `XOR 0x4F` + `Base64`, key & IV supplied). Decrypting reveals the staged `db_admin` credential and hidden directory `/var/lib/.bk_cache`.
4. **Phase 4 — Command Tunnel-to-Encrypted Artifact (`PHASE-04`):**
   Anomalous proxy `User-Agent` and DNS `TXT` record carrying Base64-encoded RC4 ciphertext, paired with read-only artifact `evidence/sync_decoder.py` whose RC4 key is derived via `SHA-256(<attack3_password>)[:16]`. Decoding reveals the target archive path and external destination URI.
5. **Phase 5 — Data Exfiltration-to-Service Disruption (`PHASE-05`):**
   Synthesizes earlier IOCs (`a.sharma`, `sess_98f2a`, `svc_web`, `185.220.101.8`, `/var/lib/.bk_cache/finance_backup_q4.tar.gz`, `s3-cdn-sync.example.net` / `203.0.113.80`), bulk egress byte spike (`524288000` bytes), backup service disruption (`backup-agent.service` stopped/disabled, crontab wiped), and host isolation containment (`iptables`, `edrctl isolate`, `RevokeSession`).

---

## Shared Pivot Keys & Infrastructure
| Entity | Value | Role |
| :--- | :--- | :--- |
| **Compromised User** | `a.sharma` | Primary IdP / mailbox user |
| **Compromised SessionID** | `sess_98f2a` | Shared correlation key across Phases 1–5 |
| **Corporate IP / ASN** | `103.21.44.10` / `AS9498` | Legitimate sign-in origin (Bengaluru, IN) |
| **External IP / ASN** | `185.220.101.8` / `AS205100` | Impossible-travel & upload origin (Frankfurt, DE) |
| **`WS-014`** | `10.20.1.14` | Corporate workstation (`a.sharma`) |
| **`WEB-DMZ-01`** | `10.20.0.15` | Exposed DMZ nginx host (`svc_web`) |
| **`SRV-APP-04`** | `10.20.4.10` | Internal pivot & staging host (`svc_web`) |
| **`DB-SRV-01`** | `10.20.4.20` | Database & backup host (`db_admin`, `backup-agent.service`) |
| **Decoded Destination** | `s3-cdn-sync.example.net` (`203.0.113.80:443`) | External archive ingest endpoint (`/v2/archive/ingest`) |

---

## Evidence Artifacts (Read-Only Bundle)
Synchronized under both `scenarios/SOC-IDS-001/evidence/` and `output/SOC-IDS-001/evidence/`:
- **`backup_helper.conf`** — Attack 3 cipher parameters (`AES-128-CBC`, `PKCS7`, `XOR 0x4F`, `Base64`, key & IV in hex).
- **`sync_decoder.py`** — Attack 4 pure-Python RC4 decoder (zero external dependencies; derives key from Attack 3 recovered password).

### Windows Post-Extraction Read-Only Step
Packaged ZIP archives mark `evidence/*` with both DOS `ReadOnly` (`0x01`) and POSIX `0o444`, so **Windows Explorer ("Extract All…")** preserves `IsReadOnly=True` automatically. Extractors that ignore ZIP attribute bits (`Expand-Archive`, `ZipFile.ExtractToDirectory`, `tar.exe`, Python `zipfile.extractall`) leave extracted files writable. After extracting with one of those tools, run from the project root:

```cmd
attrib +R simulation\scenarios\SOC-IDS-001\evidence\backup_helper.conf
attrib +R simulation\scenarios\SOC-IDS-001\evidence\sync_decoder.py
attrib +R simulation\output\SOC-IDS-001\evidence\backup_helper.conf
attrib +R simulation\output\SOC-IDS-001\evidence\sync_decoder.py
```

Or use the verifier helper directly:
```bash
python simulation/scripts/verify_hybrid_chains.py --fix-readonly
python simulation/scripts/verify_hybrid_chains.py --strict-readonly
```

---

## Cyber Kill Chain Subphase Hierarchy (500 Events)
| Parent Phase | `INITIAL_ACCESS` | `RECON` | `EXECUTION` | `EXFILTRATION` | Total | Benign / Chain |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **`PHASE-01`** | 17 | 67 | 16 | 0 | **100** | 85 / 15 |
| **`PHASE-02`** | 15 | 68 | 17 | 0 | **100** | 85 / 15 |
| **`PHASE-03`** | 11 | 72 | 17 | 0 | **100** | 85 / 15 |
| **`PHASE-04`** | 16 | 61 | 23 | 0 | **100** | 85 / 15 |
| **`PHASE-05`** | 18 | 57 | 22 | 3 | **100** | 85 / 15 |
| **Total** | **77** | **325** | **95** | **3** | **500** | **425 (85%) / 75 (15%)** |

---

## Active Phase 2 Outputs & Preserved Files
All active Phase 2 output files under `output/SOC-IDS-001/` reflect **Attack Chain 2: Exposed Service-to-Lateral Pivot** (100 events: 85 benign, 15 chain):
- `events.jsonl` & `phase-02-events.jsonl`
- `evaluator_events.json` & `phase-02-evaluator_events.json`
- `phase-02.json`
- `SOC-IDS-001-phase-02.json` & `phase-02-investigation.json`
- `generation_report.json` & `phase-02-generation_report.json`

The following files and snapshots were **preserved unchanged**:
- `questions.json`, `evidence_selectors.json`, and `hints.json` (handled separately by others).
- `simulation/scripts/soc_ids_001_ai_simulator.py` (Nagasai's AI simulator — strictly untouched).
- Complete snapshot of the original 100-event IDS storyline archived in **`legacy_baseline/`**.

---

## Reproducible Generation & Verification
```bash
# Regenerate all 5 phases, subphase JSONs, manifests, and read-only evidence bundle (seed=20261219)
python simulation/scripts/generate_hybrid_attack_chains.py

# Verify schema, zero disallowed keywords, manifests, reproducibility, and dry-run solve all 5 flags
python simulation/scripts/verify_hybrid_chains.py
```
