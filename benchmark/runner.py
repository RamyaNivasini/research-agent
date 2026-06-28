# benchmark/runner.py

import time
import json
from datetime import datetime
from benchmark.test_cases import TEST_CASES
from src.memory import _client
import chromadb


def score_answer(final_answer: str, expected_keywords: list[str]) -> bool:
    """
    Keyword-based scoring: passes if ANY expected keyword appears in the answer.
    Case-insensitive. Strips commas from both answer and keywords to handle
    number formatting differences (19,671 vs 19671).
    """
    # Normalize: lowercase + strip commas for number formatting tolerance
    answer_normalized = final_answer.lower().replace(",", "")
    
    for kw in expected_keywords:
        kw_normalized = kw.lower().replace(",", "")
        if kw_normalized in answer_normalized:
            return True
    return False

def run_benchmark(test_cases=None, clear_memory_between_runs=True):
    """
    Runs all test cases and returns structured results.
    
    Args:
        test_cases: list of test case dicts (defaults to all TEST_CASES)
        clear_memory_between_runs: if True, clears ChromaDB between each task
                                   Set False to test memory-assisted performance
    """
    from run_agent import run_agent, clear_memory
    import src.memory as mem_module

    if test_cases is None:
        test_cases = TEST_CASES

    results = []

    print(f"\n{'='*60}")
    print(f"BENCHMARK RUN — {len(test_cases)} tasks")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}\n")

    for i, case in enumerate(test_cases, 1):
        print(f"\n[{i}/{len(test_cases)}] {case['id']} — {case['category']} — {case['difficulty']}")

        if clear_memory_between_runs:
            clear_memory()

        start_time = time.time()

        try:
            final_answer = run_agent(case["task"])
            elapsed = time.time() - start_time
            passed = score_answer(final_answer, case["expected_keywords"])

            # Detect if task actually failed (error message as final answer)
            task_failed = any(phrase in final_answer.lower() for phrase in [
                "technical error", "cannot complete", "repeated technical error"
            ])

            result = {
                "id": case["id"],
                "category": case["category"],
                "difficulty": case["difficulty"],
                "task": case["task"],
                "passed": passed and not task_failed,
                "task_failed": task_failed,
                "final_answer": final_answer[:300],
                "elapsed_seconds": round(elapsed, 1),
                "expected_keywords": case["expected_keywords"]
            }

        except Exception as e:
            elapsed = time.time() - start_time
            result = {
                "id": case["id"],
                "category": case["category"],
                "difficulty": case["difficulty"],
                "task": case["task"],
                "passed": False,
                "task_failed": True,
                "final_answer": f"EXCEPTION: {str(e)[:200]}",
                "elapsed_seconds": round(elapsed, 1),
                "expected_keywords": case["expected_keywords"]
            }

        results.append(result)
        status = "✅ PASS" if result["passed"] else "❌ FAIL"
        print(f"  → {status} | {result['elapsed_seconds']}s | {result['final_answer'][:100]}")

    return results