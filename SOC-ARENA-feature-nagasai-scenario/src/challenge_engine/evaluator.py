import json
import os
import sys

try:
    from src.challenge_engine.schema_validator import SchemaValidator
except ModuleNotFoundError:
    from schema_validator import SchemaValidator

class ChallengeEvaluator:
    def __init__(self, scenario_id, base_dir=None):
        if base_dir is None:
            self.base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        else:
            self.base_dir = base_dir

        self.scenario_dir = os.path.join(self.base_dir, "scenarios", scenario_id)
        self.validator = SchemaValidator()
        self.selectors = self._load_json(os.path.join(self.scenario_dir, "evidence_selectors.json"))

    def _load_json(self, path):
        with open(path, 'r', encoding='utf-8-sig') as f:
            return json.load(f)

    def extract_ground_truth(self, logs):
        ground_truth = {}
        for entry in self.selectors:
            q_id = entry["question_id"]
            rule = entry["evidence_selector"]
            fields = entry["answer_fields"]

            for log in logs:
                data_obj = log.get("data", {})
                matched = True
                for k, v in rule.items():
                    # Check both top-level keys and nested 'data' dictionary values
                    if log.get(k) != v and data_obj.get(k) != v:
                        matched = False
                        break

                if matched:
                    if len(fields) == 1:
                        field = fields[0]
                        val = log.get(field) if log.get(field) is not None else data_obj.get(field)
                        ground_truth[q_id] = str(val) if val is not None else ""
                    else:
                        ground_truth[q_id] = {
                            field: str(log.get(field) if log.get(field) is not None else data_obj.get(field)) 
                            for field in fields
                        }
                    break
        return ground_truth

    def evaluate_submission(self, user_answers, logs):
        ground_truth = self.extract_ground_truth(logs)
        results = {}
        total_questions = len(self.selectors)
        correct_count = 0

        for q_id, expected in ground_truth.items():
            submitted = user_answers.get(q_id)
            is_correct = False

            if isinstance(expected, dict):
                is_correct = (submitted == expected)
            else:
                is_correct = (str(submitted).strip().lower() == str(expected).strip().lower())

            if is_correct:
                correct_count += 1

            results[q_id] = {
                "correct": is_correct,
                "submitted": submitted,
                "expected": expected
            }

        score_percentage = (correct_count / total_questions) * 100 if total_questions > 0 else 0
        return {
            "score": round(score_percentage, 2),
            "passed": score_percentage == 100.0,
            "details": results
        }

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    logs_path = os.path.join(base_dir, "scripts", "sample_logs.json")

    with open(logs_path, 'r', encoding='utf-8-sig') as f:
        sample_logs = json.load(f)

    evaluator = ChallengeEvaluator("SOC-TEST-001")

    user_submission = {
        "Q001": "WIN-DC01",
        "Q002": {
            "parent_process_name": "cmd.exe",
            "parent_process_id": "4120"
        }
    }

    report = evaluator.evaluate_submission(user_submission, sample_logs)

    print("=" * 60)
    print(" 🏆 SOC Arena - Challenge Evaluation Result")
    print("=" * 60)
    print(f"Score: {report['score']}%")
    print(f"Status: {'✅ PASSED' if report['passed'] else '❌ FAILED'}\n")
    for q_id, res in report["details"].items():
        status = "✅ Correct" if res["correct"] else "❌ Incorrect"
        print(f"[{q_id}] {status}")
        print(f"    Submitted: {res['submitted']}")
        print(f"    Expected:  {res['expected']}")
    print("=" * 60)