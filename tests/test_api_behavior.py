def test_happy_path(client, scenarios, endpoint):
    q = scenarios["known_questions"][0]["question"]
    resp = client.post(endpoint, json={"question": q})
    assert resp.status_code == 200
    data = resp.json()
    assert "answer" in data
    assert "confidence" in data
    assert "sources" in data
    assert "latency_ms" in data


def test_happy_path_all_known_questions(client, scenarios, endpoint):
    for item in scenarios["known_questions"]:
        resp = client.post(endpoint, json={"question": item["question"]})
        assert resp.status_code == 200


def test_invalid_inputs(client, test_data, endpoint,):
    for test, payload in test_data["invalid_inputs"].items():
        resp = client.post(endpoint, json=payload)
        assert resp.status_code == 422, f"Expected 422 for '{test}', got {resp.status_code}"


def test_missing_body(client, endpoint):
    resp = client.post(endpoint)
    assert resp.status_code == 422


def test_malformed_json(client, endpoint):
    resp = client.post(
        endpoint,
        content="{bad json",
        headers={"Content-Type": "application/json"},
    )
    assert resp.status_code == 422


def test_extra_fields_ignored(client, endpoint):
    resp = client.post(endpoint, json={
        "question": "What is the contract duration?",
        "extra_field": "should be ignored",
        "another": 999,
    })
    assert resp.status_code == 200


def test_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"