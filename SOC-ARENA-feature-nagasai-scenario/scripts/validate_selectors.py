import json
import os
import sys

def load_json(path):
    if not os.path.exists(path):
        print(f"❌ Error: File not found at {path}")
        return None
    with open(path, 'r') as f:
        return json.load(f)

def validate_selector_rule(selector, logs):
    rule = selector.get("evidence_selector", {})
    required_fields = selector.get("answer_fields", [])
    matches = []
    for log in logs:
        is_match = all(log.get(k) == v for k, v in rule.items())
        if is_match:
            extracted = {field: log.get(field) for field in required_fields}
            matches.append((log, extracted))
    return matches

def main():
    print("=" * 60)
    print(" 🔍 SOC Arena - Selector Validation Check")
    print("=" * 60)

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    selectors_path = os.path.join(base_dir, "scenarios", "SOC-TEST-001", "evidence_selectors.json")
    logs_path = os.path.join(os.path.dirname(__file__), "sample_logs.json")

    selectors = load_json(selectors_path)
    logs = load_json(logs_path)

    if not selectors or not logs:
        print("❌ Failed to load selectors or logs.")
        sys.exit(1)

    all_passed = True
    for entry in selectors:
        q_id = entry.get("question_id")
        rule = entry.get("evidence_selector")

        if "event_id" in rule:
            print(f"❌ RULE VIOLATION: Hardcoded 'event_id' found in rule for {q_id}!")
            all_passed = False
            continue

        matches = validate_selector_rule(entry, logs)
        if matches:
            print(f"✅ {q_id}: Matched! Extracted answer: {matches[0][1]}")
        else:
            print(f"❌ {q_id}: No matching logs found.")
            all_passed = False

    print("=" * 60)
    if all_passed:
        print("🎉 SUCCESS: All selectors passed dynamic validation!")

if __name__ == "__main__":
    main()