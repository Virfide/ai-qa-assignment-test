"""
Evaluation runner — logs latency, answer length, and confidence per query.

Runs all known questions plus unknown questions through the API and writes
a report to results/eval_report.json. Prints a summary table to stdout.

Usage:
    python eval_runner.py
"""

import json
import statistics
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from mock_model import app

SCENARIOS_PATH = "scenarios.json"
TEST_DATA_PATH = "tests/test_data.json"
OUTPUT_PATH = "results/eval_report.json"
ENDPOINT = "/query"


def run():
    client = TestClient(app)

    with open(SCENARIOS_PATH, encoding="utf-8") as f:
        scenarios = json.load(f)

    with open(TEST_DATA_PATH, encoding="utf-8") as f:
        test_data = json.load(f)

    questions = (
        [{"question": q["question"], "type": "known"} for q in scenarios["known_questions"]]
        + [{"question": q, "type": "unknown"} for q in test_data["unknown_questions"]]
    )

    entries = []
    for item in questions:
        resp = client.post(ENDPOINT, json={"question": item["question"]})
        data = resp.json()
        entries.append({
            "question": item["question"],
            "type": item["type"],
            "answer": data["answer"],
            "answer_length": len(data["answer"]),
            "confidence": data["confidence"],
            "latency_ms": data["latency_ms"],
            "sources": data["sources"],
        })

    latencies = [e["latency_ms"] for e in entries]
    confidences = [e["confidence"] for e in entries]
    lengths = [e["answer_length"] for e in entries]

    summary = {
        "total_queries": len(entries),
        "latency_ms": {
            "min": min(latencies),
            "max": max(latencies),
            "avg": round(statistics.mean(latencies), 2),
            "p95": sorted(latencies)[int(len(latencies) * 0.95)],
        },
        "confidence": {
            "min": round(min(confidences), 4),
            "max": round(max(confidences), 4),
            "avg": round(statistics.mean(confidences), 4),
        },
        "answer_length": {
            "min": min(lengths),
            "max": max(lengths),
            "avg": round(statistics.mean(lengths), 2),
        },
    }

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "summary": summary,
        "results": entries,
    }

    import os
    os.makedirs("results", exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=4)

    _print_summary(summary, entries)
    print(f"\nFull report saved to {OUTPUT_PATH}")


def _print_summary(summary, entries):
    print("\n" + "=" * 60)
    print("EVALUATION RUNNER REPORT")
    print("=" * 60)
    print(f"Total queries  : {summary['total_queries']}")
    print()
    print(f"Latency (ms)   : avg={summary['latency_ms']['avg']}  "
          f"min={summary['latency_ms']['min']}  "
          f"max={summary['latency_ms']['max']}  "
          f"p95={summary['latency_ms']['p95']}")
    print(f"Confidence     : avg={summary['confidence']['avg']}  "
          f"min={summary['confidence']['min']}  "
          f"max={summary['confidence']['max']}")
    print(f"Answer length  : avg={summary['answer_length']['avg']}  "
          f"min={summary['answer_length']['min']}  "
          f"max={summary['answer_length']['max']}")
    print()
    print(f"{'#':<4} {'Type':<9} {'Conf':>6} {'Lat':>6} {'Len':>5}  Question")
    print("-" * 60)
    for i, e in enumerate(entries, 1):
        q_preview = e["question"][:38] + "..." if len(e["question"]) > 38 else e["question"]
        print(f"{i:<4} {e['type']:<9} {e['confidence']:>6.4f} {e['latency_ms']:>5}ms "
              f"{e['answer_length']:>4}c  {q_preview}")
    print("=" * 60)


if __name__ == "__main__":
    run()
