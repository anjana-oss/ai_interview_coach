import json
from pathlib import Path
from statistics import mean
from providers.gemini_provider import evaluate_answer

DATASET_PATH = Path("evals/dataset.json")
RESULTS_PATH = Path("evals/results.json")


def run_eval():
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    results = []

    in_range_count = 0
    consistent_count = 0
    score_deltas = []

    for item in dataset:
        print(f"\nEvaluating {item['id']} ({item['expected_quality']})...")

        
        eval_1 = evaluate_answer(item["question"], item["answer"])
        eval_2 = evaluate_answer(item["question"], item["answer"])

        s1 = getattr(eval_1, "score", None)
        s2 = getattr(eval_2, "score", None)

        low, high = item["expected_score_range"]
        in_range = s1 is not None and (low <= s1 <= high)
        delta = abs(s1 - s2) if (s1 is not None and s2 is not None) else None
        is_consistent = delta is not None and delta <= 1

        if in_range:
            in_range_count += 1
        if is_consistent:
            consistent_count += 1
        if delta is not None:
            score_deltas.append(delta)

        results.append({
            "id": item["id"],
            "expected_quality": item["expected_quality"],
            "expected_range": item["expected_score_range"],
            "score_run_1": s1,
            "score_run_2": s2,
            "delta": delta,
            "in_range": in_range,
            "consistent_within_1": is_consistent,
        })
        print(f"  Run 1: {s1} | Run 2: {s2} | Expected: [{low}, {high}] | Δ={delta}")

    n = len(dataset)
    summary = {
        "total_items": n,
        "range_accuracy_pct": round((in_range_count / n) * 100, 1),
        "consistency_within_1_pct": round((consistent_count / n) * 100, 1),
        "avg_score_delta": round(mean(score_deltas), 2) if score_deltas else None,
    }

    RESULTS_PATH.write_text(
        json.dumps({"summary": summary, "items": results}, indent=2),
        encoding="utf-8",
    )

    print("\n=== EVAL SUMMARY ===")
    print(f"Score Range Accuracy : {summary['range_accuracy_pct']}% ({in_range_count}/{n})")
    print(f"Consistency (±1 pt)  : {summary['consistency_within_1_pct']}% ({consistent_count}/{n})")
    print(f"Avg Score Delta      : {summary['avg_score_delta']}")
    print(f"Saved results to     : {RESULTS_PATH}")


if __name__ == "__main__":
    run_eval()