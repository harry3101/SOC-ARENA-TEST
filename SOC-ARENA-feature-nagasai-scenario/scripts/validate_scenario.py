import json
import os

def load_json(path):
    if not os.path.exists(path):
        print(f"❌ Error: File not found at {path}")
        return None
    with open(path, 'r', encoding='utf-8-sig') as f:
        return json.load(f)

def validate_scenario_package(scenario_dir):
    scenario_file = os.path.join(scenario_dir, "scenario.json")
    questions_file = os.path.join(scenario_dir, "questions.json")
    hints_file = os.path.join(scenario_dir, "hints.json")
    selectors_file = os.path.join(scenario_dir, "evidence_selectors.json")

    scenario = load_json(scenario_file)
    questions = load_json(questions_file)
    hints = load_json(hints_file)
    selectors = load_json(selectors_file)

    if not all([scenario, questions, hints, selectors]):
        return False

    q_ids = [q.get("question_id") for q in questions]
    hint_q_ids = set(hints.keys())
    selector_q_ids = set(entry.get("question_id") for entry in selectors)

    print(f"📋 Validating scenario: {scenario.get('scenario_id', 'Unknown')} ({scenario.get('title')})")
    print(f"❓ Found {len(q_ids)} questions.")

    errors = 0
    for q_id in q_ids:
        if q_id not in hint_q_ids:
            print(f"❌ Missing hints entry for {q_id} in hints.json")
            errors += 1
        if q_id not in selector_q_ids:
            print(f"❌ Missing evidence selector for {q_id} in evidence_selectors.json")
            errors += 1

    return errors == 0

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    target_scenario = os.path.join(base_dir, "scenarios", "SOC-TEST-001")
    validate_scenario_package(target_scenario)
