"""Merge Nagasai (questions) + Pratiksha (logs) packages into runnable scenario dirs.

Run from anywhere:
  python Backend/backend/scripts/integrate_team_packages.py
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]  # soc-platform
NAGASAI = ROOT / "SOC-ARENA-feature-nagasai-scenario"
PRATHIKSHA = ROOT / "SOC-ARENA-feature-prathiksha-simulation" / "simulation"
BACKEND = ROOT / "Backend" / "backend"
STORY_OUT = BACKEND / "scenarios"
SIM_SCENARIOS = PRATHIKSHA / "scenarios"
SIM_OUTPUT = PRATHIKSHA / "output"
BACKEND_OUTPUT = BACKEND / "output"
ATTACKER = BACKEND / "attacker" / "scenarios"
# Generator labels that reveal whether a packet is attack traffic.
ANSWER_LEAK_KEYS = ("traffic_class",)


def _read_json(path: Path):
    with path.open("r", encoding="utf-8-sig") as handle:
        return json.load(handle)


def _write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def _copy_tree_files(src: Path, dst: Path, names: list[str]) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for name in names:
        source = src / name
        if source.is_file():
            shutil.copy2(source, dst / name)


def _normalize_prompt(item: dict) -> str:
    prompt = str(item.get("prompt") or "").strip()
    if not prompt or prompt == "<conceptual_placeholder>":
        return str(item.get("description") or item.get("question_id") or "Question")
    return prompt


def _load_phase_pack_questions(phase_num: int) -> tuple[list[dict], dict]:
    """Load questions/hints embedded in Pratiksha phase pack JSON."""
    path = (
        SIM_SCENARIOS
        / "SOC-IDS-001"
        / "phases"
        / f"SOC-IDS-001-PHASE-{phase_num:02d}.json"
    )
    if not path.is_file():
        return [], {}
    payload = _read_json(path)
    if not isinstance(payload, dict):
        return [], {}
    questions = payload.get("questions") if isinstance(payload.get("questions"), list) else []
    hints = payload.get("hints") if isinstance(payload.get("hints"), dict) else {}
    return questions, hints


def build_ids_questions_and_hints() -> tuple[list[dict], dict]:
    questions: list[dict] = []
    hints: dict[str, list[str]] = {}
    order = 1

    phase_sources = [
        (
            1,
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phase-01-validated"
            / "PHASE-01-questions.json",
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phase-01-validated"
            / "PHASE-01-hints.json",
        ),
        (
            2,
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phase-02-validated"
            / "PHASE-02-questions.json",
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phase-02-validated"
            / "PHASE-02-hints.json",
        ),
        (
            3,
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phases-03-to-05-separated"
            / "PHASE-03-questions.json",
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phases-03-to-05-separated"
            / "PHASE-03-hints.json",
        ),
        (
            4,
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phases-03-to-05-separated"
            / "PHASE-04-questions.json",
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phases-03-to-05-separated"
            / "PHASE-04-hints.json",
        ),
        (
            5,
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phases-03-to-05-separated"
            / "PHASE-05-questions.json",
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phases-03-to-05-separated"
            / "PHASE-05-hints.json",
        ),
    ]

    # Prefer Pratiksha flat questions when a Nagasai phase file is missing.
    for index, (phase_num, q_path, h_path) in enumerate(list(phase_sources)):
        if q_path is not None and Path(q_path).is_file():
            continue
        if phase_num == 2 and (SIM_SCENARIOS / "SOC-IDS-001" / "questions.json").is_file():
            phase_sources[index] = (
                2,
                SIM_SCENARIOS / "SOC-IDS-001" / "questions.json",
                SIM_SCENARIOS / "SOC-IDS-001" / "hints.json",
            )
        else:
            # Fall back to embedded questions inside Pratiksha phase packs.
            phase_sources[index] = (phase_num, None, None)

    for phase_num, q_path, h_path in phase_sources:
        phase_id = f"PHASE-{phase_num:02d}"
        raw_questions: list = []
        raw_hints: dict = {}

        if q_path is not None and Path(q_path).is_file():
            loaded = _read_json(Path(q_path))
            raw_questions = loaded if isinstance(loaded, list) else []
            if h_path is not None and Path(h_path).is_file():
                loaded_hints = _read_json(Path(h_path))
                raw_hints = loaded_hints if isinstance(loaded_hints, dict) else {}
        else:
            raw_questions, raw_hints = _load_phase_pack_questions(phase_num)

        if not raw_questions:
            print(f"[skip] no questions for {phase_id}")
            continue

        for index, item in enumerate(raw_questions, start=1):
            if not isinstance(item, dict):
                continue
            original_id = str(item.get("question_id") or f"Q{index:03d}")
            question_id = f"P{phase_num:02d}-{original_id}"
            questions.append(
                {
                    "question_id": question_id,
                    "phase_id": phase_id,
                    "prompt": _normalize_prompt(item),
                    "description": item.get("description")
                    or item.get("prompt")
                    or question_id,
                    "answer_type": item.get("answer_type", "string"),
                    "difficulty": item.get("difficulty", "Medium"),
                    "points": {1: 2, 2: 3, 3: 4, 4: 5, 5: 10}.get(
                        index, int(item.get("points", 10))
                    ),
                    "order": order,
                }
            )
            order += 1
            if isinstance(raw_hints, dict):
                hint_list = raw_hints.get(original_id) or raw_hints.get(question_id)
                if isinstance(hint_list, list):
                    hints[question_id] = [
                        text for text in hint_list if isinstance(text, str)
                    ]

    return questions, hints


# Pratiksha Analyst Console kill-chain subphases (progression bar order).
# Initial Access first, then Recon → Execution → Exfiltration.
SUBPHASE_TITLES = {
    "INITIAL_ACCESS": "Initial Access",
    "RECON": "Reconnaissance",
    "EXECUTION": "Execution",
    "EXFILTRATION": "Exfiltration",
}
SUBPHASE_ORDER = ("INITIAL_ACCESS", "RECON", "EXECUTION", "EXFILTRATION")


def _load_subphase_manifest() -> dict:
    for path in (
        SIM_SCENARIOS / "SOC-IDS-001" / "subphases_manifest.json",
        SIM_OUTPUT / "SOC-IDS-001" / "subphases_manifest.json",
    ):
        if path.is_file():
            payload = _read_json(path)
            if isinstance(payload, dict):
                return payload
    return {}


def _subphase_from_filename(name: str) -> tuple[str | None, str | None]:
    upper = name.upper()
    for key, title in SUBPHASE_TITLES.items():
        if key in upper:
            return key, title
    return None, None


def build_ids_events() -> tuple[list[dict], dict, list]:
    """Combine Pratiksha phase + subphase logs into events.jsonl + replay plan."""
    events: list[dict] = []
    sequence = 1
    seen_ids: set[str] = set()
    manifest = _load_subphase_manifest()
    event_index = (
        manifest.get("event_index")
        if isinstance(manifest.get("event_index"), dict)
        else {}
    )

    def _append_stream_event(
        item: dict,
        *,
        default_phase: str | None = None,
        default_subphase: str | None = None,
        default_subphase_title: str | None = None,
    ) -> None:
        nonlocal sequence
        event = dict(item)
        phase_id = str(event.get("phase_id") or default_phase or "PHASE-01").upper()
        event["phase_id"] = phase_id

        raw_event_id = str(event.get("event_id") or "").strip()
        # Strip prior PHASE-xx- prefix if re-integrating.
        bare_event_id = raw_event_id
        if bare_event_id.startswith("PHASE-") and "-" in bare_event_id[6:]:
            bare_event_id = bare_event_id.split("-", 2)[-1]

        meta = event_index.get(bare_event_id) if bare_event_id else None
        if isinstance(meta, dict):
            event["subphase_id"] = str(
                meta.get("subphase_id")
                or event.get("subphase_id")
                or default_subphase
                or ""
            ).upper() or None
            event["subphase_title"] = (
                meta.get("subphase_title")
                or event.get("subphase_title")
                or default_subphase_title
                or SUBPHASE_TITLES.get(event.get("subphase_id") or "", None)
            )
            if meta.get("phase_id"):
                event["phase_id"] = str(meta["phase_id"]).upper()
                phase_id = event["phase_id"]
        else:
            sub_id = str(
                event.get("subphase_id") or default_subphase or ""
            ).upper() or None
            event["subphase_id"] = sub_id
            event["subphase_title"] = (
                event.get("subphase_title")
                or default_subphase_title
                or SUBPHASE_TITLES.get(sub_id or "", None)
            )

        stable_id = str(
            event.get("id")
            or f"SOC-IDS-001-{phase_id}-{bare_event_id or sequence:04d}"
        )
        if stable_id in seen_ids:
            return

        unique_event_id = (
            f"{phase_id}-{bare_event_id}"
            if bare_event_id
            else f"{phase_id}-EVT-{sequence:04d}"
        )
        event["id"] = stable_id
        event["event_id"] = unique_event_id
        event["raw_event_id"] = bare_event_id or unique_event_id
        event.setdefault("scenario_id", "SOC-IDS-001")
        event.setdefault("sequence", sequence)
        # Keep subphase on nested data for evaluators / FE sanitize paths.
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        data = {key: value for key, value in data.items() if key not in ANSWER_LEAK_KEYS}
        for key in ANSWER_LEAK_KEYS:
            event.pop(key, None)
        if event.get("subphase_id"):
            data.setdefault("subphase_id", event["subphase_id"])
            data.setdefault("subphase_title", event.get("subphase_title"))
        event["data"] = data
        events.append(event)
        seen_ids.add(stable_id)
        sequence += 1

    phases_dir = SIM_SCENARIOS / "SOC-IDS-001" / "phases"
    covered_phases: set[str] = set()

    # 1) Prefer Pratiksha subphase packs (RECON / INITIAL_ACCESS / EXECUTION / EXFIL).
    if phases_dir.is_dir():
        for phase_dir in sorted(phases_dir.glob("PHASE-*")):
            if not phase_dir.is_dir():
                continue
            phase_id = phase_dir.name.upper()
            for path in sorted(phase_dir.glob("*.json")):
                payload = _read_json(path)
                if not isinstance(payload, dict):
                    continue
                items = payload.get("events")
                if not isinstance(items, list) or not items:
                    continue
                sub_id = str(
                    payload.get("subphase_id")
                    or _subphase_from_filename(path.stem)[0]
                    or ""
                ).upper() or None
                sub_title = (
                    payload.get("subphase_title")
                    or SUBPHASE_TITLES.get(sub_id or "", None)
                    or _subphase_from_filename(path.stem)[1]
                )
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    message = str(item.get("message") or "")
                    if message.strip() in {"", "<conceptual_placeholder>"}:
                        continue
                    _append_stream_event(
                        item,
                        default_phase=str(payload.get("phase_id") or phase_id),
                        default_subphase=sub_id,
                        default_subphase_title=sub_title,
                    )
                covered_phases.add(phase_id)

    # 2) Fall back to flat phase packs for any missing parent phase.
    phase_paths: list[Path] = []
    if phases_dir.is_dir():
        for path in sorted(phases_dir.glob("SOC-IDS-001-PHASE-*.json")):
            payload = _read_json(path)
            phase_id = (
                str(payload.get("phase_id")).upper()
                if isinstance(payload, dict) and payload.get("phase_id")
                else None
            )
            if phase_id and phase_id not in covered_phases:
                phase_paths.append(path)
                covered_phases.add(phase_id)
    output_fallbacks = [
        (SIM_OUTPUT / "SOC-IDS-001" / "phase-02.json", "PHASE-02"),
        (SIM_OUTPUT / "SOC-IDS-001" / "SOC-IDS-001-PHASE-03.json", "PHASE-03"),
        (SIM_OUTPUT / "SOC-IDS-001" / "SOC-IDS-001-PHASE-04.json", "PHASE-04"),
        (SIM_OUTPUT / "SOC-IDS-001" / "SOC-IDS-001-PHASE-05.json", "PHASE-05"),
    ]
    for path, phase_id in output_fallbacks:
        if phase_id not in covered_phases and path.is_file():
            phase_paths.append(path)

    for path in phase_paths:
        if not path.is_file():
            continue
        payload = _read_json(path)
        items = payload.get("events") if isinstance(payload, dict) else None
        if not isinstance(items, list):
            continue
        default_phase = (
            str(payload.get("phase_id"))
            if isinstance(payload, dict) and payload.get("phase_id")
            else None
        )
        for item in items:
            if not isinstance(item, dict):
                continue
            message = str(item.get("message") or "")
            if message.strip() in {"", "<conceptual_placeholder>"}:
                continue
            _append_stream_event(item, default_phase=default_phase)

    # 3) jsonl only if nothing else produced events.
    if not events:
        for path in (
            SIM_OUTPUT / "SOC-IDS-001" / "events.jsonl",
            SIM_OUTPUT / "SOC-IDS-001" / "phase-02-events.jsonl",
        ):
            if not path.is_file():
                continue
            with path.open("r", encoding="utf-8-sig") as handle:
                for line in handle:
                    if not line.strip():
                        continue
                    _append_stream_event(json.loads(line))

    def _phase_rank(phase_id: object) -> int:
        text = str(phase_id or "")
        digits = "".join(ch for ch in text if ch.isdigit())
        return int(digits[-2:] if len(digits) > 2 else digits) if digits else 99

    def _subphase_rank(subphase_id: object) -> int:
        key = str(subphase_id or "").upper()
        try:
            return SUBPHASE_ORDER.index(key)
        except ValueError:
            return 99

    ranked: list[tuple[int, str, int, int, dict]] = []
    for index, event in enumerate(events):
        stamp = str(event.get("timestamp") or "")
        ranked.append(
            (
                _phase_rank(event.get("phase_id")),
                stamp,
                _subphase_rank(event.get("subphase_id")),
                index,
                event,
            )
        )
    # Kill-chain order within each phase (IA → Recon → Exec → Exfil), then time.
    ranked.sort(key=lambda row: (row[0], row[2], row[1], row[3]))
    events = [row[4] for row in ranked]
    for index, event in enumerate(events, start=1):
        event["sequence"] = index

    total = max(1, len(events) - 1)
    phase_events = []
    for index, event in enumerate(events):
        phase_events.append(
            {
                "offset": round(index / total, 6) if total else 0.0,
                "event_type": event.get("event_type"),
                "severity": event.get("severity") or "low",
                "message": event.get("message"),
                "username": event.get("username"),
                "event_id": event.get("event_id")
                or event.get("id")
                or f"EVT-{index + 1:04d}",
                "phase_id": event.get("phase_id"),
                "subphase_id": event.get("subphase_id"),
                "subphase_title": event.get("subphase_title"),
                "process_name": event.get("process_name"),
                "parent_process_name": event.get("parent_process_name"),
                "parent_process_id": event.get("parent_process_id"),
                "source_ip": event.get("source_ip"),
                "destination_ip": event.get("destination_ip"),
                "data": event.get("data") or {},
            }
        )

    phase = {
        "scenario_id": "SOC-IDS-001",
        "phase_id": "PHASE-01",
        "phase_name": "SOC-IDS-001 Integrated Kill Chain",
        "description": (
            "Merged Pratiksha phase + subphase logs (RECON / INITIAL_ACCESS / "
            "EXECUTION / EXFILTRATION) for arena replay."
        ),
        "subphases": list(SUBPHASE_ORDER),
        "events": phase_events,
    }
    evaluator = []
    for event in events:
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        row = {
            "event_id": event.get("event_id") or event.get("id"),
            "phase_id": event.get("phase_id"),
            "subphase_id": event.get("subphase_id"),
            "subphase_title": event.get("subphase_title"),
            "event_type": event.get("event_type"),
            "message": event.get("message"),
            "hostname": event.get("hostname"),
            "host": event.get("hostname") or data.get("host"),
            "username": event.get("username") or data.get("username"),
            "process_name": event.get("process_name") or data.get("process_name"),
            "parent_process_name": event.get("parent_process_name")
            or data.get("parent_process_name"),
            "source_ip": event.get("source_ip") or data.get("source_ip"),
            "destination_ip": event.get("destination_ip")
            or data.get("destination_ip"),
            "destination_port": event.get("destination_port")
            if event.get("destination_port") is not None
            else data.get("destination_port"),
            "command_line": data.get("command_line"),
            "file_path": data.get("file_path"),
            "query_text": data.get("query_text") or event.get("message"),
            "auth_package": data.get("auth_package"),
            "action": data.get("action"),
            "data": data,
        }
        evaluator.append(row)
    return events, phase, evaluator


def sync_standard_scenarios() -> None:
    """Copy Nagasai story files + Pratiksha config/output for all scenarios."""
    for scenario_id in ("SOC-TEST-001", "SOC-AI-001", "SOC-WEB-001", "SOC-IDS-001"):
        naga_dir = NAGASAI / "scenarios" / scenario_id
        prat_dir = SIM_SCENARIOS / scenario_id
        story_dst = STORY_OUT / scenario_id
        story_dst.mkdir(parents=True, exist_ok=True)

        # Prefer Nagasai authored story files when present.
        source = naga_dir if naga_dir.is_dir() else prat_dir
        _copy_tree_files(
            source,
            story_dst,
            [
                "scenario.json",
                "questions.json",
                "hints.json",
                "evidence_selectors.json",
                "scenario_config.json",
            ],
        )
        if prat_dir.is_dir():
            _copy_tree_files(
                prat_dir,
                story_dst,
                ["scenario_config.json", "evidence_selectors.json"],
            )

        # Preserve Nagasai authored trees under sources/ for auditability.
        if naga_dir.is_dir():
            dest_src = story_dst / "sources" / "nagasai"
            if dest_src.exists():
                shutil.rmtree(dest_src)
            shutil.copytree(naga_dir, dest_src)

        # Preserve Pratiksha phase packs under sources/pratiksha.
        if prat_dir.is_dir():
            dest_prat = story_dst / "sources" / "pratiksha"
            dest_prat.mkdir(parents=True, exist_ok=True)
            for name in (
                "scenario.json",
                "scenario_config.json",
                "evidence_selectors.json",
                "SOC-IDS-001.json",
                "SOC-IDS-001-v2.json",
                "subphases_manifest.json",
                "README.md",
            ):
                src = prat_dir / name
                if src.is_file():
                    shutil.copy2(src, dest_prat / name)
            for folder in ("phases", "evidence"):
                src_tree = prat_dir / folder
                if src_tree.is_dir():
                    dest_tree = dest_prat / folder
                    if dest_tree.exists():
                        shutil.rmtree(dest_tree)
                    shutil.copytree(src_tree, dest_tree)

        # Copy existing outputs into backend/output for fast start.
        out_src = SIM_OUTPUT / scenario_id
        out_dst = BACKEND_OUTPUT / scenario_id
        if out_src.is_dir():
            out_dst.mkdir(parents=True, exist_ok=True)
            for path in out_src.iterdir():
                if path.is_file():
                    shutil.copy2(path, out_dst / path.name)

        print(f"[ok] synced {scenario_id} from team folders -> backend/scenarios")


def integrate_soc_ids() -> None:
    questions, hints = build_ids_questions_and_hints()
    events, phase, evaluator = build_ids_events()

    story_dir = STORY_OUT / "SOC-IDS-001"
    sim_dir = SIM_SCENARIOS / "SOC-IDS-001"
    backend_out = BACKEND_OUTPUT / "SOC-IDS-001"
    attacker_dir = ATTACKER / "SOC-IDS-001"

    # Scenario metadata: Nagasai master is the storyline source of truth.
    scenario = {
        "scenario_id": "SOC-IDS-001",
        "title": "Hybrid Attack Chains (v2.0): Phishing-to-Disruption",
        "description": (
            "5-phase hybrid SOC challenge storyline: (1) Phishing-to-Session Hijack, "
            "(2) Exposed Service-to-Lateral Pivot, (3) Secret Staging-to-Encoded Payload "
            "with /evidence/backup_helper.conf, (4) Command Tunnel-to-Encrypted Artifact "
            "with /evidence/sync_decoder.py keyed from Attack 3, and (5) Data Exfiltration-"
            "to-Service Disruption with backup-agent disruption and RevokeSession containment. "
            "Questions authored by Nagasai; SIEM logs by Pratiksha."
        ),
        "difficulty": "Medium",
        "category": "IDS & Network Intrusion",
        "version": "2.0",
        "template_type": "ids_compromise_investigation",
        "execution_mode": "STRICT_SEQUENTIAL_KILL_CHAIN",
        "story_source": "SOC-ARENA-feature-nagasai-scenario",
        "log_source": "SOC-ARENA-feature-prathiksha-simulation",
    }
    master = NAGASAI / "scenarios" / "SOC-IDS-001" / "SOC-IDS-001.json"
    if master.is_file():
        raw = _read_json(master)
        if isinstance(raw, dict):
            for key in (
                "title",
                "category",
                "execution_mode",
                "difficulty_profile",
                "attacker_profile",
                "initial_state",
            ):
                if raw.get(key) is not None:
                    scenario[key] = raw[key]
            # Keep both keys so phase intelligence + ops UI read Nagasai stages.
            scenario["raw_phases"] = raw.get("phases") or []
            scenario["phases"] = raw.get("phases") or []

    if (sim_dir / "scenario.json").is_file():
        prat_scenario = _read_json(sim_dir / "scenario.json")
        # Only take Pratiksha description when Nagasai did not ship one.
        if (
            isinstance(prat_scenario, dict)
            and prat_scenario.get("description")
            and "Questions authored by Nagasai" in scenario["description"]
        ):
            scenario["description"] = prat_scenario["description"]

    # Evidence selectors for all five v2.0 Hybrid Attack Chain phases.
    selectors: list[dict] = [
        {
            "question_id": "P01-Q001",
            "evidence_selector": {
                "event_id": "EVT-1175",
                "event_type": "authentication",
                "host": "WS-014",
                "process_name": "idp-sso",
            },
            "answer_fields": ["username"],
            "answer_type": "string",
        },
        {
            "question_id": "P01-Q002",
            "evidence_selector": {
                "event_id": "EVT-1157",
                "event_type": "dns_query",
                "host": "WS-014",
                "process_name": "chrome.exe",
            },
            "answer_fields": ["query_name"],
            "answer_type": "string",
        },
        {
            "question_id": "P01-Q003",
            "evidence_selector": {
                "event_id": "EVT-1192",
                "event_type": "authentication",
                "host": "WS-014",
                "process_name": "idp-sso",
            },
            "answer_fields": ["source_ip"],
            "answer_type": "string",
        },
        {
            "question_id": "P01-Q004",
            "evidence_selector": {
                "event_id": "EVT-1193",
                "event_type": "api_access",
                "host": "WS-014",
                "process_name": "idp-oauth",
            },
            "answer_fields": ["action_name"],
            "answer_type": "string",
        },
        {
            "question_id": "P01-Q005",
            "evidence_selector": {
                "event_id": "EVT-1197",
                "event_type": "api_access",
                "host": "WS-014",
                "process_name": "idp-oauth",
            },
            "answer_fields": ["forward_target"],
            "answer_type": "string",
        },
        {
            "question_id": "P02-Q001",
            "evidence_selector": {
                "event_id": "EVT-2118",
                "event_type": "web_access",
                "host": "WEB-DMZ-01",
                "process_name": "nginx",
            },
            "answer_fields": ["host"],
            "answer_type": "string",
        },
        {
            "question_id": "P02-Q002",
            "evidence_selector": {
                "event_id": "EVT-2118",
                "event_type": "web_access",
                "host": "WEB-DMZ-01",
                "process_name": "nginx",
            },
            "answer_fields": ["uploaded_file"],
            "answer_type": "string",
        },
        {
            "question_id": "P02-Q003",
            "evidence_selector": {
                "event_id": "EVT-2120",
                "event_type": "process_creation",
                "host": "WEB-DMZ-01",
                "process_name": "sh",
            },
            "answer_fields": ["command_line"],
            "answer_type": "string",
        },
        {
            "question_id": "P02-Q004",
            "evidence_selector": {
                "event_id": "EVT-2131",
                "event_type": "network_connection",
                "host": "WEB-DMZ-01",
                "process_name": "sh",
            },
            "answer_fields": ["target_subnet"],
            "answer_type": "string",
        },
        {
            "question_id": "P02-Q005",
            "evidence_selector": {
                "event_id": "EVT-2144",
                "event_type": "authentication",
                "host": "SRV-APP-04",
                "process_name": "sshd",
            },
            "answer_fields": ["destination_ip"],
            "answer_type": "string",
        },
        {
            "question_id": "P03-Q001",
            "evidence_selector": {
                "event_id": "EVT-3130",
                "event_type": "process_creation",
                "host": "SRV-APP-04",
                "process_name": "pwsh",
            },
            "answer_fields": ["host"],
            "answer_type": "string",
        },
        {
            "question_id": "P03-Q002",
            "evidence_selector": {
                "event_id": "EVT-3130",
                "event_type": "process_creation",
                "host": "SRV-APP-04",
                "process_name": "pwsh",
            },
            "answer_fields": ["cipher_hint"],
            "answer_type": "string",
        },
        {
            "question_id": "P03-Q003",
            "evidence_selector": {
                "event_id": "EVT-3127",
                "event_type": "process_creation",
                "host": "SRV-APP-04",
                "process_name": "ls",
            },
            "answer_fields": ["command_line"],
            "answer_type": "string",
        },
        {
            "question_id": "P03-Q004",
            "evidence_selector": {
                "event_id": "EVT-3147",
                "event_type": "authentication",
                "host": "DB-SRV-01",
                "process_name": "postgres",
            },
            "answer_fields": ["username"],
            "answer_type": "string",
        },
        {
            "question_id": "P03-Q005",
            "evidence_selector": {
                "event_id": "EVT-3159",
                "event_type": "file_event",
                "host": "SRV-APP-04",
                "process_name": "tar",
            },
            "answer_fields": ["file_path"],
            "answer_type": "string",
        },
        {
            "question_id": "P04-Q001",
            "evidence_selector": {
                "event_id": "EVT-4112",
                "event_type": "process_creation",
                "host": "SRV-APP-04",
                "process_name": "chmod",
            },
            "answer_fields": ["command_line"],
            "answer_type": "string",
        },
        {
            "question_id": "P04-Q002",
            "evidence_selector": {
                "event_id": "EVT-4119",
                "event_type": "dns_query",
                "host": "SRV-APP-04",
                "process_name": "python3",
            },
            "answer_fields": ["resolved_ip"],
            "answer_type": "string",
        },
        {
            "question_id": "P04-Q003",
            "evidence_selector": {
                "event_id": "EVT-4117",
                "event_type": "dns_query",
                "host": "SRV-APP-04",
                "process_name": "python3",
            },
            "answer_fields": ["query_name"],
            "answer_type": "string",
        },
        {
            "question_id": "P04-Q004",
            "evidence_selector": {
                "event_id": "EVT-4121",
                "event_type": "web_access",
                "host": "SRV-APP-04",
                "process_name": "python3",
            },
            "answer_fields": ["uri_path"],
            "answer_type": "string",
        },
        {
            "question_id": "P04-Q005",
            "evidence_selector": {
                "event_id": "EVT-4124",
                "event_type": "process_creation",
                "host": "SRV-APP-04",
                "process_name": "python3",
            },
            "answer_fields": ["decoded_destination"],
            "answer_type": "string",
        },
        {
            "question_id": "P05-Q001",
            "evidence_selector": {
                "event_id": "EVT-5121",
                "event_type": "network_connection",
                "host": "SRV-APP-04",
                "process_name": "curl",
            },
            "answer_fields": ["destination_ip"],
            "answer_type": "string",
        },
        {
            "question_id": "P05-Q002",
            "evidence_selector": {
                "event_id": "EVT-5122",
                "event_type": "web_access",
                "host": "SRV-APP-04",
                "process_name": "curl",
            },
            "answer_fields": ["uri_path"],
            "answer_type": "string",
        },
        {
            "question_id": "P05-Q003",
            "evidence_selector": {
                "event_id": "EVT-5131",
                "event_type": "process_creation",
                "host": "DB-SRV-01",
                "process_name": "systemctl",
            },
            "answer_fields": ["service_name"],
            "answer_type": "string",
        },
        {
            "question_id": "P05-Q004",
            "evidence_selector": {
                "event_id": "EVT-5135",
                "event_type": "process_creation",
                "host": "DB-SRV-01",
                "process_name": "crontab",
            },
            "answer_fields": ["command_line"],
            "answer_type": "string",
        },
        {
            "question_id": "P05-Q005",
            "evidence_selector": {
                "event_id": "EVT-5162",
                "event_type": "api_access",
                "host": "WS-014",
                "process_name": "idp-sso",
            },
            "answer_fields": ["action_name"],
            "answer_type": "string",
        },
    ]
    # Prefer Nagasai answers.json expected fields when present (single-string grading).
    naga_answers = (
        NAGASAI / "scenarios" / "SOC-IDS-001" / "answers.json"
    )
    if naga_answers.is_file():
        raw_answers = _read_json(naga_answers)
        by_id = {
            entry["question_id"]: entry
            for entry in selectors
            if isinstance(entry, dict) and entry.get("question_id")
        }
        question_answers = (
            raw_answers.get("questions")
            if isinstance(raw_answers, dict)
            else None
        )
        if isinstance(question_answers, list):
            for item in question_answers:
                if not isinstance(item, dict):
                    continue
                qid = str(item.get("question_id") or "")
                field = str(item.get("answer_field") or "").strip()
                if qid in by_id and field:
                    by_id[qid]["answer_fields"] = [field]
                    by_id[qid]["answer_type"] = "string"
                    if item.get("expected_answer") is not None:
                        by_id[qid]["expected_answer"] = item["expected_answer"]
            selectors = list(by_id.values())

    # Prefer existing Pratiksha selectors for overlapping P02 IDs when present,
    # but keep single-field answer_fields for string questions.
    selector_path = sim_dir / "evidence_selectors.json"
    if selector_path.is_file():
        raw_selectors = _read_json(selector_path)
        by_id = {
            entry["question_id"]: entry
            for entry in selectors
            if isinstance(entry, dict) and entry.get("question_id")
        }
        if isinstance(raw_selectors, list):
            for entry in raw_selectors:
                if not isinstance(entry, dict):
                    continue
                qid = str(entry.get("question_id") or "")
                mapped = dict(entry)
                if qid.startswith("Q") and not qid.startswith("P"):
                    mapped["question_id"] = f"P02-{qid}"
                    qid = mapped["question_id"]
                if qid and qid not in by_id:
                    fields = mapped.get("answer_fields")
                    if isinstance(fields, list) and len(fields) > 1:
                        mapped["answer_fields"] = [fields[0]]
                        mapped["answer_type"] = "string"
                    by_id[qid] = mapped
        selectors = list(by_id.values())

    config_src = sim_dir / "scenario_config.json"
    answers_src = NAGASAI / "scenarios" / "SOC-IDS-001" / "answers.json"
    # Preserve authoritative v2.3 40-question SOC-IDS-001 package if already present
    # so deployment builds (Render / Docker) never overwrite 40Q files back to legacy 25Q.
    preserve_v23 = False
    existing_q_path = story_dir / "questions.json"
    existing_a_path = story_dir / "answers.json"
    if existing_q_path.is_file() and existing_a_path.is_file():
        try:
            existing_q = _read_json(existing_q_path)
            existing_a_raw = _read_json(existing_a_path)
            existing_a = (
                existing_a_raw.get("questions")
                if isinstance(existing_a_raw, dict)
                else existing_a_raw
            )
            if (
                isinstance(existing_q, list)
                and len(existing_q) >= 40
                and isinstance(existing_a, list)
                and len(existing_a) >= 40
            ):
                preserve_v23 = True
        except Exception:
            preserve_v23 = False

    # Team folders are read-only inputs; only Backend/backend is written.
    if preserve_v23:
        print(
            "[preserve] Keeping existing v2.3 40-question SOC-IDS-001 "
            "questions.json, answers.json, hints.json, and scenario.json"
        )
    else:
        _write_json(story_dir / "scenario.json", scenario)
        _write_json(story_dir / "questions.json", questions)
        _write_json(story_dir / "hints.json", hints)
        if selectors:
            _write_json(story_dir / "evidence_selectors.json", selectors)
        if answers_src.is_file():
            shutil.copy2(answers_src, story_dir / "answers.json")
    if config_src.is_file():
        shutil.copy2(config_src, story_dir / "scenario_config.json")

    # If a tracked Phase 1 make-up override exists (sources/phase1-makeup/phase-01-events.json),
    # swap it in for PHASE-01 so deploy builds (Render/Docker) always serve the exact same
    # Phase 1 logs as local and Supabase.
    makeup_p1_path = story_dir / "sources" / "phase1-makeup" / "phase-01-events.json"
    if makeup_p1_path.is_file():
        makeup_doc = _read_json(makeup_p1_path)
        makeup_events = (
            makeup_doc.get("events")
            if isinstance(makeup_doc, dict)
            else makeup_doc
        )
        if isinstance(makeup_events, list) and len(makeup_events) >= 100:
            non_p1 = [
                ev
                for ev in events
                if str(ev.get("phase_id") or "").upper() != "PHASE-01"
            ]
            events = list(makeup_events) + non_p1
            for seq, ev in enumerate(events, start=1):
                ev["sequence"] = seq
            denom = max(1, len(makeup_events) - 1)
            phase = {
                "id": "PHASE-01",
                "phase_id": "PHASE-01",
                "scenario_id": "SOC-IDS-001",
                "name": "Phishing-to-Session Hijack",
                "duration_seconds": 1020,
                "events": [
                    {**ev, "offset": round(idx / denom, 6)}
                    for idx, ev in enumerate(makeup_events)
                ],
            }
            print(
                f"[preserve] Using tracked Phase 1 make-up logs ({len(makeup_events)} events)"
            )

    manifest_src = SIM_SCENARIOS / "SOC-IDS-001" / "subphases_manifest.json"
    for out in (backend_out,):
        out.mkdir(parents=True, exist_ok=True)
        with (out / "events.jsonl").open("w", encoding="utf-8") as handle:
            for event in events:
                handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        _write_json(out / "phase-01.json", phase)
        _write_json(out / "evaluator_events.json", evaluator)
        if manifest_src.is_file():
            shutil.copy2(manifest_src, out / "subphases_manifest.json")
        # Mirror Pratiksha subphase folders for audit / AI simulator hierarchy.
        src_phases = SIM_SCENARIOS / "SOC-IDS-001" / "phases"
        if src_phases.is_dir():
            dest_phases = out / "phases"
            if dest_phases.exists():
                shutil.rmtree(dest_phases)
            shutil.copytree(src_phases, dest_phases)
        tagged = sum(1 for event in events if event.get("subphase_id"))
        _write_json(
            out / "generation_report.json",
            {
                "scenario_id": "SOC-IDS-001",
                "event_count": len(events),
                "question_count": len(questions),
                "subphase_tagged_events": tagged,
                "subphases": list(SUBPHASE_ORDER),
                "source": "nagasai+pratiksha-integrate",
            },
        )

    attacker_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(backend_out / "phase-01.json", attacker_dir / "phase-01.json")

    # Preserve full Nagasai IDS authorship under sources/ for audit only when not on v2.3.
    if not preserve_v23:
        naga_ids = NAGASAI / "scenarios" / "SOC-IDS-001"
        if naga_ids.is_dir():
            dest_naga = story_dir / "sources" / "nagasai"
            if dest_naga.exists():
                shutil.rmtree(dest_naga)
            shutil.copytree(naga_ids, dest_naga)
        sim_tool = NAGASAI / "simulation" / "soc_ids_001_ai_simulator.py"
        if sim_tool.is_file():
            tools = story_dir / "sources" / "nagasai-simulation"
            tools.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sim_tool, tools / "soc_ids_001_ai_simulator.py")
        schemas = NAGASAI / "schemas"
        if schemas.is_dir():
            dest_schemas = BACKEND / "schemas" / "nagasai"
            if dest_schemas.exists():
                shutil.rmtree(dest_schemas)
            shutil.copytree(schemas, dest_schemas)

    kept_count = (
        len(_read_json(story_dir / "questions.json"))
        if preserve_v23
        else len(questions)
    )
    print(
        f"[ok] SOC-IDS-001 integrated | questions={kept_count} events={len(events)} "
        f"| preserve_v23={preserve_v23} | logs=Pratiksha"
    )


def _verify_nagasai_question_parity(story_questions: list) -> None:
    """Ensure backend prompts are exactly Nagasai's authored phase questions."""
    packs = [
        (
            1,
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phase-01-validated"
            / "PHASE-01-questions.json",
        ),
        (
            2,
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phase-02-validated"
            / "PHASE-02-questions.json",
        ),
        (
            3,
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phases-03-to-05-separated"
            / "PHASE-03-questions.json",
        ),
        (
            4,
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phases-03-to-05-separated"
            / "PHASE-04-questions.json",
        ),
        (
            5,
            NAGASAI
            / "scenarios"
            / "SOC-IDS-001"
            / "phases-03-to-05-separated"
            / "PHASE-05-questions.json",
        ),
    ]
    by_id = {
        item["question_id"]: item
        for item in story_questions
        if isinstance(item, dict) and item.get("question_id")
    }
    checked = 0
    for phase_num, path in packs:
        if not path.is_file():
            raise SystemExit(f"Missing Nagasai question pack: {path}")
        payload = _read_json(path)
        items = payload if isinstance(payload, list) else payload.get("questions") or []
        for item in items:
            if not isinstance(item, dict):
                continue
            original = str(item.get("question_id") or "")
            mapped = f"P{phase_num:02d}-{original}"
            integrated = by_id.get(mapped)
            if integrated is None:
                raise SystemExit(f"Nagasai question not integrated: {mapped}")
            if (integrated.get("prompt") or "").strip() != (
                item.get("prompt") or ""
            ).strip():
                raise SystemExit(f"Prompt drift from Nagasai for {mapped}")
            if integrated.get("phase_id") != f"PHASE-{phase_num:02d}":
                raise SystemExit(f"Wrong phase_id for {mapped}")
            checked += 1
    if checked != 25:
        raise SystemExit(f"Expected 25 Nagasai questions, checked {checked}")
    print(f"[verify] Nagasai question parity OK | {checked} prompts")


def _verify_nagasai_phase_boundaries() -> None:
    """Run Nagasai AI simulator against Pratiksha phase packs."""
    import subprocess
    import sys

    simulator = NAGASAI / "simulation" / "soc_ids_001_ai_simulator.py"
    phases_dir = SIM_SCENARIOS / "SOC-IDS-001" / "phases"
    if not simulator.is_file() or not phases_dir.is_dir():
        print("[verify] skip AI simulator (simulator or phases dir missing)")
        return
    result = subprocess.run(
        [
            sys.executable,
            str(simulator),
            "--validate-dir",
            str(phases_dir),
            "--sync-from-project",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        print(
            "[warn] Nagasai AI simulator could not validate phase logs:\n"
            + (result.stdout or "")[-2000:]
            + (result.stderr or "")[-2000:]
        )
        return
    output = result.stdout or ""
    try:
        report = json.loads(output[output.index("{"):])
    except Exception:
        report = {}
    failed = [
        f"{phase}({len(info.get('rejected') or [])} rejected)"
        for phase, info in report.items()
        if isinstance(info, dict) and info.get("status") != "PASS"
    ]
    # Boundary rules belong to the Nagasai storyline; Pratiksha's pack is the log
    # source of truth, so mismatches are reported, not fatal.
    if failed:
        print(f"[warn] Nagasai boundary rules flagged: {', '.join(failed)}")
        return
    print("[verify] Nagasai AI simulator PASS | phases 01-05")


def verify_integration() -> None:
    """Fail loud if IDS package is incomplete after merge."""
    story = STORY_OUT / "SOC-IDS-001"
    required = [
        story / "scenario.json",
        story / "questions.json",
        story / "hints.json",
        BACKEND_OUTPUT / "SOC-IDS-001" / "events.jsonl",
        BACKEND_OUTPUT / "SOC-IDS-001" / "phase-01.json",
    ]
    missing = [str(path) for path in required if not path.is_file()]
    if missing:
        raise SystemExit("Integration incomplete, missing:\n- " + "\n- ".join(missing))

    questions = _read_json(story / "questions.json")
    scenario = _read_json(story / "scenario.json")
    if scenario.get("execution_mode") != "STRICT_SEQUENTIAL_KILL_CHAIN":
        raise SystemExit("scenario.json missing Nagasai STRICT_SEQUENTIAL_KILL_CHAIN")
    if not scenario.get("raw_phases"):
        raise SystemExit("scenario.json missing Nagasai raw_phases storyline")

    if len(questions) >= 40:
        print(f"[verify] v2.3 40-question package preserved ({len(questions)} questions)")
    else:
        _verify_nagasai_question_parity(questions)
    _verify_nagasai_phase_boundaries()

    phases = sorted(
        {
            str(item.get("phase_id"))
            for item in questions
            if isinstance(item, dict) and item.get("phase_id")
        }
    )
    event_lines = [
        line
        for line in (BACKEND_OUTPUT / "SOC-IDS-001" / "events.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    event_count = len(event_lines)
    subphase_tagged = 0
    subphase_names: set[str] = set()
    for line in event_lines:
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        sid = row.get("subphase_id")
        if sid:
            subphase_tagged += 1
            subphase_names.add(str(sid).upper())
    if event_count < 100:
        raise SystemExit(f"Expected >=100 integrated events, got {event_count}")
    if subphase_tagged < 80:
        raise SystemExit(
            f"Expected Pratiksha subphase tags on most events, tagged={subphase_tagged}"
        )
    print(
        "[verify] SOC-IDS-001 ready | "
        f"questions={len(questions)} phases={phases} events={event_count} "
        f"subphase_tagged={subphase_tagged} subphases={sorted(subphase_names)}"
    )
    print(f"[verify] story_root={STORY_OUT}")
    print(f"[verify] sim_root={PRATHIKSHA}")
    print(f"[verify] nagasai={NAGASAI}")


def main() -> None:
    if not NAGASAI.is_dir() or not PRATHIKSHA.is_dir():
        raise SystemExit(
            "Missing team folders. Expected SOC-ARENA-feature-nagasai-scenario "
            "and SOC-ARENA-feature-prathiksha-simulation under soc-platform."
        )
    print(f"[info] Nagasai  -> {NAGASAI}")
    print(f"[info] Pratiksha -> {PRATHIKSHA}")
    print(f"[info] Backend scenarios -> {STORY_OUT}")
    sync_standard_scenarios()
    integrate_soc_ids()
    verify_integration()
    print("[ok] Team packages synced into Backend scenarios + simulation output")


if __name__ == "__main__":
    main()
