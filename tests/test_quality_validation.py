def test_answer_contains_domain_keywords(client, scenarios, test_data, endpoint):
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
    """Known questions must score higher confidence than noise input."""
    known_q = scenarios["known_questions"][0]["question"]
    noise_q = test_data["edge_cases"]["noise"]

    known_resp = client.post(endpoint, json={"question": known_q}).json()
    noise_resp = client.post(endpoint, json={"question": noise_q}).json()

    assert known_resp["confidence"] > noise_resp["confidence"], (
        f"Known question: '{known_q}' → confidence {known_resp['confidence']}\n"
        f"Noise question: '{noise_q}' → confidence {noise_resp['confidence']}\n"
        f"Known should score higher than noise"
    )