"""Username/email + password auth with HMAC tokens.

Works in memory when Supabase is offline. When the DB is configured, accounts
persist in public.accounts (password hashes only).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging
import os
import re
import secrets
import time
import uuid
from pathlib import Path
from typing import Any

from app.db.client import get_supabase, supabase_enabled
from app.db.repository import arena_repository
from app.services.state import state

logger = logging.getLogger("soc_arena")

ALLOWLIST_PATH = Path(__file__).resolve().parents[2] / "data" / "allowed_participants.json"
_allowlist_cache: tuple[float, bool, set[str]] | None = None


def load_login_allowlist() -> tuple[bool, set[str]]:
    """Return (restrict_login, allowed_usernames) from data/allowed_participants.json."""
    global _allowlist_cache
    if not ALLOWLIST_PATH.exists():
        return False, set()
    try:
        mtime = ALLOWLIST_PATH.stat().st_mtime
        if _allowlist_cache is not None and _allowlist_cache[0] == mtime:
            return _allowlist_cache[1], _allowlist_cache[2]
        raw = json.loads(ALLOWLIST_PATH.read_text(encoding="utf-8"))
        restrict = bool(raw.get("restrict_login", False))
        usernames = {
            str(item).strip().lower()
            for item in (raw.get("usernames") or [])
            if str(item).strip()
        }
        _allowlist_cache = (mtime, restrict, usernames)
        return restrict, usernames
    except Exception:
        logger.exception("Failed to read allowed_participants.json")
        return False, set()

USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{2,31}$")
TOKEN_TTL_SECONDS = 24 * 60 * 60
PBKDF2_ROUNDS = 120_000
# Bump to invalidate all previously issued browser JWT sessions immediately.
MIN_TOKEN_EPOCH = 2


def current_session_epoch() -> int:
    try:
        from app.services.ops_service import get_ops_state

        raw = int(get_ops_state().get("sessionEpoch") or MIN_TOKEN_EPOCH)
        return max(MIN_TOKEN_EPOCH, raw)
    except Exception:
        return MIN_TOKEN_EPOCH

_accounts: dict[str, dict[str, Any]] = {}
_email_index: dict[str, str] = {}


def _secret() -> bytes:
    raw = (os.environ.get("AUTH_JWT_SECRET") or "soc-arena-local-dev-secret").encode(
        "utf-8"
    )
    return raw


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _b64url_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def hash_password(password: str, salt: str | None = None) -> str:
    salt_bytes = (salt or secrets.token_hex(16)).encode("utf-8")
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt_bytes, PBKDF2_ROUNDS
    )
    return f"pbkdf2_sha256${PBKDF2_ROUNDS}${salt_bytes.decode('utf-8')}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, rounds, salt, digest = stored.split("$", 3)
    except ValueError:
        return False
    if algo != "pbkdf2_sha256":
        return False
    check = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), int(rounds)
    ).hex()
    return hmac.compare_digest(check, digest)


def issue_token(account: dict[str, Any]) -> tuple[str, str]:
    expires_at = int(time.time()) + TOKEN_TTL_SECONDS
    header = _b64url(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    payload = _b64url(
        json.dumps(
            {
                "sub": account["id"],
                "username": account["username"],
                "email": account["email"],
                "participant_id": account["participant_id"],
                "epoch": current_session_epoch(),
                "exp": expires_at,
            }
        ).encode("utf-8")
    )
    signature = _b64url(
        hmac.new(_secret(), f"{header}.{payload}".encode("ascii"), hashlib.sha256).digest()
    )
    expires_iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(expires_at))
    return f"{header}.{payload}.{signature}", expires_iso


def decode_token(token: str) -> dict[str, Any] | None:
    try:
        header, payload, signature = token.split(".")
    except ValueError:
        return None
    expected = _b64url(
        hmac.new(_secret(), f"{header}.{payload}".encode("ascii"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(expected, signature):
        return None
    try:
        data = json.loads(_b64url_decode(payload))
    except (ValueError, json.JSONDecodeError):
        return None
    if int(data.get("exp") or 0) <= int(time.time()):
        return None
    if int(data.get("epoch") or 0) < current_session_epoch():
        return None
    return data


def _public_user(account: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": account["id"],
        "username": account["username"],
        "email": account["email"],
        "display_name": account["display_name"],
        "participant_id": account["participant_id"],
    }


def _session_payload(account: dict[str, Any]) -> dict[str, Any]:
    token, expires_at = issue_token(account)
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_at": expires_at,
        "user": _public_user(account),
    }


def _remember(account: dict[str, Any]) -> None:
    _accounts[account["username"]] = account
    _email_index[account["email"]] = account["username"]


def _load_from_db(login: str) -> dict[str, Any] | None:
    if not supabase_enabled():
        return None
    client = get_supabase()
    if client is None:
        return None
    try:
        query = client.table("accounts").select("*")
        if "@" in login:
            rows = query.eq("email", login).limit(1).execute().data or []
        else:
            rows = query.eq("username", login).limit(1).execute().data or []
        if not rows:
            return None
        row = rows[0]
        account = {
            "id": str(row["id"]),
            "username": row["username"],
            "email": row["email"],
            "display_name": row.get("display_name") or row["username"],
            "participant_id": row.get("participant_id") or row["username"],
            "password_hash": row["password_hash"],
        }
        _remember(account)
        return account
    except Exception:
        logger.exception("Failed to load account from Supabase")
        return None


def _persist_account(account: dict[str, Any]) -> None:
    if not supabase_enabled():
        return
    client = get_supabase()
    if client is None:
        return
    try:
        arena_repository.upsert_participant(
            state,
            account["participant_id"],
            account["display_name"],
        )
        client.table("accounts").upsert(
            {
                "id": account["id"],
                "username": account["username"],
                "email": account["email"],
                "display_name": account["display_name"],
                "participant_id": account["participant_id"],
                "password_hash": account["password_hash"],
            }
        ).execute()
    except Exception:
        logger.exception("Failed to persist account to Supabase; kept in memory")


def find_account(login: str) -> dict[str, Any] | None:
    key = login.strip().lower()
    if not key:
        return None
    username = _email_index.get(key, key)
    account = _accounts.get(username)
    if account:
        return account
    return _load_from_db(key)


def register_account(
    *,
    username: str,
    email: str,
    password: str,
    display_name: str | None = None,
) -> dict[str, Any]:
    username = username.strip().lower()
    email = email.strip().lower()
    display = (display_name or username).strip() or username
    if not USERNAME_RE.match(username):
        raise ValueError(
            "Username must be 3–32 chars (lowercase letters, numbers, dashes, underscores)."
        )
    if "@" not in email or "." not in email.split("@")[-1]:
        raise ValueError("Enter a valid email address.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")
    if find_account(username) or find_account(email):
        raise ValueError("That username or email is already registered.")

    account = {
        "id": str(uuid.uuid4()),
        "username": username,
        "email": email,
        "display_name": display,
        "participant_id": username,
        "password_hash": hash_password(password),
    }
    _remember(account)
    arena_repository.upsert_participant(state, username, display)
    _persist_account(account)
    return _session_payload(account)


def login_account(*, login: str, password: str) -> dict[str, Any]:
    restrict, allowed_usernames = load_login_allowlist()
    account = find_account(login)
    if account is None or not verify_password(password, account["password_hash"]):
        raise ValueError("Invalid username/email or password.")
    if restrict and account["username"].strip().lower() not in allowed_usernames:
        raise ValueError("This account is not authorized for the arena.")
    arena_repository.upsert_participant(
        state, account["participant_id"], account["display_name"]
    )
    return _session_payload(account)
