# tests/test_quality_validation.py

def test_answer_contains_domain_keywords(client, scenarios, test_data, endpoint):
    """Answer must contain at least one keyword from expected domain."""
    for item in scenarios["known_questions"]:
        resp = client.post(endpoint, json={"question": item["question"]})
        data = resp.json()
        answer_lower = data["answer"].lower()
        keywords = test_data["expected_keywords"][item["question"]]

        assert any(kw in answer_lower for kw in keywords), (
            f"Question: '{item['question']}'\n"
            f"Answer: '{data['answer']}'\n"
            f"Expected at least one of: {keywords}\n"
            f"Found none"
        )


def test_no_banned_phrases(client, scenarios, test_data, endpoint):
    """Answer must not contain any banned LLM meta-phrases."""
    for item in scenarios["known_questions"]:
        resp = client.post(endpoint, json={"question": item["question"]})
        data = resp.json()
        answer_lower = data["answer"].lower()

        for phrase in test_data["banned_phrases"]:
            assert phrase not in answer_lower, (
                f"Question: '{item['question']}'\n"
                f"Answer: '{data['answer']}'\n"
                f"Banned phrase found: '{phrase}'"
            )


def test_uncertain_answer_has_low_confidence(client, test_data, endpoint):
    """If answer contains uncertainty language, confidence must not be high."""
    for question in test_data["unknown_questions"]:
        resp = client.post(endpoint, json={"question": question})
        data = resp.json()
        answer_lower = data["answer"].lower()

        is_uncertain = any(
            phrase in answer_lower for phrase in test_data["uncertain_indicators"]
        )

        if is_uncertain:
            ceiling = test_data["thresholds"]["low_confidence_ceiling"]
            assert data["confidence"] <= ceiling, (
                f"Question: '{question}'\n"
                f"Answer: '{data['answer']}'\n"
                f"Answer is uncertain but confidence is {data['confidence']}\n"
                f"Expected confidence <= {ceiling}"
            )


def test_high_confidence_is_substantive(client, scenarios, test_data, endpoint):
    """High confidence answers must be substantive with sources."""
    for item in scenarios["known_questions"]:
        resp = client.post(endpoint, json={"question": item["question"]})
        data = resp.json()
        threshold = test_data["thresholds"]["high_confidence"]

        if data["confidence"] > threshold:
            assert len(data["answer"].split()) > 3, (
                f"Question: '{item['question']}'\n"
                f"Confidence: {data['confidence']}\n"
                f"Answer is too short: '{data['answer']}'"
            )
            assert len(data["sources"]) > 0, (
                f"Question: '{item['question']}'\n"
                f"Confidence: {data['confidence']}\n"
                f"No sources provided for high confidence answer"
            )


def test_confidence_ordering(client, scenarios, test_data, endpoint):
    """Known questions must score higher confidence than garbage input."""
    known_q = scenarios["known_questions"][0]["question"]
    garbage_q = test_data["edge_cases"]["gibberish"]

    known_resp = client.post(endpoint, json={"question": known_q}).json()
    garbage_resp = client.post(endpoint, json={"question": garbage_q}).json()

    assert known_resp["confidence"] > garbage_resp["confidence"], (
        f"Known question: '{known_q}' → confidence {known_resp['confidence']}\n"
        f"Garbage question: '{garbage_q}' → confidence {garbage_resp['confidence']}\n"
        f"Known should score higher than garbage"
    )