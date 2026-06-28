# benchmark/results.py

import json
from datetime import datetime


def print_report(results: list[dict]):
    """
    Prints a structured benchmark report and returns summary metrics.
    """
    total = len(results)
    passed = sum(1 for r in results if r["passed"])
    failed = sum(1 for r in results if r["task_failed"])

    print(f"\n{'='*60}")
    print(f"BENCHMARK REPORT — {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*60}")
    print(f"Overall: {passed}/{total} passed ({round(passed/total*100)}%)")
    print(f"Hard failures (exceptions/errors): {failed}/{total}")
    print()

    # Per-category breakdown
    categories = {}
    for r in results:
        cat = r["category"]
        if cat not in categories:
            categories[cat] = {"passed": 0, "total": 0, "times": []}
        categories[cat]["total"] += 1
        if r["passed"]:
            categories[cat]["passed"] += 1
        categories[cat]["times"].append(r["elapsed_seconds"])

    print("Per-category results:")
    print(f"{'Category':<20} {'Pass Rate':<15} {'Avg Time':<12}")
    print("-" * 47)
    for cat, data in categories.items():
        pass_rate = f"{data['passed']}/{data['total']} ({round(data['passed']/data['total']*100)}%)"
        avg_time = f"{round(sum(data['times'])/len(data['times']), 1)}s"
        print(f"{cat:<20} {pass_rate:<15} {avg_time:<12}")

    print()

    # Per-difficulty breakdown
    difficulties = {}
    for r in results:
        diff = r["difficulty"]
        if diff not in difficulties:
            difficulties[diff] = {"passed": 0, "total": 0}
        difficulties[diff]["total"] += 1
        if r["passed"]:
            difficulties[diff]["passed"] += 1

    print("Per-difficulty results:")
    print(f"{'Difficulty':<15} {'Pass Rate':<15}")
    print("-" * 30)
    for diff, data in difficulties.items():
        pass_rate = f"{data['passed']}/{data['total']} ({round(data['passed']/data['total']*100)}%)"
        print(f"{diff:<15} {pass_rate:<15}")

    print()

    # Individual failures
    failures = [r for r in results if not r["passed"]]
    if failures:
        print("Failed cases:")
        for r in failures:
            print(f"  {r['id']} — {r['task'][:60]}")
            print(f"    Answer: {r['final_answer'][:100]}")
            print(f"    Expected keywords: {r['expected_keywords']}")
    else:
        print("All cases passed.")

    print(f"\n{'='*60}")

    # Save results to file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"logs/benchmark_{timestamp}.json"
    with open(filename, "w") as f:
        json.dump({
            "timestamp": timestamp,
            "summary": {
                "total": total,
                "passed": passed,
                "pass_rate": round(passed/total*100),
                "hard_failures": failed
            },
            "by_category": categories,
            "results": results
        }, f, indent=2)
    print(f"Results saved to: {filename}")

    return {"total": total, "passed": passed, "pass_rate": round(passed/total*100)}