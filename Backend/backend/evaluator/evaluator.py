"""
SOC Arena — Automated Evaluator (v2.6 — Canonical Source, Dedup & Zero-Disk Self-Test)
==============================================================================
Fixes both real-log QA issues while remaining 100% backward compatible:
  1. Built-in Event Normalizer (`normalize_event` + `load_events`):
     - Automatically flattens nested `event["data"]` fields onto top-level keys
       (matching the project's `evaluator_normalizer` behavior) and aliases
       `host` <-> `hostname`, so raw unified logs (`SOC-IDS-001.json`) work
       directly without pre-normalization.
     - Loads raw unified `{"phases": [{"events": [...]}]}`, single-phase
       `{"events": [...]}`, flat JSON arrays, JSONL files, or directories.
  2. Quote-Agnostic `$blob` Extraction:
     - Matches `$blob="..."`, `$blob='...'`, `$blob = "..."`, `$blob=\"...\"`,
       or unquoted Base64 blobs on `P03-Q004` / `P03-Q008` (and `blob=...` on
       `P04-Q007` / `P04-Q008`), even if an older selector file is passed.
  3. Full Self-Test & Real-Log CLI:
     - Built-in self-test tests BOTH raw nested unified logs with double-quoted
       `$blob="..."` AND flat normalized logs with single-quoted `$blob='...'`.

Usage:
  1. Built-in self-test (tests raw nested unified logs + double-quoted $blob):
       python evaluator.py

  2. Validate all 40 questions directly against raw unified logs:
       python evaluator.py --logs simulation/scenarios/SOC-IDS-001/SOC-IDS-001.json
       python evaluator.py --logs path/to/SOC-IDS-001.json --selectors master_json/evidence_selectors.json --answers master_json/answers_key.json --evidence-root path/to/evidence
"""

from __future__ import annotations

import argparse
import base64
import configparser
import hashlib
import json
import posixpath
import re
from pathlib import Path
from typing import Any, Optional

try:
    from cryptography.hazmat.primitives import padding as sym_padding
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    _HAS_CRYPTOGRAPHY = True
except ImportError:
    _HAS_CRYPTOGRAPHY = False

FALLBACK_P3_BLOB_REGEX = r"\$blob\s*=\s*(?:\\?['\"])?([A-Za-z0-9+/=]{16,})(?:\\?['\"])?"
FALLBACK_P4_BLOB_REGEX = r"blob\s*=\s*(?:\\?['\"])?([A-Za-z0-9+/=]{16,})(?:\\?['\"])?"


def normalize_scalar(value: Any, normalize_type: Optional[str] = None) -> str:
    """Normalizes int, float, or str log values into clean exact strings for grading."""
    if value is None:
        return ""
    if normalize_type == "numeric_string" or isinstance(value, (int, float)):
        if isinstance(value, bool):
            return str(value).lower()
        if isinstance(value, float) and value.is_integer():
            return str(int(value))
        if isinstance(value, int):
            return str(value)
        cleaned = str(value).strip()
        if re.fullmatch(r"\d+\.0+", cleaned):
            return cleaned.split(".", 1)[0]
        return cleaned
    return str(value).strip()


def normalize_event(raw_event: dict[str, Any], default_phase_id: Optional[str] = None) -> dict[str, Any]:
    """
    Flattens nested `data` fields onto the top-level event dict (matching the
    project's `evaluator_normalizer`) so selectors work on both raw unified
    logs and pre-flattened evaluator events.
    """
    if not isinstance(raw_event, dict):
        return {}

    flat: dict[str, Any] = {}
    nested_data = raw_event.get("data")
    if isinstance(nested_data, dict):
        for k, v in nested_data.items():
            if v is not None:
                flat[k] = v

    for k, v in raw_event.items():
        if k == "data":
            continue
        if v is not None or k not in flat:
            flat[k] = v

    # Preserve original data dict in case downstream callers inspect it
    if isinstance(nested_data, dict):
        flat["data"] = nested_data

    # Fill phase_id from parent phase container if missing on the event
    if default_phase_id and not flat.get("phase_id"):
        flat["phase_id"] = default_phase_id

    # Normalize host <-> hostname aliases so selectors using either key match
    host_val = flat.get("host") or flat.get("hostname")
    if host_val:
        flat.setdefault("host", host_val)
        flat.setdefault("hostname", host_val)

    # Normalize event_code to string if stored as int on some sources
    if isinstance(flat.get("event_code"), int):
        flat["event_code"] = str(flat["event_code"])

    return flat


def normalize_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Normalizes a list of raw or already-flat event dicts."""
    return [normalize_event(ev) for ev in events if isinstance(ev, dict)]


def deduplicate_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Deduplicates events by event_id/id/log_id while preserving order.
    Prevents double-counting when directories contain both canonical subphase
    files and consolidated phase files.
    """
    deduped: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for ev in events:
        if not isinstance(ev, dict):
            continue
        eid = ev.get("event_id") or ev.get("id") or ev.get("log_id")
        if eid is not None:
            eid_str = str(eid)
            if eid_str in seen_ids:
                continue
            seen_ids.add(eid_str)
        deduped.append(ev)
    return deduped


def _is_skipped_path(path: Path) -> bool:
    parts_lower = {p.lower() for p in path.parts}
    if "legacy_baseline" in parts_lower or "__pycache__" in parts_lower:
        return True
    name_lower = path.name.lower()
    return any(
        skip in name_lower
        for skip in (
            "question",
            "hint",
            "selector",
            "answer",
            "manifest",
            "report",
            "schema",
            "config",
            "manual",
            "integration",
            "investigation",
            "scenario.json",
        )
    )


def _find_canonical_subphase_files(root: Path) -> list[Path]:
    """
    Finds canonical PHASE-01..PHASE-05 subphase JSON files directly under `root`
    (or `root/phases`) so consolidated phase files in the same folder are not double-loaded.
    """
    search_bases = [root]
    if (root / "phases").is_dir():
        search_bases.insert(0, root / "phases")

    for base in search_bases:
        phase_dirs = sorted(
            d for d in base.iterdir()
            if d.is_dir() and re.fullmatch(r"PHASE[-_]?0?[1-5]", d.name, flags=re.IGNORECASE)
        )
        if phase_dirs:
            files: list[Path] = []
            for pdir in phase_dirs:
                for jf in sorted(pdir.glob("*.json")):
                    if not _is_skipped_path(jf):
                        files.append(jf)
            if files:
                return files
    return []


def load_events(logs_path: Path) -> list[dict[str, Any]]:
    """
    Loads, normalizes, and deduplicates events from:
      - Unified scenario JSON: {"phases": [{"phase_id": ..., "events": [...]}]}
      - Single-phase JSON: {"events": [...]} or {"logs": [...]}
      - Flat JSON array: [{...}, ...]
      - JSONL file (.jsonl)
      - Directory: prefers canonical PHASE-01..PHASE-05 subphase folders over
        consolidated phase files (ignoring legacy_baseline/) and deduplicates by event_id.
    """
    if logs_path.is_dir():
        canonical_subphases = _find_canonical_subphase_files(logs_path)
        if canonical_subphases:
            collected: list[dict[str, Any]] = []
            for f in canonical_subphases:
                try:
                    collected.extend(load_events(f))
                except ValueError:
                    continue
            return deduplicate_events(collected)

        for unified_name in ("SOC-IDS-001.json", "SOC-IDS-001-v2.json"):
            candidate = logs_path / unified_name
            if candidate.is_file():
                return deduplicate_events(load_events(candidate))

        collected = []
        for f in sorted(logs_path.rglob("*.json")):
            if _is_skipped_path(f):
                continue
            try:
                collected.extend(load_events(f))
            except ValueError:
                continue
        if not collected:
            for f in sorted(logs_path.rglob("*.jsonl")):
                if _is_skipped_path(f):
                    continue
                collected.extend(load_events(f))
        return deduplicate_events(collected)

    text = logs_path.read_text(encoding="utf-8-sig").strip()
    if logs_path.suffix.lower() == ".jsonl":
        raw_list = [json.loads(line) for line in text.splitlines() if line.strip()]
        return deduplicate_events(normalize_events(raw_list))

    parsed = json.loads(text)
    if isinstance(parsed, list):
        return deduplicate_events(normalize_events(parsed))

    if isinstance(parsed, dict):
        if isinstance(parsed.get("phases"), list):
            out: list[dict[str, Any]] = []
            for ph in parsed["phases"]:
                if not isinstance(ph, dict):
                    continue
                pid = ph.get("phase_id")
                ph_events = ph.get("events") or ph.get("logs") or []
                for ev in ph_events:
                    if isinstance(ev, dict):
                        out.append(normalize_event(ev, default_phase_id=pid))
            return deduplicate_events(out)
        if isinstance(parsed.get("events"), list):
            pid = parsed.get("phase_id")
            return deduplicate_events(
                [normalize_event(ev, default_phase_id=pid) for ev in parsed["events"] if isinstance(ev, dict)]
            )
        if isinstance(parsed.get("logs"), list):
            pid = parsed.get("phase_id")
            return deduplicate_events(
                [normalize_event(ev, default_phase_id=pid) for ev in parsed["logs"] if isinstance(ev, dict)]
            )

    raise ValueError(f"Unrecognized log JSON structure in {logs_path}")


def _render_template(template: str, context: dict[str, Any]) -> str:
    """Replaces ${key} tokens without colliding with FLAG{...} braces."""
    def _sub(match: re.Match[str]) -> str:
        token = match.group(1)
        if token not in context:
            raise KeyError(f"Missing template field '{token}' in context keys: {sorted(context.keys())}")
        return str(context[token])
    return re.sub(r"\$\{([A-Za-z0-9_.]+)\}", _sub, template)


def _rc4_crypt(data: bytes, key: bytes) -> bytes:
    s = list(range(256))
    j = 0
    for i in range(256):
        j = (j + s[i] + key[i % len(key)]) % 256
        s[i], s[j] = s[j], s[i]
    out = bytearray()
    i = j = 0
    for byte in data:
        i = (i + 1) % 256
        j = (j + s[i]) % 256
        s[i], s[j] = s[j], s[i]
        out.append(byte ^ s[(s[i] + s[j]) % 256])
    return bytes(out)


def _decrypt_aes_xor_base64(blob_b64: str, config_text: str) -> str:
    if not _HAS_CRYPTOGRAPHY:
        raise RuntimeError("cryptography package required for AES-128-CBC decryption.")
    cp = configparser.ConfigParser()
    cp.read_string(config_text)
    key = bytes.fromhex(cp["cipher"]["key_hex"].strip())
    iv = bytes.fromhex(cp["cipher"]["iv_hex"].strip())
    xor_key = int(cp["cipher"]["xor_key"].strip(), 0)

    raw = base64.b64decode(blob_b64)
    ct = bytes(b ^ xor_key for b in raw)
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    dec = cipher.decryptor()
    padded = dec.update(ct) + dec.finalize()
    unpadder = sym_padding.PKCS7(128).unpadder()
    pt = unpadder.update(padded) + unpadder.finalize()
    return pt.decode("utf-8")


def _decrypt_rc4_sha256(blob_b64: str, secret: str) -> str:
    key = hashlib.sha256(secret.encode("utf-8")).digest()[:16]
    ct = base64.b64decode(blob_b64)
    return _rc4_crypt(ct, key).decode("utf-8")


def _match_blob(text: str, configured_regex: str, fallback_regex: str) -> str:
    """Extracts Base64 blob using configured regex first, falling back to quote-agnostic matcher."""
    for pattern in (configured_regex, fallback_regex):
        if not pattern:
            continue
        m = re.search(pattern, text)
        if m:
            return m.group(1)
    raise ValueError(f"Blob regex did not match text: {text[:160]!r}")


class QuestionEvaluator:
    """Resolves expected answers directly from raw or normalized events + derivation rules and grades submissions."""

    def __init__(
        self,
        selectors: list[dict[str, Any]],
        answers_key: Optional[dict[str, Any]] = None,
        artifact_texts: Optional[dict[str, str]] = None,
        evidence_root: Optional[Path] = None,
    ) -> None:
        self.selectors_by_qid: dict[str, dict[str, Any]] = {
            s["question_id"]: s for s in selectors
        }
        self.answers_by_qid: dict[str, dict[str, Any]] = {}
        if answers_key:
            for ph in answers_key.get("phases", {}).values():
                for item in ph.get("answers", []):
                    self.answers_by_qid[item["ui_id"]] = item
        self.artifact_texts = dict(artifact_texts or {})
        self.evidence_root = evidence_root

    @staticmethod
    def _field_equals(ev_val: Any, sel_val: Any) -> bool:
        if ev_val == sel_val:
            return True
        if isinstance(sel_val, str) and isinstance(ev_val, (int, float)):
            return normalize_scalar(ev_val, "numeric_string") == sel_val
        if isinstance(ev_val, str) and isinstance(sel_val, (int, float)):
            return ev_val.strip() == normalize_scalar(sel_val, "numeric_string")
        return False

    @classmethod
    def _match_single_event(cls, events: list[dict[str, Any]], selector: dict[str, Any]) -> dict[str, Any]:
        deduped = deduplicate_events(events)
        hits = []
        for ev in deduped:
            needs_norm = (
                (isinstance(ev.get("data"), dict) and not all(k in ev for k in ev["data"]))
                or ("host" not in ev or "hostname" not in ev)
            )
            ev_checked = normalize_event(ev) if needs_norm else ev
            if all(cls._field_equals(ev_checked.get(k), v) for k, v in selector.items()):
                hits.append(ev_checked)
        if len(hits) != 1:
            raise ValueError(f"Selector {selector} matched {len(hits)} unique events (expected exactly 1).")
        return hits[0]

    def _load_artifact_text(self, artifact_path: str) -> str:
        rel = artifact_path.lstrip("/")
        if rel in self.artifact_texts:
            return self.artifact_texts[rel]
        if artifact_path in self.artifact_texts:
            return self.artifact_texts[artifact_path]

        search_roots: list[Path] = []
        if self.evidence_root:
            search_roots.append(self.evidence_root)
            search_roots.append(self.evidence_root / "evidence")
        search_roots.extend([Path.cwd(), Path.cwd() / "evidence"])

        for root in search_roots:
            for candidate in (root / rel, root / Path(rel).name):
                if candidate.exists() and candidate.is_file():
                    return candidate.read_text(encoding="utf-8")

        raise FileNotFoundError(
            f"Evidence artifact not found: {artifact_path} (searched {[str(r) for r in search_roots]})"
        )

    @staticmethod
    def _apply_field_transform(val: str, transform: dict[str, Any]) -> str:
        mode = transform.get("mode")
        if mode == "strip_suffix":
            suffix = transform.get("suffix", "")
            return val[:-len(suffix)] if suffix and val.endswith(suffix) else val
        if mode == "strip_prefix":
            prefix = transform.get("prefix", "")
            return val[len(prefix):] if prefix and val.startswith(prefix) else val
        return val

    def resolve_expected_answer(
        self,
        question_id: str,
        events: list[dict[str, Any]],
        resolved_cache: Optional[dict[str, str]] = None,
    ) -> str:
        """Deterministically computes the exact expected string answer from raw or normalized events."""
        cache = resolved_cache if resolved_cache is not None else {}
        if question_id in cache:
            return cache[question_id]

        spec = self.selectors_by_qid[question_id]
        primary = self._match_single_event(events, spec["evidence_selector"])
        secondary: dict[str, dict[str, Any]] = {}
        for alias, sec_sel in spec.get("secondary_selectors", {}).items():
            secondary[alias] = self._match_single_event(events, sec_sel)

        deriv = spec.get("derivation") or {
            "mode": "direct",
            "source_field": spec["answer_fields"][0],
        }
        mode = deriv["mode"]

        if mode == "direct":
            result = normalize_scalar(primary.get(deriv["source_field"]))

        elif mode == "to_string":
            result = normalize_scalar(
                primary.get(deriv["source_field"]),
                normalize_type=deriv.get("normalize_type", "numeric_string"),
            )

        elif mode == "dirname":
            raw = normalize_scalar(primary.get(deriv["source_field"]))
            result = posixpath.dirname(raw)

        elif mode == "split_prefix":
            raw = normalize_scalar(primary.get(deriv["source_field"]))
            result = raw.split(deriv["delimiter"], 1)[0].strip()

        elif mode == "regex_extract":
            raw = normalize_scalar(primary.get(deriv["source_field"]))
            m = re.search(deriv["pattern"], raw)
            if not m:
                raise ValueError(f"{question_id}: regex {deriv['pattern']} did not match '{raw}'")
            result = m.group(int(deriv.get("group", 1)))

        elif mode == "compose":
            ctx: dict[str, Any] = {}
            for k, v in primary.items():
                if k != "data":
                    ctx[k] = normalize_scalar(v)
            for alias, ev in secondary.items():
                for k, v in ev.items():
                    if k != "data":
                        ctx[f"{alias}.{k}"] = normalize_scalar(v)

            for key_name, transform in deriv.get("field_transforms", {}).items():
                if key_name in ctx:
                    ctx[key_name] = self._apply_field_transform(ctx[key_name], transform)

            result = _render_template(deriv["template"], ctx)

        elif mode == "decrypt_aes_xor_base64":
            raw_msg = normalize_scalar(primary.get(deriv["source_field"]))
            blob_b64 = _match_blob(raw_msg, deriv.get("blob_regex", ""), FALLBACK_P3_BLOB_REGEX)
            art_path = normalize_scalar(primary.get(deriv["config_artifact_field"]))
            cfg_txt = self._load_artifact_text(art_path)
            plaintext = _decrypt_aes_xor_base64(blob_b64, cfg_txt)
            m_out = re.search(deriv["post_extract_regex"], plaintext)
            if not m_out:
                raise ValueError(f"{question_id}: post_extract_regex failed on decrypted plaintext")
            if "template" in deriv:
                vals = {f"group{i}": m_out.group(i) for i in range(1, len(m_out.groups()) + 1)}
                result = _render_template(deriv["template"], vals)
            else:
                result = m_out.group(int(deriv.get("group", 1)))

        elif mode == "decrypt_rc4_sha256":
            raw_val = normalize_scalar(primary.get(deriv["source_field"]))
            blob_b64 = _match_blob(raw_val, deriv.get("blob_regex", ""), FALLBACK_P4_BLOB_REGEX)
            secret = self.resolve_expected_answer(deriv["secret_ref_question"], events, cache)
            plaintext = _decrypt_rc4_sha256(blob_b64, secret)
            m_out = re.search(deriv["post_extract_regex"], plaintext)
            if not m_out:
                raise ValueError(f"{question_id}: post_extract_regex failed on RC4 plaintext '{plaintext}'")
            extracted = m_out.group(int(deriv.get("group", 1)))
            if "template" in deriv:
                result = _render_template(deriv["template"], {"value": extracted})
            else:
                result = extracted
        else:
            raise ValueError(f"Unsupported derivation mode: {mode}")

        cache[question_id] = result
        return result

    def grade_submission(
        self,
        question_id: str,
        submitted_answer: Any,
        events: Optional[list[dict[str, Any]]] = None,
        resolved_cache: Optional[dict[str, str]] = None,
    ) -> dict[str, Any]:
        """Grades a single participant submission with strict exact-string + numeric normalization."""
        submitted = normalize_scalar(submitted_answer)
        if events is not None and question_id in self.selectors_by_qid:
            expected = self.resolve_expected_answer(question_id, events, resolved_cache)
        elif question_id in self.answers_by_qid:
            expected = normalize_scalar(self.answers_by_qid[question_id]["answer"])
        else:
            raise KeyError(f"Unknown question_id: {question_id}")

        accepted = [expected]
        if question_id in self.answers_by_qid:
            for variant in self.answers_by_qid[question_id].get("accepted_variants", []):
                accepted.append(normalize_scalar(variant))

        correct = submitted in accepted
        points = int(self.answers_by_qid.get(question_id, {}).get("points", 0))
        return {
            "question_id": question_id,
            "submitted": submitted,
            "expected": expected,
            "correct": correct,
            "points_awarded": points if correct else 0,
        }


class SOCEvaluator:
    """Backward-compatible 5-phase rubric evaluator against answers.json."""

    def __init__(self, answers_path: Path = Path("answers.json")) -> None:
        self.answers_path = answers_path
        self.answer_key = json.loads(answers_path.read_text(encoding="utf-8-sig"))
        self.scoring = self.answer_key.get("scoring", {})
        self.phases_by_id: dict[str, dict[str, Any]] = {
            p["phase_id"]: p for p in self.answer_key.get("phases", [])
        }
        self.results: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _normalize(text: str) -> str:
        return re.sub(r"\s+", " ", text.strip().lower())

    @classmethod
    def _contains_token(cls, haystack_norm: str, token: str) -> bool:
        return token.strip().lower() in haystack_norm

    def evaluate_phase(
        self,
        phase_id: str,
        trainee_answer: str,
        simulator: Optional[Any] = None,
    ) -> dict[str, Any]:
        if phase_id not in self.phases_by_id:
            raise ValueError(f"Unknown phase_id in answers.json: {phase_id}")

        phase = self.phases_by_id[phase_id]
        criteria = phase.get("evaluation_criteria", {})
        max_points = int(phase.get("points", 20))
        required = criteria.get("required_concepts", [])
        accepted = criteria.get("accepted_indicators", [])
        min_indicators = int(criteria.get("minimum_indicators_matched", 3))

        ans_norm = self._normalize(trainee_answer)
        matched_required = [c for c in required if self._contains_token(ans_norm, c)]
        missing_required = [c for c in required if c not in matched_required]
        matched_indicators = [i for i in accepted if self._contains_token(ans_norm, i)]

        req_ratio = (len(matched_required) / len(required)) if required else 1.0
        ind_ratio = min(1.0, len(matched_indicators) / max(1, min_indicators))

        raw_score = round(max_points * (0.6 * req_ratio + 0.4 * ind_ratio))
        passed = (len(matched_indicators) >= min_indicators) and (req_ratio >= 0.5)
        points_awarded = raw_score if passed else min(raw_score, max_points // 2)

        phase_unlocked = False
        if passed and simulator is not None:
            simulator.confirm_phase(phase_id)
            phase_unlocked = True

        result = {
            "phase_id": phase_id,
            "storyline_stage": phase.get("storyline_stage"),
            "exit_gate": phase.get("exit_gate"),
            "passed": passed,
            "points_awarded": points_awarded,
            "max_points": max_points,
            "matched_required_concepts": matched_required,
            "missing_required_concepts": missing_required,
            "matched_indicators": matched_indicators,
            "minimum_indicators_required": min_indicators,
            "phase_confirmed_in_simulator": phase_unlocked,
            "feedback": (
                f"Passed {phase_id}! Matched {len(matched_indicators)} indicators."
                if passed
                else f"Not passed yet. Include missing key concepts: {', '.join(missing_required[:3])}."
            ),
        }
        self.results[phase_id] = result
        return result


def _discover_default_file(candidates: list[Path]) -> Path:
    for p in candidates:
        if p.exists():
            return p
    raise FileNotFoundError(f"Could not find required file in candidates: {[str(c) for c in candidates]}")


def validate_against_logs(
    logs_path: Path,
    selectors_path: Path,
    answers_path: Path,
    evidence_root: Optional[Path] = None,
) -> int:
    """Validates all 40 questions against raw unified or flat logs."""
    selectors = json.loads(selectors_path.read_text(encoding="utf-8-sig"))
    answers_key = json.loads(answers_path.read_text(encoding="utf-8-sig"))
    events = load_events(logs_path)

    ev_root = evidence_root
    if ev_root is None:
        base_dir = logs_path if logs_path.is_dir() else logs_path.parent
        for cand in (base_dir / "evidence", base_dir, base_dir.parent / "evidence"):
            if cand.exists():
                ev_root = cand
                break

    qe = QuestionEvaluator(selectors=selectors, answers_key=answers_key, evidence_root=ev_root)
    cache: dict[str, str] = {}
    passed = 0
    failed = 0

    for ph in answers_key["phases"].values():
        for item in ph["answers"]:
            qid = item["ui_id"]
            expected_key = item["answer"]
            try:
                derived = qe.resolve_expected_answer(qid, events, cache)
                res = qe.grade_submission(qid, expected_key, events=events, resolved_cache=cache)
                if derived == expected_key and res["correct"]:
                    passed += 1
                    print(f"  [PASS] {qid}: {derived}")
                else:
                    failed += 1
                    print(f"  [FAIL] {qid}: derived={derived!r} != key={expected_key!r}")
            except Exception as exc:
                failed += 1
                print(f"  [FAIL] {qid}: {exc}")

    print(f"\nValidation summary ({logs_path}): {passed}/{passed + failed} PASSED, {failed} FAILED (loaded {len(events)} events)")
    return 0 if failed == 0 else 1


def run_self_test() -> None:
    """
    Tests all 40 questions against BOTH:
      1. Raw nested unified logs (`{"phases": [{"events": [{"hostname": ..., "data": {...}}]}]}`)
         with double-quoted `$blob="..."` (exact real-log format)
      2. Flat normalized logs with single-quoted `$blob='...'`
    """
    here = Path(__file__).resolve().parent
    sel_path = _discover_default_file([
        Path("evidence_selectors_8per_phase.json"),
        Path("evidence_selectors.json"),
        here / "evidence_selectors.json",
        here.parent / "master_json" / "evidence_selectors.json",
    ])
    ans_path = _discover_default_file([
        Path("answers_key_8per_phase.json"),
        Path("answers_key.json"),
        here / "answers_key.json",
        here.parent / "master_json" / "answers_key.json",
    ])

    selectors = json.loads(sel_path.read_text(encoding="utf-8-sig"))
    answers_key = json.loads(ans_path.read_text(encoding="utf-8-sig"))

    backup_conf = """[cipher]
algorithm = AES-128-CBC
padding = PKCS7
xor_key = 0x4F
encoding = base64
key_hex = 1eebf4464f7ac7f4200a699db65db753
iv_hex = 543818ae72d6458c566f01db00c871bf
"""
    key = bytes.fromhex("1eebf4464f7ac7f4200a699db65db753")
    iv = bytes.fromhex("543818ae72d6458c566f01db00c871bf")
    padder = sym_padding.PKCS7(128).padder()
    padded = padder.update(b"db_admin:P@ssw0rd_Stag3!|/var/lib/.bk_cache") + padder.finalize()
    enc = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    aes_ct = enc.update(padded) + enc.finalize()
    blob_p3 = base64.b64encode(bytes(b ^ 0x4F for b in aes_ct)).decode("ascii")

    rc4_key = hashlib.sha256(b"P@ssw0rd_Stag3!").digest()[:16]
    blob_p4 = base64.b64encode(
        _rc4_crypt(b"upload=/var/lib/.bk_cache/finance_backup_q4.tar.gz dest=s3-cdn-sync.example.net/v2/archive/ingest", rc4_key)
    ).decode("ascii")

    # 1. Raw NESTED unified format (exact real-log structure: nested `data`, `hostname` top-level, double-quoted $blob="...")
    raw_nested_events = [
        {"event_id": "EVT-1175", "phase_id": "PHASE-01", "event_type": "authentication", "hostname": "WS-014", "username": "a.sharma", "source_ip": "103.21.44.10", "data": {"log_source": "idp_signin", "session_id": "sess_98f2a"}},
        {"event_id": "EVT-1157", "phase_id": "PHASE-01", "event_type": "dns_query", "hostname": "WS-014", "data": {"resolved_ip": "185.220.101.8", "query_name": "login-verify-portal.example.org"}},
        {"event_id": "EVT-1192", "phase_id": "PHASE-01", "event_type": "authentication", "hostname": "WS-014", "data": {"log_source": "idp_signin", "session_id": "sess_98f2a", "auth_package": "bearer-token", "delta_seconds": 163, "asn": "AS205100"}},
        {"event_id": "EVT-1193", "phase_id": "PHASE-01", "event_type": "api_access", "hostname": "WS-014", "data": {"log_source": "oauth_audit", "action_name": "TokenReplay"}},
        {"event_id": "EVT-1197", "phase_id": "PHASE-01", "event_type": "api_access", "hostname": "WS-014", "data": {"log_source": "oauth_audit", "action_name": "MailboxRuleCreated", "forward_target": "external-archive@maildrop.example.org"}},
        {"event_id": "EVT-2111", "phase_id": "PHASE-02", "event_type": "web_access", "hostname": "WEB-DMZ-01", "data": {"log_source": "edge_http", "uri_path": "/api/health"}},
        {"event_id": "EVT-2118", "phase_id": "PHASE-02", "event_type": "web_access", "hostname": "WEB-DMZ-01", "source_ip": "185.220.101.8", "data": {"uri_path": "/api/upload", "http_status": 200, "uploaded_file": "sync_check.sh"}},
        {"event_id": "EVT-2119", "phase_id": "PHASE-02", "event_type": "file_event", "hostname": "WEB-DMZ-01", "process_name": "nginx", "data": {"file_path": "/var/www/uploads/sync_check.sh"}},
        {"event_id": "EVT-2120", "phase_id": "PHASE-02", "event_type": "process_creation", "hostname": "WEB-DMZ-01", "parent_process_name": "nginx", "process_name": "sh", "data": {"command_line": "/bin/sh -c /var/www/uploads/sync_check.sh"}},
        {"event_id": "EVT-2131", "phase_id": "PHASE-02", "event_type": "network_connection", "hostname": "WEB-DMZ-01", "destination_ip": "10.20.4.10", "data": {"log_source": "zeek_netflow", "target_subnet": "10.20.4.0/24", "destination_port": 22, "conn_state": "SYNACK"}},
        {"event_id": "EVT-2144", "phase_id": "PHASE-02", "event_type": "authentication", "hostname": "SRV-APP-04", "source_ip": "10.20.0.15", "destination_ip": "10.20.4.10", "username": "svc_web", "data": {"log_source": "auth_log", "auth_package": "ssh-publickey"}},
        {"event_id": "EVT-3130", "phase_id": "PHASE-03", "event_type": "process_creation", "hostname": "SRV-APP-04", "message": f'[Log EID 4104] $cfg="/evidence/backup_helper.conf"; $blob="{blob_p3}"', "data": {"event_code": "4104", "artifact_file": "evidence/backup_helper.conf"}},
        {"event_id": "EVT-3132", "phase_id": "PHASE-03", "event_type": "file_event", "hostname": "SRV-APP-04", "process_name": "pwsh", "data": {"action": "create", "file_path": "/var/lib/.bk_cache/stage_env.tmp"}},
        {"event_id": "EVT-3156", "phase_id": "PHASE-03", "event_type": "database_query", "hostname": "DB-SRV-01", "data": {"rows_returned": 84200, "database_name": "finance_db"}},
        {"event_id": "EVT-3159", "phase_id": "PHASE-03", "event_type": "file_event", "hostname": "SRV-APP-04", "process_name": "tar", "data": {"action": "create", "file_path": "/var/lib/.bk_cache/finance_backup_q4.tar.gz"}},
        {"event_id": "EVT-4112", "phase_id": "PHASE-04", "event_type": "process_creation", "hostname": "SRV-APP-04", "process_name": "chmod", "data": {"artifact_file": "evidence/sync_decoder.py"}},
        {"event_id": "EVT-4119", "phase_id": "PHASE-04", "event_type": "dns_query", "hostname": "SRV-APP-04", "data": {"query_type": "A", "query_name": "s3-cdn-sync.example.net", "resolved_ip": "203.0.113.80"}},
        {"event_id": "EVT-4117", "phase_id": "PHASE-04", "event_type": "dns_query", "hostname": "SRV-APP-04", "data": {"query_type": "TXT", "query_name": "305e32f2f8f6bd9aefdb68128c80b035.sync-meta.example.net"}},
        {"event_id": "EVT-4121", "phase_id": "PHASE-04", "event_type": "web_access", "hostname": "SRV-APP-04", "data": {"uri_path": "/v1/heartbeat", "user_agent": f"SyncClient/2.1;blob={blob_p4}"}},
        {"event_id": "EVT-4124", "phase_id": "PHASE-04", "event_type": "process_creation", "hostname": "SRV-APP-04", "process_name": "python3", "data": {"artifact_file": "evidence/sync_decoder.py"}},
        {"event_id": "EVT-5121", "phase_id": "PHASE-05", "event_type": "network_connection", "hostname": "SRV-APP-04", "destination_ip": "203.0.113.80", "data": {"bytes_sent": 524288000}},
        {"event_id": "EVT-5122", "phase_id": "PHASE-05", "event_type": "web_access", "hostname": "SRV-APP-04", "data": {"uri_path": "/v2/archive/ingest"}},
        {"event_id": "EVT-5131", "phase_id": "PHASE-05", "event_type": "process_creation", "hostname": "DB-SRV-01", "data": {"service_state": "stopped", "service_name": "backup-agent.service"}},
        {"event_id": "EVT-5135", "phase_id": "PHASE-05", "event_type": "process_creation", "hostname": "DB-SRV-01", "process_name": "crontab", "data": {"command_line": "crontab -r -u db_backup_svc"}},
        {"event_id": "EVT-5139", "phase_id": "PHASE-05", "event_type": "file_event", "hostname": "DB-SRV-01", "data": {"action": "delete", "file_path": "/var/backups/nightly/db_snapshot_latest.bak"}},
        {"event_id": "EVT-5162", "phase_id": "PHASE-05", "event_type": "api_access", "hostname": "WS-014", "data": {"log_source": "containment", "action_name": "RevokeSession"}},
    ]

    qe = QuestionEvaluator(
        selectors=selectors,
        answers_key=answers_key,
        artifact_texts={"evidence/backup_helper.conf": backup_conf},
    )

    # Pass RAW nested events directly (without pre-flattening!) to prove built-in flattening + double-quote $blob works
    cache: dict[str, str] = {}
    passed = 0
    for ph in answers_key["phases"].values():
        for item in ph["answers"]:
            qid = item["ui_id"]
            derived = qe.resolve_expected_answer(qid, raw_nested_events, cache)
            assert derived == item["answer"], f"{qid}: derived '{derived}' != key '{item['answer']}'"
            res = qe.grade_submission(qid, item["answer"], events=raw_nested_events, resolved_cache=cache)
            assert res["correct"] is True
            passed += 1

    # Also test single-quoted $blob='...' variant on P03-Q004 & P03-Q008
    single_quote_events = [dict(e) for e in raw_nested_events]
    for e in single_quote_events:
        if e["event_id"] == "EVT-3130":
            e["message"] = f"[Log EID 4104] $cfg='/evidence/backup_helper.conf'; $blob='{blob_p3}'"
    assert qe.resolve_expected_answer("P03-Q004", single_quote_events, {}) == "P@ssw0rd_Stag3!"
    assert qe.resolve_expected_answer("P03-Q008", single_quote_events, {}) == "FLAG{db_admin_P@ssw0rd_Stag3!}"

    # Verify numeric type coercion & accepted variant leading slash tolerance
    assert qe.grade_submission("P01-Q004", 163, events=raw_nested_events, resolved_cache=cache)["correct"] is True
    assert qe.grade_submission("P03-Q006", 84200, events=raw_nested_events, resolved_cache=cache)["correct"] is True
    assert qe.grade_submission("P05-Q002", 524288000, events=raw_nested_events, resolved_cache=cache)["correct"] is True
    assert qe.grade_submission("P03-Q002", "/evidence/backup_helper.conf", events=raw_nested_events, resolved_cache=cache)["correct"] is True
    assert qe.grade_submission("P04-Q001", "/evidence/sync_decoder.py", events=raw_nested_events, resolved_cache=cache)["correct"] is True

    # Zero-disk-write regression test (no temp dirs -> safe under WinError 5 / read-only sandboxes):
    class _VirtualPath:
        def __init__(self, tree: dict[str, str], rel: str = "") -> None:
            self._tree = tree
            self._rel = rel.strip("/")

        @property
        def name(self) -> str:
            return self._rel.rsplit("/", 1)[-1] if self._rel else "phases"

        @property
        def suffix(self) -> str:
            n = self.name
            return ("." + n.rsplit(".", 1)[1]) if "." in n else ""

        @property
        def parts(self) -> tuple[str, ...]:
            return tuple(p for p in self._rel.split("/") if p)

        def __truediv__(self, other: str) -> "_VirtualPath":
            joined = f"{self._rel}/{other}".strip("/") if self._rel else other.strip("/")
            return _VirtualPath(self._tree, joined)

        def is_file(self) -> bool:
            return self._rel in self._tree

        def is_dir(self) -> bool:
            if self._rel == "":
                return True
            prefix = self._rel + "/"
            return any(k.startswith(prefix) for k in self._tree)

        def exists(self) -> bool:
            return self.is_file() or self.is_dir()

        def read_text(self, encoding: str = "utf-8") -> str:
            return self._tree[self._rel]

        def iterdir(self) -> list["_VirtualPath"]:
            prefix = (self._rel + "/") if self._rel else ""
            children: set[str] = set()
            for k in self._tree:
                if k.startswith(prefix):
                    rest = k[len(prefix):]
                    if rest:
                        children.add(rest.split("/", 1)[0])
            return [_VirtualPath(self._tree, f"{prefix}{c}") for c in sorted(children)]

        def glob(self, pattern: str) -> list["_VirtualPath"]:
            import fnmatch
            return [ch for ch in self.iterdir() if ch.is_file() and fnmatch.fnmatch(ch.name, pattern)]

        def rglob(self, pattern: str) -> list["_VirtualPath"]:
            import fnmatch
            prefix = (self._rel + "/") if self._rel else ""
            out = []
            for k in sorted(self._tree):
                if k.startswith(prefix):
                    vp = _VirtualPath(self._tree, k)
                    if fnmatch.fnmatch(vp.name, pattern):
                        out.append(vp)
            return out

        def __lt__(self, other: "_VirtualPath") -> bool:
            return self._rel < other._rel

    vtree: dict[str, str] = {}
    for pid in ("PHASE-01", "PHASE-02", "PHASE-03", "PHASE-04", "PHASE-05"):
        p_evts = [e for e in raw_nested_events if e["phase_id"] == pid]
        payload = json.dumps({"phase_id": pid, "events": p_evts})
        vtree[f"{pid}/01-SUBPHASE.json"] = payload
        vtree[f"SOC-IDS-001-{pid}.json"] = payload
    loaded = load_events(_VirtualPath(vtree))  # type: ignore[arg-type]
    assert len(loaded) == len(raw_nested_events), f"Expected {len(raw_nested_events)} unique events, got {len(loaded)}"
    dup_cache: dict[str, str] = {}
    assert qe.resolve_expected_answer("P01-Q001", raw_nested_events + raw_nested_events, dup_cache) == "WS-014"

    print(f"[PASS] All {passed}/40 questions passed on RAW nested unified events with double-quoted $blob=\"...\"!")
    print("[PASS] Duplicate phases/ directory (subphases + consolidated files) deduplicated cleanly (no 2x matches).")
    print("[PASS] Single-quoted $blob='...', numeric coercion, and leading-slash variants verified.")
    print("ALL 40-QUESTION EVALUATOR SELF-TESTS PASSED.")


def main() -> None:
    parser = argparse.ArgumentParser(description="SOC Arena 40-Question Evaluator (v2.6)")
    parser.add_argument("--logs", type=Path, default=None, help="Path to raw unified SOC-IDS-001.json, flat JSON, JSONL, or phases dir.")
    parser.add_argument("--selectors", type=Path, default=None, help="Path to evidence_selectors.json.")
    parser.add_argument("--answers", type=Path, default=None, help="Path to answers_key.json.")
    parser.add_argument("--evidence-root", type=Path, default=None, help="Directory containing evidence/backup_helper.conf.")
    args = parser.parse_args()

    if args.logs is None:
        run_self_test()
        return

    here = Path(__file__).resolve().parent
    sel_path = args.selectors or _discover_default_file([
        Path("evidence_selectors_8per_phase.json"),
        Path("evidence_selectors.json"),
        here / "evidence_selectors.json",
        here.parent / "master_json" / "evidence_selectors.json",
    ])
    ans_path = args.answers or _discover_default_file([
        Path("answers_key_8per_phase.json"),
        Path("answers_key.json"),
        here / "answers_key.json",
        here.parent / "master_json" / "answers_key.json",
    ])

    rc = validate_against_logs(args.logs, sel_path, ans_path, evidence_root=args.evidence_root)
    raise SystemExit(rc)


if __name__ == "__main__":
    main()
