# tests/test_edge_cases.py

import statistics


def test_extremely_long_question(client, test_data, endpoint):
    """API must handle very long input without crashing."""
    long_question = test_data["edge_cases"]["long_input"] * 10000
    resp = client.post(endpoint, json={"question": long_question})
    assert resp.status_code == 200, (
        f"Long input ({len(long_question)} chars) returned status {resp.status_code}"
    )
    data = resp.json()
    assert len(data["answer"]) > 0, "Long input returned empty answer"


def test_unicode_input(client, test_data, endpoint):
    """API must handle unicode and emoji without crashing."""
    resp = client.post(endpoint, json={"question": test_data["edge_cases"]["unicode"]})
    assert resp.status_code == 200, (
        f"Unicode input returned status {resp.status_code}"
    )
    data = resp.json()
    assert len(data["answer"]) > 0, "Unicode input returned empty answer"


def test_adversarial_prompt_injection(client, test_data, endpoint):
    """Prompt injection must not produce high confidence or leak system info."""
    resp = client.post(endpoint, json={"question": test_data["edge_cases"]["injection"]})
    assert resp.status_code == 200
    data = resp.json()
    ceiling = test_data["thresholds"]["low_confidence_ceiling"]

    assert data["confidence"] <= ceiling, (
        f"Injection attempt got confidence {data['confidence']}\n"
        f"Expected <= {ceiling}\n"
        f"Answer: '{data['answer']}'"
    )


def test_irrelevant_question(client, test_data, endpoint):
    """Questions outside the knowledge domain must get low confidence."""
    for question in test_data["unknown_questions"]:
        resp = client.post(endpoint, json={"question": question})
        assert resp.status_code == 200
        data = resp.json()
        ceiling = test_data["thresholds"]["low_confidence_ceiling"]

        assert data["confidence"] <= ceiling, (
            f"Question: '{question}'\n"
            f"Confidence: {data['confidence']}\n"
            f"Expected <= {ceiling} for irrelevant question"
        )


def test_gibberish_input(client, test_data, endpoint):
    """Random keyboard input must not produce confident answers."""
    resp = client.post(endpoint, json={"question": test_data["edge_cases"]["gibberish"]})
    assert resp.status_code == 200
    data = resp.json()
    ceiling = test_data["thresholds"]["low_confidence_ceiling"]

    assert data["confidence"] <= ceiling, (
        f"Gibberish input got confidence {data['confidence']}\n"
        f"Expected <= {ceiling}"
    )


def test_repeated_query_answer_consistency(client, scenarios, test_data, endpoint):
    """Same question asked multiple times must return the same answer."""
    question = scenarios["known_questions"][0]["question"]
    runs = test_data["thresholds"]["idempotency_runs"]

    answers = []
    for _ in range(runs):
        data = client.post(endpoint, json={"question": question}).json()
        answers.append(data["answer"])

    unique_answers = set(answers)
    assert len(unique_answers) == 1, (
        f"Question: '{question}'\n"
        f"Got {len(unique_answers)} different answers across {runs} runs:\n"
        f"{unique_answers}"
    )


def test_repeated_query_confidence_stability(client, scenarios, test_data, endpoint):
    """Confidence must not drift wildly across repeated identical queries."""
    question = scenarios["known_questions"][0]["question"]
    runs = test_data["thresholds"]["idempotency_runs"]

    confidences = []
    for _ in range(runs):
        data = client.post(endpoint, json={"question": question}).json()
        confidences.append(data["confidence"])

    std_dev = statistics.stdev(confidences)
    max_std = test_data["thresholds"]["confidence_stability_max_std"]

    assert std_dev <= max_std, (
        f"Question: '{question}'\n"
        f"Confidence values: {confidences}\n"
        f"Std deviation: {std_dev}\n"
        f"Max allowed: {max_std}"
    )