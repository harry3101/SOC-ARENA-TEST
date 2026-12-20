#!/usr/bin/env python3
"""
scripts/generate_hybrid_attack_chains.py

Deterministic, seeded generator for the SOC Arena 5-Phase Hybrid Attack Chains
defined in SOC_Arena_Hackathon_Attack_Chains___Developer_Guide.pdf.

Produces (under scenarios/SOC-IDS-001/ and output/SOC-IDS-001/):
  - 5 phases x 100 events = 500 events (85% benign noise, 15% chain telemetry)
  - Shared pivot keys: user (a.sharma / svc_web / db_admin), SessionID (sess_98f2a),
    and host/IP values across all 5 phases
  - Strict ISO-8601 UTC timestamps, chronologically ordered across Phases 1-5
  - Validated against config/event_schema.json and zero disallowed analyst keywords
  - Synchronized flat phase files, active Phase 2 outputs (events.jsonl,
    phase-02-events.jsonl, evaluator_events.json, phase-02-evaluator_events.json,
    phase-02.json, SOC-IDS-001-phase-02.json, phase-02-investigation.json,
    generation_report.json, phase-02-generation_report.json),
    phases/PHASE-01..05/ subphase JSONs, unified SOC-IDS-001.json / SOC-IDS-001-v2.json,
    integration wrappers, scenario.json, scenario_config.json, and both subphases_manifest.json files
  - Read-only challenge artifact bundle in evidence/:
      - backup_helper.conf  (Attack 3: AES-128-CBC + XOR 0x4F + Base64 parameters)
      - sync_decoder.py     (Attack 4: pure-Python RC4 decoder deriving key from Attack 3)

Strictly does NOT modify:
  - scenarios/SOC-IDS-001/questions.json
  - scenarios/SOC-IDS-001/evidence_selectors.json
  - scenarios/SOC-IDS-001/hints.json
  - scenarios/SOC-IDS-001/legacy_baseline/
  - scripts/soc_ids_001_ai_simulator.py (Nagasai's AI simulator)
"""

from __future__ import annotations

import base64
import hashlib
import json
import random
import shutil
import stat
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

from cryptography.hazmat.primitives import padding as sym_padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

SRC_DIR = Path(__file__).resolve().parent.parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from simulation.ids_phase2_generator import (
    SCENARIO_CONFIG as HYBRID_SCENARIO_CONFIG,
    SCENARIO_META as HYBRID_SCENARIO_META,
    write_phase2_outputs,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCENARIO_ID = "SOC-IDS-001"
DEFAULT_SEED = 20261219

# Fixed shared IOCs / pivot keys across all 5 chains
PRIMARY_USER = "a.sharma"
SERVICE_USER = "svc_web"
DB_ADMIN_USER = "db_admin"
DB_BACKUP_SVC = "db_backup_svc"
RESPONDER_USER = "soc_responder"
SESSION_ID = "sess_98f2a"

CORP_IP = "103.21.44.10"
CORP_ASN = "AS9498"
CORP_GEO = "Bengaluru, IN"

ROGUE_IP = "185.220.101.8"
ROGUE_ASN = "AS205100"
ROGUE_GEO = "Frankfurt, DE"

HOSTS = {
    "WS-014": "10.20.1.14",
    "WEB-DMZ-01": "10.20.0.15",
    "SRV-APP-04": "10.20.4.10",
    "DB-SRV-01": "10.20.4.20",
}

DEST_DOMAIN = "s3-cdn-sync.example.net"
DEST_IP = "203.0.113.80"
DEST_PORT = 443
DEST_URI = "/v2/archive/ingest"
DEST_FULL_URL = f"https://{DEST_DOMAIN}{DEST_URI}"
STAGING_DIR = "/var/lib/.bk_cache"
ARCHIVE_PATH = f"{STAGING_DIR}/finance_backup_q4.tar.gz"
ARCHIVE_SIZE_BYTES = 524288000

# Cryptography constants (100% deterministic, zero brute force)
ATTACK3_XOR_KEY = 0x4F
ATTACK3_AES_KEY = hashlib.sha256(b"soc-arena-backup-helper-2026").digest()[:16]
ATTACK3_AES_IV = hashlib.sha256(b"soc-arena-backup-iv-2026").digest()[:16]
ATTACK3_SECRET_PASSWORD = "P@ssw0rd_Stag3!"
ATTACK3_PLAINTEXT = (
    f"{DB_ADMIN_USER}:{ATTACK3_SECRET_PASSWORD} | "
    f"staging_dir={STAGING_DIR} | "
    f"FLAG{{{DB_ADMIN_USER}_{ATTACK3_SECRET_PASSWORD}}}"
)

ATTACK4_PLAINTEXT = (
    f"archive={ARCHIVE_PATH} | "
    f"dest={DEST_FULL_URL} | "
    f"dest_ip={DEST_IP} | "
    f"FLAG{{{DEST_DOMAIN}{DEST_URI}}}"
)

BENIGN_USERS = [
    "m.patel",
    "r.nair",
    "k.verma",
    "s.iyer",
    "j.chen",
    "d.kumar",
    "svc_monitor",
    "svc_ci",
]

BENIGN_WORKSTATIONS = [
    ("WS-011", "10.20.1.11"),
    ("WS-012", "10.20.1.12"),
    ("WS-018", "10.20.1.18"),
    ("WS-022", "10.20.1.22"),
    ("APP-MON-01", "10.20.4.30"),
]

BENIGN_DOMAINS = [
    "intranet.corp.local",
    "mail.corp.local",
    "dc01.corp.local",
    "docs.corp.local",
    "monitoring.corp.local",
    "packages.ubuntu.com",
    "pypi.org",
    "status.cloudprovider.example",
]

BENIGN_PATHS = [
    "/api/v1/status",
    "/api/health",
    "/static/app.js",
    "/static/styles.css",
    "/dashboard/metrics",
    "/docs/index.html",
    "/api/v1/profile",
    "/favicon.ico",
]

BENIGN_UAS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0",
    "Mozilla/5.0 (X11; Linux x86_64; rv:132.0) Gecko/20100101 Firefox/132.0",
    "Prometheus/2.54.1",
    "curl/8.5.0",
    "CorpSyncAgent/1.4.2",
]

BENIGN_COMMANDS = [
    ("ls", "ls -la /var/log", "bash", "1200"),
    ("cat", "cat /etc/hostname", "bash", "1200"),
    ("date", "date -u", "bash", "1200"),
    ("uptime", "uptime -p", "bash", "1200"),
    ("df", "df -h /var", "bash", "1200"),
    ("ps", "ps -ef --no-headers", "bash", "1200"),
    ("systemctl", "systemctl status cron.service", "systemd", "1"),
    ("tail", "tail -n 5 /var/log/syslog", "bash", "1200"),
]

DISALLOWED_KEYWORDS = [
    "suspicious",
    "malicious",
    "attacker",
    "attack",
    "flag",
    "c2",
    "exploit",
    "hack",
    "exfil",
    "boundary override",
    "unauthorized",
    "compromised",
    "risk_score",
    "payload",
    "injection",
    "backdoor",
    "breach",
]

WORD_BOUNDARY_TERMS = {"attack", "flag", "c2", "hack"}


def format_ts(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def encrypt_attack3_blob(plaintext: str) -> str:
    """Plaintext -> PKCS7 pad -> AES-128-CBC -> XOR(0x4F) -> Base64."""
    padder = sym_padding.PKCS7(128).padder()
    padded = padder.update(plaintext.encode("utf-8")) + padder.finalize()
    cipher = Cipher(algorithms.AES(ATTACK3_AES_KEY), modes.CBC(ATTACK3_AES_IV))
    encryptor = cipher.encryptor()
    ct = encryptor.update(padded) + encryptor.finalize()
    xored = bytes(b ^ ATTACK3_XOR_KEY for b in ct)
    return base64.b64encode(xored).decode("ascii")


def rc4_crypt(data: bytes, key: bytes) -> bytes:
    """Standard pure-Python RC4 stream cipher (no external dependencies)."""
    s = list(range(256))
    j = 0
    for i in range(256):
        j = (j + s[i] + key[i % len(key)]) % 256
        s[i], s[j] = s[j], s[i]
    out = bytearray()
    i = 0
    j = 0
    for byte in data:
        i = (i + 1) % 256
        j = (j + s[i]) % 256
        s[i], s[j] = s[j], s[i]
        out.append(byte ^ s[(s[i] + s[j]) % 256])
    return bytes(out)


def encrypt_attack4_blob(plaintext: str, secret_from_attack3: str) -> str:
    """Derive 16-byte RC4 key via SHA-256(secret)[:16], RC4 encrypt, Base64 encode."""
    key = hashlib.sha256(secret_from_attack3.encode("utf-8")).digest()[:16]
    ct = rc4_crypt(plaintext.encode("utf-8"), key)
    return base64.b64encode(ct).decode("ascii")


def make_event(
    *,
    phase_id: str,
    timestamp: str,
    event_type: str,
    severity: str,
    hostname: str,
    username: str,
    message: str,
    subphase_id: str,
    is_chain_event: bool,
    source_ip: str | None = None,
    destination_ip: str | None = None,
    process_name: str | None = None,
    parent_process_name: str | None = None,
    parent_process_id: str | None = None,
    data: Dict[str, Any] | None = None,
) -> Tuple[Dict[str, Any], str]:
    payload_data: Dict[str, Any] = {"host": hostname}
    if data:
        payload_data.update(data)
    payload_data.setdefault("traffic_class", "chain" if is_chain_event else "baseline")
    evt: Dict[str, Any] = {
        "id": "",  # assigned after chronological sort
        "scenario_id": SCENARIO_ID,
        "phase_id": phase_id,
        "timestamp": timestamp,
        "event_type": event_type,
        "event_id": "",  # assigned after chronological sort
        "severity": severity,
        "hostname": hostname,
        "username": username,
        "source_ip": source_ip,
        "destination_ip": destination_ip,
        "process_name": process_name,
        "parent_process_name": parent_process_name,
        "parent_process_id": parent_process_id,
        "message": message,
        "sequence": 0,  # assigned after chronological sort
        "data": payload_data,
    }
    return evt, subphase_id


def make_benign_event(
    rng: random.Random,
    phase_id: str,
    ts: datetime,
    host_pool: List[Tuple[str, str]],
) -> Tuple[Dict[str, Any], str]:
    ts_str = format_ts(ts)
    user = rng.choice(BENIGN_USERS)
    host, host_ip = rng.choice(host_pool)
    kind = rng.choice(["web", "dns", "auth", "proc", "file", "net"])
    benign_sess = f"sess_{rng.randint(0x10000, 0x8FFFF):05x}"

    if kind == "web":
        path = rng.choice(BENIGN_PATHS)
        ua = rng.choice(BENIGN_UAS)
        status = rng.choice([200, 200, 200, 204, 304])
        bytes_sent = rng.randint(240, 4800)
        return make_event(
            phase_id=phase_id,
            timestamp=ts_str,
            event_type="web_access",
            severity="info",
            hostname=host,
            username=user,
            source_ip=f"10.20.1.{rng.randint(11, 89)}",
            destination_ip=host_ip,
            process_name="nginx" if "WEB" in host else "proxy-gateway",
            message=f"HTTP GET {path} status={status} bytes={bytes_sent} user={user}",
            subphase_id="RECON",
            is_chain_event=False,
            data={
                "log_source": "proxy",
                "method": "GET",
                "uri_path": path,
                "http_status": status,
                "user_agent": ua,
                "bytes_sent": bytes_sent,
                "session_id": benign_sess,
            },
        )
    if kind == "dns":
        domain = rng.choice(BENIGN_DOMAINS)
        return make_event(
            phase_id=phase_id,
            timestamp=ts_str,
            event_type="dns_query",
            severity="info",
            hostname=host,
            username=user,
            source_ip=host_ip,
            destination_ip="10.20.1.1",
            process_name="systemd-resolved",
            message=f"DNS query {domain} type=A rcode=NOERROR from {host}",
            subphase_id="RECON",
            is_chain_event=False,
            data={
                "log_source": "dns",
                "query_name": domain,
                "query_type": "A",
                "rcode": "NOERROR",
                "source_ip": host_ip,
                "destination_ip": "10.20.1.1",
            },
        )
    if kind == "auth":
        src_ip = f"10.20.1.{rng.randint(11, 89)}"
        return make_event(
            phase_id=phase_id,
            timestamp=ts_str,
            event_type="authentication",
            severity="info",
            hostname=host,
            username=user,
            source_ip=src_ip,
            destination_ip=host_ip,
            process_name="sshd",
            parent_process_name="systemd",
            parent_process_id="1",
            message=f"Accepted SSO/session login for {user} from {src_ip} ({CORP_ASN})",
            subphase_id="INITIAL_ACCESS",
            is_chain_event=False,
            data={
                "log_source": "idp_signin",
                "auth_package": "oidc-sso",
                "logon_type": 3,
                "asn": CORP_ASN,
                "geo_location": CORP_GEO,
                "session_id": benign_sess,
            },
        )
    if kind == "proc":
        pname, cmd, parent, ppid = rng.choice(BENIGN_COMMANDS)
        pid = rng.randint(2000, 9500)
        return make_event(
            phase_id=phase_id,
            timestamp=ts_str,
            event_type="process_creation",
            severity="info",
            hostname=host,
            username=user,
            process_name=pname,
            parent_process_name=parent,
            parent_process_id=ppid,
            message=f"Process {pname} (PID {pid}) executed on {host}: {cmd}",
            subphase_id="EXECUTION",
            is_chain_event=False,
            data={
                "log_source": "sysmon",
                "process_id": pid,
                "parent_process_id": ppid,
                "command_line": cmd,
                "subject_user_name": user,
            },
        )
    if kind == "file":
        fpath = rng.choice([
            "/etc/hosts",
            "/var/log/nginx/access.log",
            "/opt/app/config.yaml",
            "/var/log/auth.log",
            "/etc/resolv.conf",
        ])
        pid = rng.randint(2000, 9500)
        return make_event(
            phase_id=phase_id,
            timestamp=ts_str,
            event_type="file_event",
            severity="info",
            hostname=host,
            username=user,
            process_name="cat",
            parent_process_name="bash",
            parent_process_id="1200",
            message=f"File access: {fpath} by cat (PID {pid}) on {host}",
            subphase_id="RECON",
            is_chain_event=False,
            data={
                "log_source": "auditd",
                "process_id": pid,
                "file_path": fpath,
                "action": "access",
                "subject_user_name": user,
            },
        )
    # net
    dst_ip = f"10.20.4.{rng.choice([10, 20, 30])}"
    sport = rng.randint(40000, 62000)
    dport = rng.choice([443, 5432, 9100])
    pid = rng.randint(2000, 9500)
    bytes_sent = rng.randint(180, 3200)
    return make_event(
        phase_id=phase_id,
        timestamp=ts_str,
        event_type="network_connection",
        severity="info",
        hostname=host,
        username=user,
        source_ip=host_ip,
        destination_ip=dst_ip,
        process_name="node_exporter",
        parent_process_name="systemd",
        parent_process_id="1",
        message=f"Outbound TCP connection {host_ip}:{sport} -> {dst_ip}:{dport} bytes={bytes_sent}",
        subphase_id="RECON",
        is_chain_event=False,
        data={
            "log_source": "zeek_netflow",
            "process_id": pid,
            "protocol": "TCP",
            "source_port": sport,
            "destination_port": dport,
            "direction": "outbound",
            "bytes_sent": bytes_sent,
        },
    )


def build_phase_events(
    rng: random.Random,
    phase_num: int,
    start_dt: datetime,
    chain_items: List[Tuple[Dict[str, Any], str]],
    host_pool: List[Tuple[str, str]],
    total_count: int = 100,
) -> List[Tuple[Dict[str, Any], str]]:
    phase_id = f"PHASE-{phase_num:02d}"
    benign_needed = total_count - len(chain_items)
    assert benign_needed == 85, f"{phase_id} expected 85 benign events, got {benign_needed}"

    # Spread 85 benign events uniformly across the 20-minute phase window
    used_ts = {e["timestamp"] for e, _ in chain_items}
    benign_items: List[Tuple[Dict[str, Any], str]] = []
    window_seconds = 1190
    offsets = sorted(rng.sample(range(0, window_seconds), benign_needed + 20))
    idx = 0
    for off in offsets:
        if len(benign_items) >= benign_needed:
            break
        ts = start_dt + timedelta(seconds=off)
        if format_ts(ts) in used_ts:
            continue
        benign_items.append(make_benign_event(rng, phase_id, ts, host_pool))
        idx += 1

    combined = benign_items + chain_items
    combined.sort(key=lambda pair: (pair[0]["timestamp"], 0 if pair[0]["data"]["traffic_class"] == "chain" else 1))

    evt_base = phase_num * 1000 + 100  # Phase 1: EVT-1101..1200, ..., Phase 5: EVT-5101..5200
    for seq, (evt, _sub) in enumerate(combined, start=1):
        evt["sequence"] = seq
        evt["id"] = f"{SCENARIO_ID}-{phase_id}-{seq:04d}"
        evt["event_id"] = f"EVT-{evt_base + seq}"
    return combined


def build_phase1_chain() -> List[Tuple[Dict[str, Any], str]]:
    """Attack 1: Phishing-to-Session Hijack (IdP SignIn, OAuth Audit, Proxy)."""
    p = "PHASE-01"
    return [
        make_event(
            phase_id=p, timestamp="2026-11-20T09:11:12Z", event_type="dns_query",
            severity="low", hostname="WS-014", username=PRIMARY_USER,
            source_ip=HOSTS["WS-014"], destination_ip="10.20.1.1", process_name="chrome.exe",
            message=f"DNS query login-verify-portal.example.org type=A resolved=185.220.101.8 user={PRIMARY_USER}",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "dns", "query_name": "login-verify-portal.example.org",
                "query_type": "A", "rcode": "NOERROR", "resolved_ip": ROGUE_IP,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:11:20Z", event_type="web_access",
            severity="low", hostname="WS-014", username=PRIMARY_USER,
            source_ip=HOSTS["WS-014"], destination_ip=ROGUE_IP, process_name="chrome.exe",
            message=f"Proxy GET https://login-verify-portal.example.org/signin?ref=mail status=200 user={PRIMARY_USER} session_id={SESSION_ID}",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "proxy", "method": "GET", "uri_path": "/signin?ref=mail",
                "http_status": 200, "destination_domain": "login-verify-portal.example.org",
                "session_id": SESSION_ID, "bytes_sent": 1420,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:14:02Z", event_type="authentication",
            severity="low", hostname="WS-014", username=PRIMARY_USER,
            source_ip=CORP_IP, destination_ip="10.20.1.10", process_name="idp-sso",
            message=f"IdP SignInLog: User {PRIMARY_USER} signed in from {CORP_IP} ({CORP_ASN}, {CORP_GEO}) SessionID={SESSION_ID}",
            subphase_id="INITIAL_ACCESS", is_chain_event=True,
            data={
                "log_source": "idp_signin", "auth_package": "oidc-mfa", "logon_type": 3,
                "asn": CORP_ASN, "geo_location": CORP_GEO, "session_id": SESSION_ID,
                "result": "success",
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:14:15Z", event_type="api_access",
            severity="low", hostname="WS-014", username=PRIMARY_USER,
            source_ip=CORP_IP, destination_ip="10.20.1.10", process_name="idp-oauth",
            message=f"OAuth AuditLog: TokenIssued for user={PRIMARY_USER} SessionID={SESSION_ID} client=WebMail-Portal ip={CORP_IP}",
            subphase_id="INITIAL_ACCESS", is_chain_event=True,
            data={
                "log_source": "oauth_audit", "action_name": "TokenIssued",
                "session_id": SESSION_ID, "asn": CORP_ASN, "oauth_client": "WebMail-Portal",
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:14:30Z", event_type="web_access",
            severity="info", hostname="WS-014", username=PRIMARY_USER,
            source_ip=CORP_IP, destination_ip="10.20.1.10", process_name="chrome.exe",
            message=f"Proxy GET /v1.0/me/mailFolders/inbox status=200 user={PRIMARY_USER} ip={CORP_IP} SessionID={SESSION_ID}",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "proxy", "method": "GET", "uri_path": "/v1.0/me/mailFolders/inbox",
                "http_status": 200, "session_id": SESSION_ID, "asn": CORP_ASN, "bytes_sent": 2380,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:15:08Z", event_type="web_access",
            severity="medium", hostname="WS-014", username=PRIMARY_USER,
            source_ip=HOSTS["WS-014"], destination_ip=ROGUE_IP, process_name="chrome.exe",
            message=f"Proxy POST https://login-verify-portal.example.org/auth/callback status=302 user={PRIMARY_USER} SessionID={SESSION_ID}",
            subphase_id="INITIAL_ACCESS", is_chain_event=True,
            data={
                "log_source": "proxy", "method": "POST", "uri_path": "/auth/callback",
                "http_status": 302, "destination_domain": "login-verify-portal.example.org",
                "session_id": SESSION_ID, "bytes_sent": 980,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:16:45Z", event_type="authentication",
            severity="high", hostname="WS-014", username=PRIMARY_USER,
            source_ip=ROGUE_IP, destination_ip="10.20.1.10", process_name="idp-sso",
            message=f"IdP SignInLog: User {PRIMARY_USER} signed in from {ROGUE_IP} ({ROGUE_ASN}, {ROGUE_GEO}) delta=163s distance=7420km SessionID={SESSION_ID}",
            subphase_id="INITIAL_ACCESS", is_chain_event=True,
            data={
                "log_source": "idp_signin", "auth_package": "bearer-token", "logon_type": 3,
                "asn": ROGUE_ASN, "geo_location": ROGUE_GEO, "session_id": SESSION_ID,
                "previous_ip": CORP_IP, "previous_asn": CORP_ASN,
                "geo_distance_km": 7420, "delta_seconds": 163, "result": "success",
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:17:10Z", event_type="api_access",
            severity="high", hostname="WS-014", username=PRIMARY_USER,
            source_ip=ROGUE_IP, destination_ip="10.20.1.10", process_name="idp-oauth",
            message=f"OAuth AuditLog: Event=TokenReplay SessionID={SESSION_ID} user={PRIMARY_USER} ip={ROGUE_IP} asn={ROGUE_ASN}",
            subphase_id="INITIAL_ACCESS", is_chain_event=True,
            data={
                "log_source": "oauth_audit", "action_name": "TokenReplay",
                "session_id": SESSION_ID, "asn": ROGUE_ASN, "geo_location": ROGUE_GEO,
                "origin_ip": CORP_IP,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:17:28Z", event_type="web_access",
            severity="medium", hostname="WS-014", username=PRIMARY_USER,
            source_ip=ROGUE_IP, destination_ip="10.20.1.10", process_name="proxy-gateway",
            message=f"Proxy GET /v1.0/me/messages?$top=50 status=200 user={PRIMARY_USER} ip={ROGUE_IP} asn={ROGUE_ASN} SessionID={SESSION_ID}",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "proxy", "method": "GET", "uri_path": "/v1.0/me/messages?$top=50",
                "http_status": 200, "session_id": SESSION_ID, "asn": ROGUE_ASN, "bytes_sent": 48200,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:17:44Z", event_type="web_access",
            severity="medium", hostname="WS-014", username=PRIMARY_USER,
            source_ip=ROGUE_IP, destination_ip="10.20.1.10", process_name="proxy-gateway",
            message=f"Proxy GET /v1.0/me/mailFolders status=200 user={PRIMARY_USER} ip={ROGUE_IP} asn={ROGUE_ASN} SessionID={SESSION_ID}",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "proxy", "method": "GET", "uri_path": "/v1.0/me/mailFolders",
                "http_status": 200, "session_id": SESSION_ID, "asn": ROGUE_ASN, "bytes_sent": 5120,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:17:55Z", event_type="api_access",
            severity="high", hostname="WS-014", username=PRIMARY_USER,
            source_ip=ROGUE_IP, destination_ip="10.20.1.10", process_name="idp-oauth",
            message=f"OAuth AuditLog: ConsentGranted scopes=Mail.ReadWrite,MailboxSettings.ReadWrite user={PRIMARY_USER} SessionID={SESSION_ID} asn={ROGUE_ASN}",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "oauth_audit", "action_name": "ConsentGranted",
                "scopes": "Mail.ReadWrite,MailboxSettings.ReadWrite",
                "session_id": SESSION_ID, "asn": ROGUE_ASN,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:18:03Z", event_type="api_access",
            severity="high", hostname="WS-014", username=PRIMARY_USER,
            source_ip=ROGUE_IP, destination_ip="10.20.1.10", process_name="idp-oauth",
            message=f"OAuth AuditLog: Action=MailboxRuleCreated -> ForwardAll target=external-archive@maildrop.example.org user={PRIMARY_USER} SessionID={SESSION_ID} asn={ROGUE_ASN}",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "oauth_audit", "action_name": "MailboxRuleCreated",
                "rule_action": "ForwardAll", "forward_target": "external-archive@maildrop.example.org",
                "session_id": SESSION_ID, "asn": ROGUE_ASN,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:18:06Z", event_type="web_access",
            severity="high", hostname="WS-014", username=PRIMARY_USER,
            source_ip=ROGUE_IP, destination_ip="10.20.1.10", process_name="proxy-gateway",
            message=f"Proxy POST /v1.0/me/mailFolders/inbox/messageRules status=201 user={PRIMARY_USER} ip={ROGUE_IP} SessionID={SESSION_ID}",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "proxy", "method": "POST",
                "uri_path": "/v1.0/me/mailFolders/inbox/messageRules",
                "http_status": 201, "session_id": SESSION_ID, "asn": ROGUE_ASN, "bytes_sent": 640,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:18:40Z", event_type="web_access",
            severity="medium", hostname="WS-014", username=PRIMARY_USER,
            source_ip=ROGUE_IP, destination_ip="10.20.1.10", process_name="proxy-gateway",
            message=f"Proxy GET /v1.0/me/drive/root/search(q='upload_api') status=200 user={PRIMARY_USER} ip={ROGUE_IP} SessionID={SESSION_ID}",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "proxy", "method": "GET",
                "uri_path": "/v1.0/me/drive/root/search(q='upload_api')",
                "http_status": 200, "session_id": SESSION_ID, "asn": ROGUE_ASN, "bytes_sent": 3290,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:19:02Z", event_type="web_access",
            severity="medium", hostname="WS-014", username=PRIMARY_USER,
            source_ip=ROGUE_IP, destination_ip="10.20.1.10", process_name="proxy-gateway",
            message=f"Proxy GET /v1.0/me/drive/items/dmz_upload_api.txt/content status=200 user={PRIMARY_USER} ip={ROGUE_IP} SessionID={SESSION_ID}",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "proxy", "method": "GET",
                "uri_path": "/v1.0/me/drive/items/dmz_upload_api.txt/content",
                "http_status": 200, "session_id": SESSION_ID, "asn": ROGUE_ASN, "bytes_sent": 1820,
            },
        ),
    ]


def build_phase2_chain() -> List[Tuple[Dict[str, Any], str]]:
    """Attack 2: Exposed Service-to-Lateral Pivot (Edge HTTP 200 -> nginx/sh -> Zeek scan -> SSH)."""
    p = "PHASE-02"
    dmz_ip = HOSTS["WEB-DMZ-01"]
    app_ip = HOSTS["SRV-APP-04"]
    db_ip = HOSTS["DB-SRV-01"]
    return [
        make_event(
            phase_id=p, timestamp="2026-11-20T09:27:10Z", event_type="web_access",
            severity="low", hostname="WEB-DMZ-01", username=PRIMARY_USER,
            source_ip=ROGUE_IP, destination_ip=dmz_ip, process_name="nginx",
            message=f"Edge HTTP GET /api/health status=200 from {ROGUE_IP} ({ROGUE_ASN}) SessionID={SESSION_ID}",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "edge_http", "method": "GET", "uri_path": "/api/health",
                "http_status": 200, "session_id": SESSION_ID, "asn": ROGUE_ASN, "bytes_sent": 412,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:28:05Z", event_type="web_access",
            severity="high", hostname="WEB-DMZ-01", username=PRIMARY_USER,
            source_ip=ROGUE_IP, destination_ip=dmz_ip, process_name="nginx",
            message=f"Edge HTTP POST /api/upload status=200 file=sync_check.sh from {ROGUE_IP} ({ROGUE_ASN}) SessionID={SESSION_ID}",
            subphase_id="INITIAL_ACCESS", is_chain_event=True,
            data={
                "log_source": "edge_http", "method": "POST", "uri_path": "/api/upload",
                "http_status": 200, "uploaded_file": "sync_check.sh",
                "session_id": SESSION_ID, "asn": ROGUE_ASN, "bytes_sent": 4890,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:28:08Z", event_type="file_event",
            severity="medium", hostname="WEB-DMZ-01", username=SERVICE_USER,
            process_name="nginx", parent_process_name="systemd", parent_process_id="1",
            message="File created: /var/www/uploads/sync_check.sh by nginx (PID 1420) on WEB-DMZ-01",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "sysmon", "process_id": 1420,
                "file_path": "/var/www/uploads/sync_check.sh", "action": "create",
                "session_id": SESSION_ID, "source_origin_ip": ROGUE_IP,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:28:15Z", event_type="process_creation",
            severity="high", hostname="WEB-DMZ-01", username=SERVICE_USER,
            process_name="sh", parent_process_name="nginx", parent_process_id="1420",
            message="Process /bin/sh (PID 4210) spawned by nginx (PID 1420) on WEB-DMZ-01: /bin/sh -c /var/www/uploads/sync_check.sh",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "sysmon", "process_id": 4210, "parent_process_id": "1420",
                "command_line": "/bin/sh -c /var/www/uploads/sync_check.sh",
                "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
                "related_user": PRIMARY_USER,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:28:22Z", event_type="process_creation",
            severity="low", hostname="WEB-DMZ-01", username=SERVICE_USER,
            process_name="id", parent_process_name="sh", parent_process_id="4210",
            message="Process id (PID 4214) spawned by sh (PID 4210) on WEB-DMZ-01",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "sysmon", "process_id": 4214, "parent_process_id": "4210",
                "command_line": "id", "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:28:28Z", event_type="process_creation",
            severity="low", hostname="WEB-DMZ-01", username=SERVICE_USER,
            process_name="uname", parent_process_name="sh", parent_process_id="4210",
            message="Process uname (PID 4218) spawned by sh (PID 4210) on WEB-DMZ-01: uname -a",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "sysmon", "process_id": 4218, "parent_process_id": "4210",
                "command_line": "uname -a", "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:28:34Z", event_type="process_creation",
            severity="low", hostname="WEB-DMZ-01", username=SERVICE_USER,
            process_name="ip", parent_process_name="sh", parent_process_id="4210",
            message="Process ip (PID 4221) spawned by sh (PID 4210) on WEB-DMZ-01: ip addr show",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "sysmon", "process_id": 4221, "parent_process_id": "4210",
                "command_line": "ip addr show", "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:29:10Z", event_type="network_connection",
            severity="medium", hostname="WEB-DMZ-01", username=SERVICE_USER,
            source_ip=dmz_ip, destination_ip="10.20.4.5", process_name="sh",
            parent_process_name="nginx", parent_process_id="1420",
            message=f"Zeek NetFlow: DMZ {dmz_ip}:51101 -> 10.20.4.5:22 (subnet 10.20.4.0/24) state=REJ",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "zeek_netflow", "process_id": 4210, "protocol": "TCP",
                "source_port": 51101, "destination_port": 22, "direction": "outbound",
                "target_subnet": "10.20.4.0/24", "conn_state": "REJ", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:29:12Z", event_type="network_connection",
            severity="medium", hostname="WEB-DMZ-01", username=SERVICE_USER,
            source_ip=dmz_ip, destination_ip="10.20.4.8", process_name="sh",
            parent_process_name="nginx", parent_process_id="1420",
            message=f"Zeek NetFlow: DMZ {dmz_ip}:51102 -> 10.20.4.8:443 (subnet 10.20.4.0/24) state=REJ",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "zeek_netflow", "process_id": 4210, "protocol": "TCP",
                "source_port": 51102, "destination_port": 443, "direction": "outbound",
                "target_subnet": "10.20.4.0/24", "conn_state": "REJ", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:29:14Z", event_type="network_connection",
            severity="medium", hostname="WEB-DMZ-01", username=SERVICE_USER,
            source_ip=dmz_ip, destination_ip=app_ip, process_name="sh",
            parent_process_name="nginx", parent_process_id="1420",
            message=f"Zeek NetFlow: DMZ {dmz_ip}:51103 -> {app_ip}:22 (subnet 10.20.4.0/24) state=SYNACK",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "zeek_netflow", "process_id": 4210, "protocol": "TCP",
                "source_port": 51103, "destination_port": 22, "direction": "outbound",
                "target_subnet": "10.20.4.0/24", "conn_state": "SYNACK", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:29:16Z", event_type="network_connection",
            severity="medium", hostname="WEB-DMZ-01", username=SERVICE_USER,
            source_ip=dmz_ip, destination_ip=db_ip, process_name="sh",
            parent_process_name="nginx", parent_process_id="1420",
            message=f"Zeek NetFlow: DMZ {dmz_ip}:51104 -> {db_ip}:5432 (subnet 10.20.4.0/24) state=SYNACK",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "zeek_netflow", "process_id": 4210, "protocol": "TCP",
                "source_port": 51104, "destination_port": 5432, "direction": "outbound",
                "target_subnet": "10.20.4.0/24", "conn_state": "SYNACK", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:31:02Z", event_type="process_creation",
            severity="medium", hostname="WEB-DMZ-01", username=SERVICE_USER,
            process_name="ssh", parent_process_name="sh", parent_process_id="4210",
            message=f"Process ssh (PID 4250) spawned by sh (PID 4210): ssh {SERVICE_USER}@{app_ip} -i /var/www/.ssh/id_svc",
            subphase_id="INITIAL_ACCESS", is_chain_event=True,
            data={
                "log_source": "sysmon", "process_id": 4250, "parent_process_id": "4210",
                "command_line": f"ssh {SERVICE_USER}@{app_ip} -i /var/www/.ssh/id_svc",
                "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:31:04Z", event_type="network_connection",
            severity="medium", hostname="WEB-DMZ-01", username=SERVICE_USER,
            source_ip=dmz_ip, destination_ip=app_ip, process_name="ssh",
            parent_process_name="sh", parent_process_id="4210",
            message=f"Outbound TCP connection from {dmz_ip}:52410 to {app_ip}:22 by ssh (PID 4250)",
            subphase_id="INITIAL_ACCESS", is_chain_event=True,
            data={
                "log_source": "zeek_netflow", "process_id": 4250, "protocol": "TCP",
                "source_port": 52410, "destination_port": 22, "direction": "outbound",
                "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:31:06Z", event_type="authentication",
            severity="high", hostname="SRV-APP-04", username=SERVICE_USER,
            source_ip=dmz_ip, destination_ip=app_ip, process_name="sshd",
            parent_process_name="systemd", parent_process_id="1",
            message=f"auth.log: Accepted publickey for {SERVICE_USER} from {dmz_ip} port 52410 ssh2 SessionID={SESSION_ID}",
            subphase_id="INITIAL_ACCESS", is_chain_event=True,
            data={
                "log_source": "auth_log", "auth_package": "ssh-publickey", "logon_type": 10,
                "workstation_name": "WEB-DMZ-01", "session_id": SESSION_ID,
                "related_user": PRIMARY_USER, "source_origin_ip": ROGUE_IP,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:31:09Z", event_type="process_creation",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="bash", parent_process_name="sshd", parent_process_id="1088",
            message=f"Process bash (PID 5105) spawned by sshd (PID 1088) on SRV-APP-04 user={SERVICE_USER}",
            subphase_id="INITIAL_ACCESS", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 5105, "parent_process_id": "1088",
                "command_line": "-bash", "subject_user_name": SERVICE_USER,
                "session_id": SESSION_ID, "related_user": PRIMARY_USER,
            },
        ),
    ]


def build_phase3_chain(attack3_blob: str) -> List[Tuple[Dict[str, Any], str]]:
    """Attack 3: Secret Staging-to-Encoded Blob + paired /evidence/backup_helper.conf."""
    p = "PHASE-03"
    app_ip = HOSTS["SRV-APP-04"]
    db_ip = HOSTS["DB-SRV-01"]
    return [
        make_event(
            phase_id=p, timestamp="2026-11-20T09:53:10Z", event_type="process_creation",
            severity="low", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="whoami", parent_process_name="bash", parent_process_id="5105",
            message=f"Process whoami (PID 5120) spawned by bash (PID 5105) on SRV-APP-04",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 5120, "parent_process_id": "5105",
                "command_line": "whoami", "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:53:40Z", event_type="process_creation",
            severity="low", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="find", parent_process_name="bash", parent_process_id="5105",
            message="Process find (PID 5128) searched /opt /etc /var for *backup* on SRV-APP-04",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 5128, "parent_process_id": "5105",
                "command_line": "find /opt /etc /var -maxdepth 3 -name '*backup*'",
                "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:54:02Z", event_type="file_event",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="cat", parent_process_name="bash", parent_process_id="5105",
            message="File access: /evidence/backup_helper.conf by cat (PID 5134) on SRV-APP-04",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 5134,
                "file_path": "/evidence/backup_helper.conf", "artifact_file": "evidence/backup_helper.conf",
                "action": "access", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:54:25Z", event_type="file_event",
            severity="low", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="bash", parent_process_name="sshd", parent_process_id="1088",
            message="File access: /opt/scripts/stage_backup.ps1 by bash (PID 5105) on SRV-APP-04",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 5105,
                "file_path": "/opt/scripts/stage_backup.ps1", "action": "access", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:54:48Z", event_type="process_creation",
            severity="low", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="ls", parent_process_name="bash", parent_process_id="5105",
            message=f"Process ls (PID 5140) listed hidden dir {STAGING_DIR} on SRV-APP-04",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 5140, "parent_process_id": "5105",
                "command_line": f"ls -la {STAGING_DIR}", "subject_user_name": SERVICE_USER,
                "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:55:15Z", event_type="process_creation",
            severity="high", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="pwsh", parent_process_name="bash", parent_process_id="5105",
            message=(
                f"[Log EID 4104] ScriptBlock: $cfg='/evidence/backup_helper.conf'; "
                f"$blob=\"{attack3_blob}\"; SessionID={SESSION_ID} user={PRIMARY_USER}"
            ),
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "powershell_4104", "event_code": "4104", "process_id": 5152,
                "parent_process_id": "5105",
                "command_line": f"pwsh -NoProfile -Command $cfg='/evidence/backup_helper.conf'; $blob=\"{attack3_blob}\"",
                "artifact_file": "evidence/backup_helper.conf",
                "encoded_blob": attack3_blob,
                "cipher_hint": "See /evidence/backup_helper.conf",
                "subject_user_name": SERVICE_USER, "related_user": PRIMARY_USER,
                "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:55:30Z", event_type="file_event",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="pwsh", parent_process_name="bash", parent_process_id="5105",
            message=f"File created: {STAGING_DIR}/stage_env.tmp by pwsh (PID 5152) on SRV-APP-04",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 5152,
                "file_path": f"{STAGING_DIR}/stage_env.tmp", "action": "create", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:55:48Z", event_type="process_creation",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="python3", parent_process_name="bash", parent_process_id="5105",
            message="Process python3 (PID 5160) loaded config /evidence/backup_helper.conf on SRV-APP-04",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 5160, "parent_process_id": "5105",
                "command_line": "python3 /opt/scripts/read_helper.py /evidence/backup_helper.conf",
                "artifact_file": "evidence/backup_helper.conf",
                "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:55:50Z", event_type="file_event",
            severity="low", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="python3", parent_process_name="bash", parent_process_id="5105",
            message="File access: /evidence/backup_helper.conf by python3 (PID 5160) on SRV-APP-04",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 5160,
                "file_path": "/evidence/backup_helper.conf", "artifact_file": "evidence/backup_helper.conf",
                "action": "access", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:56:04Z", event_type="file_event",
            severity="low", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="python3", parent_process_name="bash", parent_process_id="5105",
            message=f"File access: {STAGING_DIR}/stage_env.tmp by python3 (PID 5160) on SRV-APP-04",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 5160,
                "file_path": f"{STAGING_DIR}/stage_env.tmp", "action": "access", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:57:10Z", event_type="network_connection",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            source_ip=app_ip, destination_ip=db_ip, process_name="psql",
            parent_process_name="bash", parent_process_id="5105",
            message=f"Outbound TCP connection {app_ip}:44820 -> {db_ip}:5432 by psql (PID 5180)",
            subphase_id="INITIAL_ACCESS", is_chain_event=True,
            data={
                "log_source": "zeek_netflow", "process_id": 5180, "protocol": "TCP",
                "source_port": 44820, "destination_port": 5432, "direction": "outbound",
                "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:57:12Z", event_type="authentication",
            severity="high", hostname="DB-SRV-01", username=DB_ADMIN_USER,
            source_ip=app_ip, destination_ip=db_ip, process_name="postgres",
            parent_process_name="systemd", parent_process_id="1",
            message=f"PostgreSQL authorized user={DB_ADMIN_USER} db=finance_db from {app_ip}:44820 SessionID={SESSION_ID}",
            subphase_id="INITIAL_ACCESS", is_chain_event=True,
            data={
                "log_source": "auth_log", "auth_package": "scram-sha-256", "logon_type": 3,
                "session_id": SESSION_ID, "related_user": PRIMARY_USER,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:57:25Z", event_type="database_query",
            severity="medium", hostname="DB-SRV-01", username=DB_ADMIN_USER,
            source_ip=app_ip, destination_ip=db_ip, process_name="postgres",
            message="SQL executed on finance_db: SELECT table_name FROM information_schema.tables WHERE table_schema='public';",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "postgres", "process_id": 4410, "database_name": "finance_db",
                "query_text": "SELECT table_name FROM information_schema.tables WHERE table_schema='public';",
                "rows_returned": 6, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:58:02Z", event_type="database_query",
            severity="high", hostname="DB-SRV-01", username=DB_ADMIN_USER,
            source_ip=app_ip, destination_ip=db_ip, process_name="postgres",
            message="SQL executed on finance_db: COPY public.finance_records TO STDOUT WITH CSV HEADER;",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "postgres", "process_id": 4410, "database_name": "finance_db",
                "query_text": "COPY public.finance_records TO STDOUT WITH CSV HEADER;",
                "rows_returned": 84200, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T09:58:40Z", event_type="file_event",
            severity="high", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="tar", parent_process_name="bash", parent_process_id="5105",
            message=f"File created: {ARCHIVE_PATH} ({ARCHIVE_SIZE_BYTES} bytes) by tar (PID 5190) on SRV-APP-04",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 5190,
                "file_path": ARCHIVE_PATH, "action": "create",
                "file_size_bytes": ARCHIVE_SIZE_BYTES, "session_id": SESSION_ID,
            },
        ),
    ]


def build_phase4_chain(attack4_blob: str) -> List[Tuple[Dict[str, Any], str]]:
    """Attack 4: Command Tunnel-to-Encrypted Artifact (Proxy/DNS + dropped sync_decoder.py)."""
    p = "PHASE-04"
    app_ip = HOSTS["SRV-APP-04"]
    dns_hex_prefix = base64.b64decode(attack4_blob).hex()[:32]
    return [
        make_event(
            phase_id=p, timestamp="2026-11-20T10:18:05Z", event_type="file_event",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="bash", parent_process_name="sshd", parent_process_id="1088",
            message="File created: /evidence/sync_decoder.py by bash (PID 5105) on SRV-APP-04",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 5105,
                "file_path": "/evidence/sync_decoder.py", "artifact_file": "evidence/sync_decoder.py",
                "action": "create", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:18:12Z", event_type="process_creation",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="chmod", parent_process_name="bash", parent_process_id="5105",
            message="Process chmod (PID 6110) executed: chmod +x /evidence/sync_decoder.py on SRV-APP-04",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 6110, "parent_process_id": "5105",
                "command_line": "chmod +x /evidence/sync_decoder.py",
                "artifact_file": "evidence/sync_decoder.py",
                "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:18:35Z", event_type="process_creation",
            severity="low", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="sha256sum", parent_process_name="bash", parent_process_id="5105",
            message=f"Process sha256sum (PID 6118) hashed {ARCHIVE_PATH} on SRV-APP-04",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 6118, "parent_process_id": "5105",
                "command_line": f"sha256sum {ARCHIVE_PATH}",
                "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:19:02Z", event_type="dns_query",
            severity="high", hostname="SRV-APP-04", username=SERVICE_USER,
            source_ip=app_ip, destination_ip="10.20.1.1", process_name="python3",
            message=f"DNS TXT query {dns_hex_prefix}.sync-meta.example.net rcode=NOERROR ref=/evidence/sync_decoder.py",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "dns",
                "query_name": f"{dns_hex_prefix}.sync-meta.example.net",
                "query_type": "TXT", "rcode": "NOERROR",
                "txt_record": f"v=1;decoder=evidence/sync_decoder.py;blob={attack4_blob}",
                "artifact_file": "evidence/sync_decoder.py",
                "encoded_blob": attack4_blob,
                "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:19:15Z", event_type="dns_query",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            source_ip=app_ip, destination_ip="10.20.1.1", process_name="python3",
            message=f"DNS A query {DEST_DOMAIN} resolved={DEST_IP} from {app_ip}",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "dns", "query_name": DEST_DOMAIN, "query_type": "A",
                "rcode": "NOERROR", "resolved_ip": DEST_IP, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:19:30Z", event_type="web_access",
            severity="high", hostname="SRV-APP-04", username=SERVICE_USER,
            source_ip=app_ip, destination_ip=DEST_IP, process_name="python3",
            message=(
                f"Proxy GET https://{DEST_DOMAIN}/v1/heartbeat status=200 "
                f"User-Agent='SyncClient/2.1;blob={attack4_blob}' ref=/evidence/sync_decoder.py"
            ),
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "proxy", "method": "GET", "uri_path": "/v1/heartbeat",
                "http_status": 200, "destination_domain": DEST_DOMAIN,
                "user_agent": f"SyncClient/2.1;blob={attack4_blob}",
                "artifact_file": "evidence/sync_decoder.py",
                "encoded_blob": attack4_blob,
                "bytes_sent": 512, "session_id": SESSION_ID, "related_user": PRIMARY_USER,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:19:45Z", event_type="web_access",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            source_ip=app_ip, destination_ip=DEST_IP, process_name="python3",
            message=f"Proxy POST https://{DEST_DOMAIN}/v1/checkin status=200 ref=/evidence/sync_decoder.py SessionID={SESSION_ID}",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "proxy", "method": "POST", "uri_path": "/v1/checkin",
                "http_status": 200, "destination_domain": DEST_DOMAIN,
                "user_agent": "SyncClient/2.1",
                "artifact_file": "evidence/sync_decoder.py",
                "bytes_sent": 780, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:20:10Z", event_type="process_creation",
            severity="high", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="python3", parent_process_name="bash", parent_process_id="5105",
            message="Process python3 (PID 6140) executed /evidence/sync_decoder.py on SRV-APP-04",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 6140, "parent_process_id": "5105",
                "command_line": "python3 /evidence/sync_decoder.py --blob <from_proxy_ua> --secret-env BK_SECRET",
                "artifact_file": "evidence/sync_decoder.py",
                "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:20:12Z", event_type="file_event",
            severity="low", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="python3", parent_process_name="bash", parent_process_id="5105",
            message="File access: /evidence/sync_decoder.py by python3 (PID 6140) on SRV-APP-04",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 6140,
                "file_path": "/evidence/sync_decoder.py", "artifact_file": "evidence/sync_decoder.py",
                "action": "access", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:20:25Z", event_type="file_event",
            severity="low", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="python3", parent_process_name="bash", parent_process_id="5105",
            message=f"File access: {ARCHIVE_PATH} metadata by python3 (PID 6140)",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 6140,
                "file_path": ARCHIVE_PATH, "action": "access", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:20:40Z", event_type="process_creation",
            severity="low", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="du", parent_process_name="bash", parent_process_id="5105",
            message=f"Process du (PID 6155) executed: du -sh {ARCHIVE_PATH}",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 6155, "parent_process_id": "5105",
                "command_line": f"du -sh {ARCHIVE_PATH}",
                "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:20:55Z", event_type="process_creation",
            severity="low", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="which", parent_process_name="bash", parent_process_id="5105",
            message="Process which (PID 6160) executed: which curl on SRV-APP-04",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 6160, "parent_process_id": "5105",
                "command_line": "which curl", "subject_user_name": SERVICE_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:21:10Z", event_type="dns_query",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            source_ip=app_ip, destination_ip="10.20.1.1", process_name="curl",
            message="DNS TXT query cfg-01.sync-meta.example.net rcode=NOERROR",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "dns", "query_name": "cfg-01.sync-meta.example.net",
                "query_type": "TXT", "rcode": "NOERROR", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:21:25Z", event_type="network_connection",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            source_ip=app_ip, destination_ip=DEST_IP, process_name="curl",
            parent_process_name="bash", parent_process_id="5105",
            message=f"Outbound TCP probe {app_ip}:51204 -> {DEST_IP}:{DEST_PORT} bytes=320",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "zeek_netflow", "process_id": 6170, "protocol": "TCP",
                "source_port": 51204, "destination_port": DEST_PORT, "direction": "outbound",
                "bytes_sent": 320, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:21:40Z", event_type="file_event",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="python3", parent_process_name="bash", parent_process_id="5105",
            message=f"File modified: {STAGING_DIR}/.transfer_queue ref=/evidence/sync_decoder.py",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 6140,
                "file_path": f"{STAGING_DIR}/.transfer_queue", "action": "modify",
                "artifact_file": "evidence/sync_decoder.py", "session_id": SESSION_ID,
            },
        ),
    ]


def build_phase5_chain() -> List[Tuple[Dict[str, Any], str]]:
    """Attack 5: Data Exfiltration-to-Service Disruption (IOC synthesis, egress spike, service stop, containment)."""
    p = "PHASE-05"
    app_ip = HOSTS["SRV-APP-04"]
    return [
        make_event(
            phase_id=p, timestamp="2026-11-20T10:42:05Z", event_type="process_creation",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="ls", parent_process_name="bash", parent_process_id="5105",
            message=f"Process ls (PID 7102) checked {ARCHIVE_PATH} user={SERVICE_USER} SessionID={SESSION_ID}",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 7102, "parent_process_id": "5105",
                "command_line": f"ls -lh {ARCHIVE_PATH}",
                "subject_user_name": SERVICE_USER, "related_user": PRIMARY_USER,
                "session_id": SESSION_ID, "source_origin_ip": ROGUE_IP,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:42:18Z", event_type="file_event",
            severity="medium", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="curl", parent_process_name="bash", parent_process_id="5105",
            message=f"File access: {ARCHIVE_PATH} read by curl (PID 7110) on SRV-APP-04",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 7110,
                "file_path": ARCHIVE_PATH, "action": "access", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:42:25Z", event_type="dns_query",
            severity="low", hostname="SRV-APP-04", username=SERVICE_USER,
            source_ip=app_ip, destination_ip="10.20.1.1", process_name="curl",
            message=f"DNS A query {DEST_DOMAIN} resolved={DEST_IP} from {app_ip}",
            subphase_id="RECON", is_chain_event=True,
            data={
                "log_source": "dns", "query_name": DEST_DOMAIN, "query_type": "A",
                "rcode": "NOERROR", "resolved_ip": DEST_IP, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:42:30Z", event_type="network_connection",
            severity="critical", hostname="SRV-APP-04", username=SERVICE_USER,
            source_ip=app_ip, destination_ip=DEST_IP, process_name="curl",
            parent_process_name="bash", parent_process_id="5105",
            message=(
                f"Bulk outbound TCP transfer {app_ip}:54900 -> {DEST_IP}:{DEST_PORT} "
                f"bytes_sent={ARCHIVE_SIZE_BYTES} dest={DEST_DOMAIN} SessionID={SESSION_ID} user={PRIMARY_USER}"
            ),
            subphase_id="EXFILTRATION", is_chain_event=True,
            data={
                "log_source": "zeek_netflow", "process_id": 7110, "protocol": "TCP",
                "source_port": 54900, "destination_port": DEST_PORT, "direction": "outbound",
                "bytes_sent": ARCHIVE_SIZE_BYTES, "destination_domain": DEST_DOMAIN,
                "session_id": SESSION_ID, "related_user": PRIMARY_USER,
                "source_origin_ip": ROGUE_IP, "source_asn": ROGUE_ASN,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:42:34Z", event_type="web_access",
            severity="critical", hostname="SRV-APP-04", username=SERVICE_USER,
            source_ip=app_ip, destination_ip=DEST_IP, process_name="curl",
            message=(
                f"Proxy POST {DEST_FULL_URL} status=200 bytes_sent={ARCHIVE_SIZE_BYTES} "
                f"file={ARCHIVE_PATH} SessionID={SESSION_ID} user={PRIMARY_USER}"
            ),
            subphase_id="EXFILTRATION", is_chain_event=True,
            data={
                "log_source": "proxy", "method": "POST", "uri_path": DEST_URI,
                "http_status": 200, "destination_domain": DEST_DOMAIN,
                "bytes_sent": ARCHIVE_SIZE_BYTES, "file_path": ARCHIVE_PATH,
                "session_id": SESSION_ID, "related_user": PRIMARY_USER,
                "source_origin_ip": ROGUE_IP, "source_asn": ROGUE_ASN,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:42:48Z", event_type="network_connection",
            severity="critical", hostname="SRV-APP-04", username=SERVICE_USER,
            source_ip=app_ip, destination_ip=DEST_IP, process_name="curl",
            parent_process_name="bash", parent_process_id="5105",
            message=(
                f"Bulk outbound TCP transfer chunk {app_ip}:54902 -> {DEST_IP}:{DEST_PORT} "
                f"bytes_sent=104857600 dest={DEST_DOMAIN} SessionID={SESSION_ID}"
            ),
            subphase_id="EXFILTRATION", is_chain_event=True,
            data={
                "log_source": "zeek_netflow", "process_id": 7110, "protocol": "TCP",
                "source_port": 54902, "destination_port": DEST_PORT, "direction": "outbound",
                "bytes_sent": 104857600, "destination_domain": DEST_DOMAIN,
                "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:44:10Z", event_type="process_creation",
            severity="critical", hostname="DB-SRV-01", username=DB_ADMIN_USER,
            process_name="systemctl", parent_process_name="sudo", parent_process_id="7200",
            message="Service stopped: sudo systemctl stop backup-agent.service on DB-SRV-01",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 7201, "parent_process_id": "7200",
                "command_line": "systemctl stop backup-agent.service",
                "service_name": "backup-agent.service", "service_state": "stopped",
                "subject_user_name": DB_ADMIN_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:44:18Z", event_type="process_creation",
            severity="critical", hostname="DB-SRV-01", username=DB_ADMIN_USER,
            process_name="systemctl", parent_process_name="sudo", parent_process_id="7200",
            message="Service disabled: sudo systemctl disable backup-agent.service on DB-SRV-01",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 7205, "parent_process_id": "7200",
                "command_line": "systemctl disable backup-agent.service",
                "service_name": "backup-agent.service", "service_state": "disabled",
                "subject_user_name": DB_ADMIN_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:44:32Z", event_type="process_creation",
            severity="critical", hostname="DB-SRV-01", username=DB_ADMIN_USER,
            process_name="crontab", parent_process_name="bash", parent_process_id="7190",
            message=f"Scheduled backup jobs cleared: crontab -r -u {DB_BACKUP_SVC} on DB-SRV-01",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 7212, "parent_process_id": "7190",
                "command_line": f"crontab -r -u {DB_BACKUP_SVC}",
                "subject_user_name": DB_ADMIN_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:44:45Z", event_type="file_event",
            severity="critical", hostname="DB-SRV-01", username=DB_ADMIN_USER,
            process_name="rm", parent_process_name="bash", parent_process_id="7190",
            message="File deleted: /var/backups/nightly/db_snapshot_latest.bak by rm (PID 7220) on DB-SRV-01",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 7220,
                "file_path": "/var/backups/nightly/db_snapshot_latest.bak", "action": "delete",
                "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:45:10Z", event_type="file_event",
            severity="high", hostname="SRV-APP-04", username=SERVICE_USER,
            process_name="rm", parent_process_name="bash", parent_process_id="5105",
            message=f"File deleted: {ARCHIVE_PATH} by rm (PID 7235) on SRV-APP-04",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "auditd", "process_id": 7235,
                "file_path": ARCHIVE_PATH, "action": "delete", "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:48:00Z", event_type="process_creation",
            severity="high", hostname="SRV-APP-04", username=RESPONDER_USER,
            process_name="iptables", parent_process_name="bash", parent_process_id="8001",
            message=f"Containment rule applied: iptables -A OUTPUT -d {DEST_IP} -j DROP on SRV-APP-04",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "containment", "process_id": 8010, "parent_process_id": "8001",
                "command_line": f"iptables -A OUTPUT -d {DEST_IP} -j DROP",
                "containment_action": "egress_block", "target_ip": DEST_IP,
                "subject_user_name": RESPONDER_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:48:15Z", event_type="process_creation",
            severity="high", hostname="SRV-APP-04", username=RESPONDER_USER,
            process_name="edrctl", parent_process_name="bash", parent_process_id="8001",
            message="Host isolation applied: edrctl isolate --host SRV-APP-04",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "containment", "process_id": 8015, "parent_process_id": "8001",
                "command_line": "edrctl isolate --host SRV-APP-04",
                "containment_action": "host_isolate", "target_host": "SRV-APP-04",
                "subject_user_name": RESPONDER_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:48:28Z", event_type="process_creation",
            severity="high", hostname="WEB-DMZ-01", username=RESPONDER_USER,
            process_name="edrctl", parent_process_name="bash", parent_process_id="8002",
            message="Host isolation applied: edrctl isolate --host WEB-DMZ-01",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "containment", "process_id": 8020, "parent_process_id": "8002",
                "command_line": "edrctl isolate --host WEB-DMZ-01",
                "containment_action": "host_isolate", "target_host": "WEB-DMZ-01",
                "subject_user_name": RESPONDER_USER, "session_id": SESSION_ID,
            },
        ),
        make_event(
            phase_id=p, timestamp="2026-11-20T10:48:45Z", event_type="api_access",
            severity="high", hostname="WS-014", username=RESPONDER_USER,
            source_ip="10.20.1.25", destination_ip="10.20.1.10", process_name="idp-sso",
            message=f"IdP AuditLog: RevokeSession target_user={PRIMARY_USER} SessionID={SESSION_ID}",
            subphase_id="EXECUTION", is_chain_event=True,
            data={
                "log_source": "containment", "action_name": "RevokeSession",
                "containment_action": "session_revoke", "target_user": PRIMARY_USER,
                "session_id": SESSION_ID,
            },
        ),
    ]


def _build_evidence_texts() -> Dict[str, str]:
    """Return canonical LF-normalized text contents for both read-only evidence files."""
    conf_content = f"""# SOC Arena Challenge Artifact: backup_helper.conf
# Attack Chain 3 - Secret Staging Encryption Configuration
# Encoding pipeline (apply in reverse order to decrypt):
#   Encrypt: Plaintext -> PKCS7 Pad -> AES-128-CBC -> XOR(0x4F) -> Base64
#   Decrypt: Base64 Decode -> XOR(0x4F) -> AES-128-CBC Decrypt -> PKCS7 Unpad

[cipher]
algorithm = AES-128-CBC
padding = PKCS7
xor_key = 0x{ATTACK3_XOR_KEY:02X}
encoding = base64
key_hex = {ATTACK3_AES_KEY.hex()}
iv_hex = {ATTACK3_AES_IV.hex()}

[usage_hint]
# Python (cryptography):
#   raw = base64.b64decode(blob)
#   ct  = bytes(b ^ 0x{ATTACK3_XOR_KEY:02X} for b in raw)
#   Decrypt ct with AES-128-CBC(key=bytes.fromhex(key_hex), iv=bytes.fromhex(iv_hex))
#   and PKCS7 unpad to reveal staged credentials and hidden directory.
"""

    decoder_script = '''#!/usr/bin/env python3
"""
SOC Arena Challenge Artifact: sync_decoder.py
Attack Chain 4 - RC4 Telemetry Decoder (Pure Python, Zero External Dependencies)

Key Derivation:
  rc4_key = SHA-256(attack3_secret_password.encode("utf-8")).digest()[:16]
  where attack3_secret_password is the password recovered from Attack Chain 3
  (format: db_admin:<PASSWORD>).

Usage:
  python sync_decoder.py --blob "<BASE64_FROM_PROXY_OR_DNS_LOG>" --secret "<ATTACK3_PASSWORD>"
"""

import argparse
import base64
import hashlib


def rc4_crypt(data: bytes, key: bytes) -> bytes:
    s = list(range(256))
    j = 0
    for i in range(256):
        j = (j + s[i] + key[i % len(key)]) % 256
        s[i], s[j] = s[j], s[i]
    out = bytearray()
    i = 0
    j = 0
    for byte in data:
        i = (i + 1) % 256
        j = (j + s[i]) % 256
        s[i], s[j] = s[j], s[i]
        out.append(byte ^ s[(s[i] + s[j]) % 256])
    return bytes(out)


def decode_blob(blob_b64: str, secret: str) -> str:
    key = hashlib.sha256(secret.encode("utf-8")).digest()[:16]
    ciphertext = base64.b64decode(blob_b64)
    return rc4_crypt(ciphertext, key).decode("utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Decode Attack Chain 4 RC4 telemetry blob.")
    parser.add_argument("--blob", required=True, help="Base64 ciphertext from proxy User-Agent or DNS TXT log.")
    parser.add_argument("--secret", required=True, help="Staged password recovered from Attack Chain 3.")
    args = parser.parse_args()
    print(decode_blob(args.blob, args.secret))


if __name__ == "__main__":
    main()
'''

    return {
        "backup_helper.conf": conf_content,
        "sync_decoder.py": decoder_script,
    }


def write_evidence_bundle(base_dir: Path) -> List[Path]:
    """Writes read-only challenge artifacts into scenario and output evidence/ directories."""
    texts = _build_evidence_texts()
    written: List[Path] = []
    for root in (
        base_dir / "scenarios" / SCENARIO_ID / "evidence",
        base_dir / "output" / SCENARIO_ID / "evidence",
    ):
        root.mkdir(parents=True, exist_ok=True)
        for filename, content in texts.items():
            target = root / filename
            if target.exists():
                target.chmod(stat.S_IWRITE | stat.S_IREAD)
            target.write_text(content, encoding="utf-8", newline="\n")
            target.chmod(stat.S_IREAD)
            written.append(target)
    return written


def check_no_disallowed_keywords(events: List[Dict[str, Any]]) -> None:
    for evt in events:
        blob = json.dumps(evt).lower()
        for kw in DISALLOWED_KEYWORDS:
            if kw in WORD_BOUNDARY_TERMS:
                import re
                if re.search(rf"\b{re.escape(kw)}\b", blob):
                    raise ValueError(f"Disallowed keyword '{kw}' found in {evt['event_id']} ({evt['phase_id']})")
            else:
                if kw in blob:
                    raise ValueError(f"Disallowed keyword '{kw}' found in {evt['event_id']} ({evt['phase_id']})")


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def generate(
    seed: int = DEFAULT_SEED,
    base_dir: Path = PROJECT_ROOT,
    write_files: bool = True,
) -> Dict[str, bytes]:
    rng = random.Random(seed)
    attack3_blob = encrypt_attack3_blob(ATTACK3_PLAINTEXT)
    attack4_blob = encrypt_attack4_blob(ATTACK4_PLAINTEXT, ATTACK3_SECRET_PASSWORD)
    rendered: Dict[str, bytes] = {}

    phase_specs = [
        (
            1,
            "Phishing-to-Session Hijack",
            "Phase 1: Phishing-to-Session Hijack",
            "IdP SignInLogs, OAuth AuditLogs, and proxy logs modeling impossible travel, TokenReplay, and MailboxRuleCreated -> ForwardAll.",
            "103.21.44.0/24 / External",
            "Identify the compromised SessionID and threat ASN from impossible travel and token reuse telemetry.",
            "Compromised SessionID (sess_98f2a) and ASN (AS205100) correlated",
            datetime(2026, 11, 20, 9, 0, 0, tzinfo=timezone.utc),
            build_phase1_chain(),
            [("WS-014", "10.20.1.14")] + BENIGN_WORKSTATIONS,
        ),
        (
            2,
            "Exposed Service-to-Lateral Pivot",
            "Phase 2: Exposed Service-to-Lateral Pivot",
            "Edge HTTP upload (POST /api/upload), nginx->/bin/sh child shell recon, Zeek internal port scan to 10.20.4.0/24, and SSH lateral hop as svc_web.",
            "DMZ 10.20.0.0/24 -> 10.20.4.0/24",
            "Trace the HTTP upload on WEB-DMZ-01 through child shell execution, internal port scan, and SSH pivot to SRV-APP-04.",
            "Lateral hop from WEB-DMZ-01 (10.20.0.15) to SRV-APP-04 (10.20.4.10) as svc_web verified",
            datetime(2026, 11, 20, 9, 25, 0, tzinfo=timezone.utc),
            build_phase2_chain(),
            [("WEB-DMZ-01", "10.20.0.15"), ("SRV-APP-04", "10.20.4.10")] + BENIGN_WORKSTATIONS,
        ),
        (
            3,
            "Secret Staging-to-Encoded Payload",
            "Phase 3: Secret Staging-to-Encoded Payload",
            "PowerShell EID 4104 / auditd logs containing an encrypted secret blob paired with /evidence/backup_helper.conf (AES-128-CBC + XOR 0x4F).",
            "10.20.4.0/24",
            "Extract the encrypted blob from the SRV-APP-04 scriptblock log and decrypt it using evidence/backup_helper.conf.",
            "Staged credential (db_admin) and hidden directory (/var/lib/.bk_cache) recovered",
            datetime(2026, 11, 20, 9, 50, 0, tzinfo=timezone.utc),
            build_phase3_chain(attack3_blob),
            [("SRV-APP-04", "10.20.4.10"), ("DB-SRV-01", "10.20.4.20")] + BENIGN_WORKSTATIONS,
        ),
        (
            4,
            "Command Tunnel-to-Encrypted Artifact",
            "Phase 4: Command Tunnel-to-Encrypted Artifact",
            "Anomalous proxy User-Agent and DNS TXT ciphertext paired with dropped /evidence/sync_decoder.py keyed from Attack 3 output.",
            "10.20.4.0/24 to External",
            "Decode the Base64 ciphertext in proxy/DNS logs using evidence/sync_decoder.py and the Attack 3 password.",
            "Target archive path and external destination URI decoded",
            datetime(2026, 11, 20, 10, 15, 0, tzinfo=timezone.utc),
            build_phase4_chain(attack4_blob),
            [("SRV-APP-04", "10.20.4.10"), ("DB-SRV-01", "10.20.4.20")] + BENIGN_WORKSTATIONS,
        ),
        (
            5,
            "Data Exfiltration-to-Service Disruption",
            "Phase 5: Data Exfiltration-to-Service Disruption",
            "Full-chain IOC synthesis, bulk egress byte spike to decoded destination, backup service disruption, and host isolation containment.",
            "10.20.4.0/24 to 203.0.113.80",
            "Link Attacks 1-4 IOCs to the bulk egress spike, identify wiped backup jobs, and confirm host isolation.",
            "Bulk egress, service-stop triage (backup-agent.service), and host isolation verified",
            datetime(2026, 11, 20, 10, 40, 0, tzinfo=timezone.utc),
            build_phase5_chain(),
            [("SRV-APP-04", "10.20.4.10"), ("DB-SRV-01", "10.20.4.20"), ("WEB-DMZ-01", "10.20.0.15")] + BENIGN_WORKSTATIONS,
        ),
    ]

    scen_dir = base_dir / "scenarios" / SCENARIO_ID
    out_dir = base_dir / "output" / SCENARIO_ID

    subphase_order_default = [
        ("INITIAL_ACCESS", "Initial Access", "01-INITIAL_ACCESS.json"),
        ("RECON", "Reconnaissance", "02-RECON.json"),
        ("EXECUTION", "Execution", "03-EXECUTION.json"),
        ("EXFILTRATION", "Exfiltration", "04-EXFILTRATION.json"),
    ]
    subphase_order_phase5 = [
        ("RECON", "Reconnaissance", "01-RECON.json"),
        ("INITIAL_ACCESS", "Initial Access", "02-INITIAL_ACCESS.json"),
        ("EXECUTION", "Execution", "03-EXECUTION.json"),
        ("EXFILTRATION", "Exfiltration", "04-EXFILTRATION.json"),
    ]

    unified_phases: List[Dict[str, Any]] = []
    manifest_phases: Dict[str, Any] = {}
    event_index: Dict[str, Any] = {}
    all_events_flat: List[Dict[str, Any]] = []

    for (
        pnum,
        pname,
        ptitle,
        pdesc,
        pseg,
        prompt,
        exit_gate,
        start_dt,
        chain_items,
        host_pool,
    ) in phase_specs:
        phase_id = f"PHASE-{pnum:02d}"
        paired = build_phase_events(rng, pnum, start_dt, chain_items, host_pool, total_count=100)
        events = [e for e, _ in paired]
        check_no_disallowed_keywords(events)
        all_events_flat.extend(events)

        phase_obj = {
            "scenario_id": SCENARIO_ID,
            "phase_id": phase_id,
            "phase_name": pname,
            "title": ptitle,
            "version": "2.0",
            "seed": seed,
            "description": pdesc,
            "network_segment": pseg,
            "events": events,
        }

        # Scenario flat phase file
        if write_files:
            write_json(scen_dir / "phases" / f"{SCENARIO_ID}-{phase_id}.json", phase_obj)

        # Output flat phase file & integration wrappers
        if pnum in (1, 3, 4, 5):
            if write_files:
                write_json(out_dir / f"{SCENARIO_ID}-{phase_id}.json", phase_obj)
                wrapper = {
                    "scenario_id": SCENARIO_ID,
                    "phase_id": phase_id,
                    "phase": pnum,
                    "seed": seed,
                    "source_question_prompt": prompt,
                    "exit_gate": exit_gate,
                    "telemetry_dataset_classification": "Defensive Synthetic Telemetry",
                    "logs": events,
                }
                write_json(out_dir / f"{SCENARIO_ID}-phase-{pnum:02d}-integration.json", wrapper)
        elif pnum == 2:
            jsonl_text = "\n".join(json.dumps(ev) for ev in events) + "\n"
            rendered[f"output/{SCENARIO_ID}/events.jsonl"] = jsonl_text.encode("utf-8")
            rendered[f"output/{SCENARIO_ID}/phase-02-events.jsonl"] = jsonl_text.encode("utf-8")
            t0 = datetime.fromisoformat(events[0]["timestamp"].replace("Z", "+00:00"))
            phase_plan = {
                "scenario_id": SCENARIO_ID,
                "phase_id": phase_id,
                "phase_name": pname,
                "seed": seed,
                "hostname": "WEB-DMZ-01",
                "source_ip": "185.220.101.8",
                "destination_ip": "10.20.4.10",
                "events": [
                    {
                        "offset": round((datetime.fromisoformat(ev["timestamp"].replace("Z", "+00:00")) - t0).total_seconds(), 4),
                        "event_type": ev["event_type"],
                        "event_id": ev["event_id"],
                        "severity": ev["severity"],
                        "hostname": ev.get("hostname"),
                        "username": ev.get("username"),
                        "source_ip": ev.get("source_ip"),
                        "destination_ip": ev.get("destination_ip"),
                        "process_name": ev.get("process_name"),
                        "parent_process_name": ev.get("parent_process_name"),
                        "parent_process_id": ev.get("parent_process_id"),
                        "message": ev["message"],
                        "sequence": ev.get("sequence"),
                        "data": ev["data"],
                    }
                    for ev in events
                ],
            }
            rendered[f"output/{SCENARIO_ID}/phase-02.json"] = (json.dumps(phase_plan, indent=2) + "\n").encode("utf-8")
            if write_files:
                write_phase2_outputs(out_dir, events, seed=seed)

        unified_phases.append({
            "phase_id": phase_id,
            "phase_name": pname,
            "title": ptitle,
            "description": pdesc,
            "events": events,
        })

        # Subphase files (synchronized in scenarios/ and output/)
        order = subphase_order_phase5 if pnum == 5 else subphase_order_default
        buckets: Dict[str, List[Dict[str, Any]]] = {sp_id: [] for sp_id, _, _ in order}
        for evt, sp_id in paired:
            buckets[sp_id].append(evt)

        manifest_subphases = []
        for sp_id, sp_title, sp_file in order:
            sp_events = buckets[sp_id]
            rel_path = f"{phase_id}/{sp_file}"
            sp_payload = {
                "scenario_id": SCENARIO_ID,
                "phase_id": phase_id,
                "subphase_id": sp_id,
                "subphase_title": sp_title,
                "stage": phase_id,
                "event_count": len(sp_events),
                "events": sp_events,
            }
            if write_files:
                write_json(scen_dir / "phases" / rel_path, sp_payload)
                write_json(out_dir / "phases" / rel_path, sp_payload)

            ev_ids = [e["event_id"] for e in sp_events]
            manifest_subphases.append({
                "subphase_id": sp_id,
                "subphase_title": sp_title,
                "file": rel_path,
                "event_count": len(sp_events),
                "event_ids": ev_ids,
            })
            for eid in ev_ids:
                event_index[eid] = {
                    "phase_id": phase_id,
                    "subphase_id": sp_id,
                    "file": rel_path,
                }

        manifest_phases[phase_id] = {
            "stage": phase_id,
            "subphases": manifest_subphases,
        }

    # Unified scenario JSONs
    unified = {
        "scenario_id": SCENARIO_ID,
        "title": "Hybrid Attack Chains: Log Triage & Artifact Decryption",
        "category": "Multi-Stage Hybrid Investigation",
        "execution_mode": "sequential_phases",
        "seed": seed,
        "total_events": len(all_events_flat),
        "benign_ratio": round(
            sum(1 for e in all_events_flat if e["data"]["traffic_class"] == "baseline") / len(all_events_flat),
            4,
        ),
        "difficulty_profile": {
            "difficulty": "Medium-Hard",
            "target_audience": "Tier 1 & Tier 2 SOC Analysts",
        },
        "phases": unified_phases,
    }
    # Unified scenario JSONs & metadata (never touch questions.json / hints.json / evidence_selectors.json)
    unified_bytes = (json.dumps(unified, indent=2) + "\n").encode("utf-8")
    rendered[f"scenarios/{SCENARIO_ID}/{SCENARIO_ID}.json"] = unified_bytes
    rendered[f"scenarios/{SCENARIO_ID}/{SCENARIO_ID}-v2.json"] = unified_bytes
    if write_files:
        write_json(scen_dir / f"{SCENARIO_ID}.json", unified)
        write_json(scen_dir / f"{SCENARIO_ID}-v2.json", unified)
        write_json(scen_dir / "scenario.json", HYBRID_SCENARIO_META)
        write_json(scen_dir / "scenario_config.json", HYBRID_SCENARIO_CONFIG)

    # Synchronized manifests
    manifest = {
        "scenario_id": SCENARIO_ID,
        "seed": seed,
        "total_events": len(all_events_flat),
        "phases": manifest_phases,
        "event_index": event_index,
    }
    manifest_bytes = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
    rendered[f"scenarios/{SCENARIO_ID}/subphases_manifest.json"] = manifest_bytes
    rendered[f"output/{SCENARIO_ID}/subphases_manifest.json"] = manifest_bytes

    ev_texts = _build_evidence_texts()
    for fname, text in ev_texts.items():
        rendered[f"scenarios/{SCENARIO_ID}/evidence/{fname}"] = text.encode("utf-8")
        rendered[f"output/{SCENARIO_ID}/evidence/{fname}"] = text.encode("utf-8")

    if write_files:
        write_json(scen_dir / "subphases_manifest.json", manifest)
        write_json(out_dir / "subphases_manifest.json", manifest)
        # Evidence artifact bundle (read-only)
        evidence_files = write_evidence_bundle(base_dir)
        print(f"Generated {len(all_events_flat)} events across 5 phases (seed={seed}).")
        print(f"Benign ratio: {unified['benign_ratio'] * 100:.1f}%")
        print(f"Evidence artifacts written: {len(evidence_files)}")

    return rendered


if __name__ == "__main__":
    generate()
