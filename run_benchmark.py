# run_benchmark.py

from benchmark.runner import run_benchmark
from benchmark.results import print_report
from benchmark.runner import score_answer
from benchmark.test_cases import TEST_CASES
import json
import glob

def rescore_latest():
    """Re-scores the most recent benchmark run with updated scoring logic."""
    files = sorted(glob.glob("logs/benchmark_*.json"))
    if not files:
        print("No benchmark results found.")
        return

    latest = files[-1]
    print(f"Re-scoring: {latest}")

    with open(latest) as f:
        data = json.load(f)

    # Rebuild keyword map from test cases
    keyword_map = {tc["id"]: tc["expected_keywords"] for tc in TEST_CASES}

    for result in data["results"]:
        case_id = result["id"]
        if case_id in keyword_map:
            result["passed"] = score_answer(
                result["final_answer"],
                keyword_map[case_id]
            ) and not result["task_failed"]

    print_report(data["results"])


if __name__ == "__main__":
    rescore_latest()