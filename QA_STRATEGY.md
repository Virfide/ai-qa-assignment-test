# QA Strategy

## Testing AI Systems vs Classic APIs

Classic APIs are deterministic: the same input always produces the same output, and correctness can be asserted exactly. AI systems break this assumption in several ways:

- **Non-determinism** — the same question can produce different answers or confidence scores across runs. Tests must validate ranges, structure, and heuristics rather than exact values.
- **Hallucinations** — the model may return a confident, well-formed answer that is factually wrong. Structural tests cannot catch this; it requires ground truth comparison or human review.
- **Confidence score misuse** — a high confidence score does not guarantee a correct answer. Scores must be validated in relation to the answer content (e.g. uncertain language paired with high confidence is a red flag).
- **Edge-case behavior** — inputs like empty strings, adversarial prompts, or out-of-domain questions may produce unexpected outputs that pass schema validation but fail quality checks.
- **Reproducibility challenges** — non-deterministic outputs make regression testing difficult. Exact snapshot matching is only viable against deterministic mocks; real models require LLM-as-a-judge evaluators or statistical stability checks to measure semantic drift.

---

## 5 Key Risks

| # | Risk | Impact | Mitigation |
|---|---|---|---|
| 1 | **Wrong answer with high confidence** | User trusts an incorrect answer | Assert that high-confidence responses include sources; flag confidence/uncertainty mismatches |
| 2 | **Missing source attribution** | Answer cannot be verified or traced | Assert `sources` is non-empty for all known-domain questions |
| 3 | **Latency spikes** | Degraded user experience, SLA breach | Enforce p95 latency threshold in load tests |
| 4 | **Prompt injection** | Model leaks system context or ignores instructions | Test adversarial inputs and assert low confidence on injection attempts |
| 5 | **Empty or vague answer** | User receives no useful information | Assert `answer` is non-empty and contains domain-relevant keywords for known questions |

---

## Testing Approach

- **Goal is to not assert exact answer text** against real models — validate structure, type, and heuristic properties instead.
- **Separate deterministic from non-deterministic fields** — answer text and sources are stable; confidence is not.
- **Use data-driven thresholds** — all numeric limits (confidence ceiling, latency SLA, stability tolerance) are centralized in `tests/test_data.json` and can be tuned without changing test logic.
- **Complement automation with human review** — factual correctness, hallucination detection, and answer quality cannot be fully automated and require periodic manual spot-checks.
