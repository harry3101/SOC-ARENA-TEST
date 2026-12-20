#!/usr/bin/env python3
"""
scripts/verify_hybrid_chains.py - End-to-end verification and dry-run solve
for the 5-phase Hybrid Attack Chains dataset.

Does NOT read or modify questions.json, evidence_selectors.json, hints.json,
legacy_baseline/, or scripts/soc_ids_001_ai_simulator.py.
"""

from __future__ import annotations

import argparse
import base64
import configparser
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import jsonschema
from cryptography.hazmat.primitives import padding as sym_padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCENARIO_ID = "SOC-IDS-001"
SCEN_DIR = PROJECT_ROOT / "scenarios" / SCENARIO_ID
OUT_DIR = PROJECT_ROOT / "output" / SCENARIO_ID
SCHEMA_PATH = PROJECT_ROOT / "config" / "event_schema.json"

DISALLOWED_KEYWORDS = [
    "suspicious", "malicious", "attacker", "attack", "flag", "c2",
    "exploit", "hack", "exfil", "boundary override", "unauthorized",
    "compromised", "risk_score", "payload", "injection", "backdoor", "breach",
]
WORD_BOUNDARY_TERMS = {"attack", "flag", "c2", "hack"}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify SOC-IDS-001 5-phase Hybrid Attack Chains logs, manifests, artifacts, and determinism."
    )
    parser.add_argument(
        "--strict-readonly",
        action="store_true",
        help="Fail if any evidence file is writable (useful after Windows Explorer / 7-Zip / Linux unzip extraction).",
    )
    parser.add_argument(
        "--fix-readonly",
        action="store_true",
        help="Apply the read-only attribute to all 4 evidence files before verifying.",
    )
    args = parser.parse_args()

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    unified = json.loads((SCEN_DIR / f"{SCENARIO_ID}.json").read_text(encoding="utf-8"))
    unified_v2 = json.loads((SCEN_DIR / f"{SCENARIO_ID}-v2.json").read_text(encoding="utf-8"))
    assert unified == unified_v2, "SOC-IDS-001.json and SOC-IDS-001-v2.json differ!"

    # Verify active scenario metadata matches the hybrid storyline
    scenario_meta = json.loads((SCEN_DIR / "scenario.json").read_text(encoding="utf-8"))
    scenario_cfg = json.loads((SCEN_DIR / "scenario_config.json").read_text(encoding="utf-8"))
    assert scenario_meta["template_type"] == "hybrid_attack_chains"
    assert scenario_cfg["phase_name"] == "Exposed Service-to-Lateral Pivot"
    assert scenario_cfg["target_event_count"] == 100
    assert scenario_cfg["seed"] == 20261219

    scen_manifest = json.loads((SCEN_DIR / "subphases_manifest.json").read_text(encoding="utf-8"))
    out_manifest = json.loads((OUT_DIR / "subphases_manifest.json").read_text(encoding="utf-8"))
    assert scen_manifest == out_manifest, "Scenario and output manifests differ!"

    all_events = []
    all_ids = set()
    all_event_ids = set()
    prev_global_ts = None

    print("=== Phase / Subphase Verification ===")
    for phase_obj in unified["phases"]:
        pid = phase_obj["phase_id"]
        events = phase_obj["events"]
        assert len(events) == 100, f"{pid}: expected 100 events, got {len(events)}"

        # Check flat scenario phase file match
        flat_scen = json.loads((SCEN_DIR / "phases" / f"{SCENARIO_ID}-{pid}.json").read_text(encoding="utf-8"))
        assert flat_scen["events"] == events, f"{pid}: flat scenario phase file mismatch"

        if pid != "PHASE-02":
            flat_out = json.loads((OUT_DIR / f"{SCENARIO_ID}-{pid}.json").read_text(encoding="utf-8"))
            assert flat_out["events"] == events, f"{pid}: flat output phase file mismatch"
            integ = json.loads((OUT_DIR / f"{SCENARIO_ID}-phase-{pid[-2:]}-integration.json").read_text(encoding="utf-8"))
            assert integ["logs"] == events, f"{pid}: integration wrapper mismatch"
        else:
            # Verify ALL 9 active Phase 2 output files match the new Attack 2 storyline
            p2_jsonl = [json.loads(line) for line in (OUT_DIR / "events.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            p2_jsonl_alt = [json.loads(line) for line in (OUT_DIR / "phase-02-events.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
            assert p2_jsonl == events, "output/events.jsonl does not match hybrid PHASE-02!"
            assert p2_jsonl_alt == events, "output/phase-02-events.jsonl does not match hybrid PHASE-02!"

            p2_integ = json.loads((OUT_DIR / f"{SCENARIO_ID}-phase-02.json").read_text(encoding="utf-8"))
            p2_inv = json.loads((OUT_DIR / "phase-02-investigation.json").read_text(encoding="utf-8"))
            assert p2_integ["logs"] == events and p2_inv == p2_integ, "Phase 2 integration/investigation wrappers mismatch!"

            p2_plan = json.loads((OUT_DIR / "phase-02.json").read_text(encoding="utf-8"))
            assert p2_plan["phase_name"] == "Exposed Service-to-Lateral Pivot"
            assert [e["event_id"] for e in p2_plan["events"]] == [e["event_id"] for e in events]

            p2_eval = json.loads((OUT_DIR / "evaluator_events.json").read_text(encoding="utf-8"))
            p2_eval_alt = json.loads((OUT_DIR / "phase-02-evaluator_events.json").read_text(encoding="utf-8"))
            assert p2_eval == p2_eval_alt and len(p2_eval) == 100

            p2_rep = json.loads((OUT_DIR / "generation_report.json").read_text(encoding="utf-8"))
            p2_rep_alt = json.loads((OUT_DIR / "phase-02-generation_report.json").read_text(encoding="utf-8"))
            assert p2_rep == p2_rep_alt
            assert p2_rep["total_events"] == 100 and p2_rep["benign_events"] == 85 and p2_rep["chain_events"] == 15

        benign = sum(1 for e in events if e["data"].get("traffic_class") == "baseline")
        chain = sum(1 for e in events if e["data"].get("traffic_class") == "chain")
        assert benign == 85 and chain == 15, f"{pid}: expected 85/15 split, got {benign}/{chain}"

        # Schema, IDs, sequences, timestamps, keywords
        prev_ts = None
        for idx, evt in enumerate(events, start=1):
            jsonschema.validate(instance=evt, schema=schema)
            assert evt["sequence"] == idx, f"{pid} seq mismatch at {idx}"
            assert evt["id"] not in all_ids, f"Duplicate id {evt['id']}"
            assert evt["event_id"] not in all_event_ids, f"Duplicate event_id {evt['event_id']}"
            all_ids.add(evt["id"])
            all_event_ids.add(evt["event_id"])

            ts = datetime.fromisoformat(evt["timestamp"].replace("Z", "+00:00"))
            assert evt["timestamp"].endswith("Z"), f"Non-UTC timestamp: {evt['timestamp']}"
            if prev_ts is not None:
                assert ts >= prev_ts, f"{pid} non-monotonic ts at {evt['event_id']}"
            if prev_global_ts is not None:
                assert ts >= prev_global_ts, f"Global non-monotonic ts at {evt['event_id']}"
            prev_ts = ts
            prev_global_ts = ts

            blob = json.dumps(evt).lower()
            for kw in DISALLOWED_KEYWORDS:
                if kw in WORD_BOUNDARY_TERMS:
                    assert not re.search(rf"\b{re.escape(kw)}\b", blob), f"Keyword '{kw}' leaked in {evt['event_id']}"
                else:
                    assert kw not in blob, f"Keyword '{kw}' leaked in {evt['event_id']}"

        # Subphase files & manifest check
        m_phase = scen_manifest["phases"][pid]
        seen_in_phase = []
        sub_summary = []
        for sp in m_phase["subphases"]:
            rel = sp["file"]
            sp_scen_p = SCEN_DIR / "phases" / rel
            sp_out_p = OUT_DIR / "phases" / rel
            assert sp_scen_p.exists() and sp_out_p.exists(), f"Missing subphase file {rel}"
            sp_scen = json.loads(sp_scen_p.read_text(encoding="utf-8"))
            sp_out = json.loads(sp_out_p.read_text(encoding="utf-8"))
            assert sp_scen == sp_out, f"Scenario vs output mismatch in {rel}"
            sp_ids = [e["event_id"] for e in sp_scen["events"]]
            assert sp["event_count"] == len(sp_ids) == sp_scen["event_count"]
            assert sp["event_ids"] == sp_ids
            seen_in_phase.extend(sp_ids)
            sub_summary.append(f"{sp['subphase_id']}={len(sp_ids)}")

        expected_phase_ids = {e["event_id"] for e in events}
        assert len(seen_in_phase) == len(set(seen_in_phase)) == 100, f"{pid}: duplicate/missing in subphases"
        assert set(seen_in_phase) == expected_phase_ids, f"{pid}: subphase event IDs mismatch flat phase"

        all_events.extend(events)
        print(f"  [PASS] {pid}: 100 events (85 benign / 15 chain) | " + ", ".join(sub_summary))

    assert len(all_events) == 500
    assert scen_manifest["total_events"] == 500
    assert len(scen_manifest["event_index"]) == 500
    print("[PASS] Total 500 unique events, exact 85.0% benign noise, all active Phase 2 outputs & manifests synced.")

    # === Dry-Run Solve of All 5 Flags ===
    print("\n=== Dry-Run Solve (All 5 Attack Chains) ===")

    # Attack 1: correlate impossible travel & TokenReplay
    p1_events = unified["phases"][0]["events"]
    corp_login = next(e for e in p1_events if e["event_type"] == "authentication" and e["data"].get("session_id") == "sess_98f2a" and e["source_ip"] == "103.21.44.10")
    rogue_login = next(e for e in p1_events if e["event_type"] == "authentication" and e["data"].get("session_id") == "sess_98f2a" and e["source_ip"] != "103.21.44.10")
    token_replay = next(e for e in p1_events if e["data"].get("action_name") == "TokenReplay")
    mbx_rule = next(e for e in p1_events if e["data"].get("action_name") == "MailboxRuleCreated")
    assert corp_login["data"]["session_id"] == rogue_login["data"]["session_id"] == token_replay["data"]["session_id"] == mbx_rule["data"]["session_id"]
    flag1 = f"FLAG{{{token_replay['data']['session_id']}_{rogue_login['data']['asn']}}}"
    print(f"  [PASS] Attack 1 Flag: {flag1} (delta={rogue_login['data']['delta_seconds']}s, dist={rogue_login['data']['geo_distance_km']}km)")

    # Attack 2: upload -> nginx->sh -> port scan -> SSH lateral hop
    p2_events = unified["phases"][1]["events"]
    upload = next(e for e in p2_events if e["event_type"] == "web_access" and e["data"].get("uri_path") == "/api/upload" and e["data"].get("http_status") == 200)
    shell = next(e for e in p2_events if e["event_type"] == "process_creation" and e["parent_process_name"] == "nginx" and e["process_name"] == "sh")
    scan = [e for e in p2_events if e["data"].get("target_subnet") == "10.20.4.0/24"]
    ssh_hop = next(e for e in p2_events if e["event_type"] == "authentication" and e["data"].get("log_source") == "auth_log" and e["username"] == "svc_web")
    assert len(scan) == 4 and ssh_hop["source_ip"] == upload["destination_ip"]
    flag2 = f"FLAG{{{upload['source_ip']}_{ssh_hop['username']}_{ssh_hop['destination_ip']}}}"
    print(f"  [PASS] Attack 2 Flag: {flag2} (scan_hits={len(scan)}, child={shell['parent_process_name']}->{shell['process_name']})")

    # Attack 3: extract blob from log + decrypt using /evidence/backup_helper.conf
    p3_events = unified["phases"][2]["events"]
    eid4104 = next(e for e in p3_events if e["data"].get("event_code") == "4104")
    a3_blob = eid4104["data"]["encoded_blob"]
    assert "backup_helper.conf" in eid4104["message"]
    conf_path = SCEN_DIR / "evidence" / "backup_helper.conf"
    assert conf_path.exists()
    cfg = configparser.ConfigParser()
    cfg.read(conf_path, encoding="utf-8")
    xor_key = int(cfg["cipher"]["xor_key"], 16)
    aes_key = bytes.fromhex(cfg["cipher"]["key_hex"])
    aes_iv = bytes.fromhex(cfg["cipher"]["iv_hex"])
    raw = base64.b64decode(a3_blob)
    ct = bytes(b ^ xor_key for b in raw)
    dec = Cipher(algorithms.AES(aes_key), modes.CBC(aes_iv)).decryptor()
    padded = dec.update(ct) + dec.finalize()
    unpad = sym_padding.PKCS7(128).unpadder()
    a3_plain = (unpad.update(padded) + unpad.finalize()).decode("utf-8")
    m3_flag = re.search(r"FLAG\{[^}]+\}", a3_plain)
    m3_pw = re.search(r"db_admin:([^\s|]+)", a3_plain)
    assert m3_flag and m3_pw
    recovered_pw = m3_pw.group(1)
    print(f"  [PASS] Attack 3 Flag: {m3_flag.group(0)} (decoded via backup_helper.conf)")

    # Attack 4: extract blob from proxy UA/DNS TXT + decrypt using /evidence/sync_decoder.py + Attack 3 pw
    p4_events = unified["phases"][3]["events"]
    proxy_ev = next(e for e in p4_events if e["event_type"] == "web_access" and "blob=" in e["data"].get("user_agent", ""))
    dns_ev = next(e for e in p4_events if e["event_type"] == "dns_query" and "blob=" in e["data"].get("txt_record", ""))
    a4_blob_ua = proxy_ev["data"]["user_agent"].split("blob=")[1]
    a4_blob_dns = dns_ev["data"]["txt_record"].split("blob=")[1]
    assert a4_blob_ua == a4_blob_dns
    assert "sync_decoder.py" in proxy_ev["message"] and "sync_decoder.py" in dns_ev["message"]
    decoder_path = SCEN_DIR / "evidence" / "sync_decoder.py"
    res = subprocess.run(
        [sys.executable, str(decoder_path), "--blob", a4_blob_ua, "--secret", recovered_pw],
        capture_output=True, text=True, check=True,
    )
    a4_plain = res.stdout.strip()
    m4_flag = re.search(r"FLAG\{[^}]+\}", a4_plain)
    assert m4_flag
    print(f"  [PASS] Attack 4 Flag: {m4_flag.group(0)} (decoded via sync_decoder.py + Attack 3 secret)")

    # Attack 5: link IOCs, bulk egress to decoded dest, service stop, host isolation
    p5_events = unified["phases"][4]["events"]
    egress = [e for e in p5_events if e["data"].get("destination_domain") == "s3-cdn-sync.example.net" and e["data"].get("bytes_sent", 0) >= 100_000_000]
    svc_stop = next(e for e in p5_events if e["data"].get("service_name") == "backup-agent.service" and e["data"].get("service_state") == "stopped")
    iso = [e for e in p5_events if e["data"].get("containment_action") == "host_isolate"]
    assert len(egress) == 3 and svc_stop and len(iso) == 2
    flag5 = f"FLAG{{{egress[0]['hostname']}_backup-agent_{egress[0]['destination_ip']}}}"
    print(f"  [PASS] Attack 5 Flag: {flag5} (egress_events={len(egress)}, isolated_hosts={len(iso)})")

    # === Evidence Bundle Sync & Read-Only Check ===
    writable_evidence = []
    for fname in ("backup_helper.conf", "sync_decoder.py"):
        s_path = SCEN_DIR / "evidence" / fname
        o_path = OUT_DIR / "evidence" / fname
        assert s_path.read_bytes() == o_path.read_bytes(), f"Evidence mismatch for {fname}"
        for p in (s_path, o_path):
            if args.fix_readonly and (p.stat().st_mode & stat.S_IWRITE):
                os.chmod(p, stat.S_IREAD)
            if p.stat().st_mode & stat.S_IWRITE:
                writable_evidence.append(p)
    if writable_evidence:
        names = ", ".join(str(p.relative_to(PROJECT_ROOT)) for p in writable_evidence)
        msg = (
            f"Evidence files are writable ({names}). Windows extractors such as Expand-Archive, "
            "ZipFile.ExtractToDirectory, tar.exe, and Python zipfile.extractall ignore ZIP read-only "
            "attributes. Extract with Windows Explorer ('Extract All...'), run with --fix-readonly, "
            "or run attrib +R."
        )
        if args.strict_readonly:
            raise AssertionError(msg)
        print(f"  [WARN] {msg}")
    else:
        print("  [PASS] Evidence bundles synchronized and read-only (scenarios/ & output/).")

    # === Reproducibility Check (Pure In-Memory — Zero Temp Dir / Zero PermissionError) ===
    print("\n=== Reproducibility Check (Fixed Seed, In-Memory) ===")
    import generate_hybrid_attack_chains as gen
    rendered = gen.generate(seed=gen.DEFAULT_SEED, write_files=False)
    for rel_key, expected_bytes in sorted(rendered.items()):
        actual_path = PROJECT_ROOT / rel_key
        assert actual_path.exists(), f"Missing generated file: {actual_path}"
        orig_hash = hashlib.sha256(actual_path.read_bytes()).hexdigest()
        mem_hash = hashlib.sha256(expected_bytes).hexdigest()
        assert orig_hash == mem_hash, f"Non-deterministic output detected in {rel_key}!"
    unified_hash = hashlib.sha256(rendered[f"scenarios/{SCENARIO_ID}/{SCENARIO_ID}.json"]).hexdigest()
    print(f"  [PASS] Deterministic SHA-256 verified in-memory across {len(rendered)} files: {unified_hash[:16]}...")

    print("\nALL CHECKS PASSED SUCCESSFULLY!")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main())
