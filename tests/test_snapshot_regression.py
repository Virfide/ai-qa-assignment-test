import json

SNAPSHOT_PATH = "tests/snapshot_reference.json"
CONFIDENCE_TOLERANCE = 0.05


def test_snapshot_regression(client, scenarios, endpoint):
    """
    Compares current API responses against the reference snapshot stored in
    tests/snapshot_reference.json on every run.
    - answer must match exactly. Exact matching is used because the test runs against a
      deterministic mock.
    - sources must always match exactly
    - confidence is allowed to drift within CONFIDENCE_TOLERANCE (model jitter)

    To update the baseline, edit tests/snapshot_reference.json directly.
    """
    with open(SNAPSHOT_PATH, encoding="utf-8") as f:
        snapshot = json.load(f)

    for item in scenarios["known_questions"]:
        resp = client.post(endpoint, json={"question": item["question"]})
        assert resp.status_code == 200
        data = resp.json()

        assert item["question"] in snapshot, (
            f"Question not found in snapshot: '{item['question']}'\n"
            f"Add it to {SNAPSHOT_PATH}"
        )
        saved = snapshot[item["question"]]

        assert data["answer"] == saved["answer"], (
            f"Answer changed for: '{item['question']}'\n"
            f"Snapshot: '{saved['answer']}'\n"
            f"Current:  '{data['answer']}'"
        )

        assert data["sources"] == saved["sources"], (
            f"Sources changed for: '{item['question']}'\n"
            f"Snapshot: {saved['sources']}\n"
            f"Current:  {data['sources']}"
        )

        confidence_diff = abs(data["confidence"] - saved["confidence"])
        assert confidence_diff <= CONFIDENCE_TOLERANCE, (
            f"Confidence drifted too much for: '{item['question']}'\n"
            f"Snapshot: {saved['confidence']}\n"
            f"Current:  {data['confidence']}\n"
            f"Diff: {confidence_diff:.4f} > tolerance {CONFIDENCE_TOLERANCE}"
        )
