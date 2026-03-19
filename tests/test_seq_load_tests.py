# tests/test_load.py

import statistics


def test_load_no_failures(client, scenarios, test_data, endpoint):
    """API must handle 50 sequential requests without any failures."""
    question = scenarios["known_questions"][0]["question"]
    n = test_data["thresholds"]["load_test_requests"]

    failures = []
    for i in range(n):
        resp = client.post(endpoint, json={"question": question})
        if resp.status_code != 200:
            failures.append(f"Request {i + 1}: status {resp.status_code}")

    assert len(failures) == 0, (
        f"Failed {len(failures)} out of {n} requests:\n"
        + "\n".join(failures)
    )


def test_load_latency_p95(client, scenarios, test_data, endpoint, load_report_store):
    """p95 latency must stay under SLA threshold."""
    question = scenarios["known_questions"][0]["question"]
    n = test_data["thresholds"]["load_test_requests"]
    sla = test_data["thresholds"]["latency_sla_p95_ms"]

    latencies = []
    for i in range(n):
        data = client.post(endpoint, json={"question": question}).json()
        latencies.append(data["latency_ms"])

    latencies_sorted = sorted(latencies)
    p95_index = int(len(latencies_sorted) * 0.95)
    p95 = latencies_sorted[p95_index]
    avg = statistics.mean(latencies)

    load_report_store.update({
        "total_requests": n,
        "sla_p95_ms": sla,
        "outcome": "passed" if p95 < sla else "failed",
        "latency_ms": {
            "min": min(latencies),
            "avg": round(avg, 2),
            "p95": p95,
            "max": max(latencies),
        },
        "all_latencies": latencies,
    })

    assert p95 < sla, (
        f"p95 latency {p95}ms exceeds SLA {sla}ms\n"
        f"Average: {avg:.0f}ms\n"
        f"Min: {min(latencies)}ms\n"
        f"Max: {max(latencies)}ms\n"
        f"Total requests: {n}"
    )


def test_load_no_empty_answers(client, scenarios, test_data, endpoint):
    """No request should return an empty answer under load."""
    question = scenarios["known_questions"][0]["question"]
    n = test_data["thresholds"]["load_test_requests"]

    empty_answers = []
    for i in range(n):
        data = client.post(endpoint, json={"question": question}).json()
        if len(data["answer"]) == 0:
            empty_answers.append(f"Request {i + 1}")

    assert len(empty_answers) == 0, (
        f"Got {len(empty_answers)} empty answers out of {n} requests:\n"
        + "\n".join(empty_answers)
    )