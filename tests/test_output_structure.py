# tests/test_output_structure.py

def test_answer_is_nonempty_string(client, scenarios, endpoint):
    """Answer field must be a non-empty string for every known question."""
    for item in scenarios["known_questions"]:
        resp = client.post(endpoint, json={"question": item["question"]})
        data = resp.json()
        assert isinstance(data["answer"], str), (
            f"Question: '{item['question']}'\n"
            f"Expected answer type: str\n"
            f"Actual type: {type(data['answer']).__name__}"
        )
        assert len(data["answer"]) > 0, (
            f"Question: '{item['question']}'\n"
            f"Answer is empty"
        )


def test_confidence_is_float_in_range(client, scenarios, endpoint):
    """Confidence must be a float between 0.0 and 1.0."""
    for item in scenarios["known_questions"]:
        resp = client.post(endpoint, json={"question": item["question"]})
        data = resp.json()
        assert isinstance(data["confidence"], float), (
            f"Question: '{item['question']}'\n"
            f"Expected confidence type: float\n"
            f"Actual type: {type(data['confidence']).__name__}"
        )
        assert 0.0 <= data["confidence"] <= 1.0, (
            f"Question: '{item['question']}'\n"
            f"Confidence out of range: {data['confidence']}"
        )


def test_sources_is_nonempty_list(client, scenarios, endpoint):
    """Sources must be a non-empty list of strings for known questions."""
    for item in scenarios["known_questions"]:
        resp = client.post(endpoint, json={"question": item["question"]})
        data = resp.json()
        assert isinstance(data["sources"], list), (
            f"Question: '{item['question']}'\n"
            f"Expected sources type: list\n"
            f"Actual type: {type(data['sources']).__name__}"
        )
        assert len(data["sources"]) > 0, (
            f"Question: '{item['question']}'\n"
            f"Sources list is empty"
        )
        assert all(isinstance(s, str) for s in data["sources"]), (
            f"Question: '{item['question']}'\n"
            f"Not all sources are strings: {data['sources']}"
        )


def test_latency_is_positive(client, scenarios, endpoint):
    """Latency must be a positive integer."""
    for item in scenarios["known_questions"]:
        resp = client.post(endpoint, json={"question": item["question"]})
        data = resp.json()
        assert isinstance(data["latency_ms"], int), (
            f"Question: '{item['question']}'\n"
            f"Expected latency type: int\n"
            f"Actual type: {type(data['latency_ms']).__name__}"
        )
        assert data["latency_ms"] > 0, (
            f"Question: '{item['question']}'\n"
            f"Latency is not positive: {data['latency_ms']}"
        )