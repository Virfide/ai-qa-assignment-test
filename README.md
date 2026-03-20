# RAG QA Test Suite

Automated QA layer for an AI-powered Question Answering API built on a Retrieval-Augmented Generation (RAG) pipeline.

The system under test is a minimal FastAPI mock (`mock_model.py`) that simulates the `/query` endpoint. No real LLM is required — the mock deterministically returns known answers and random low-confidence responses for unknown questions, allowing the full test suite to run offline.

---

## Table of Contents

- [QA Strategy](#qa-strategy)
- [Project Structure](#project-structure)
- [Requirements](#requirements)
- [FastAPI Mock Server](#fastapi-mock-server)
- [How to Run Tests](#how-to-run-tests)
- [API Contract](#api-contract)
- [Test Coverage](#test-coverage)
- [Approach to Non-Deterministic Outputs](#approach-to-non-deterministic-outputs)
- [What Cannot Be Reliably Automated](#what-cannot-be-reliably-automated)
- [Where Human Review Is Necessary](#where-human-review-is-necessary)
- [Use of LLMs in This Project](#use-of-llms-in-this-project)

---

## QA Strategy

See [QA_STRATEGY.md](QA_STRATEGY.md) for the full strategy document covering AI vs classic API testing differences, key risks, and the overall testing approach in this project.

---

## Project Structure

```
.
├── QA_STRATEGY.md         # QA strategy document
├── mock_model.py          # Minimal FastAPI mock of the RAG API
├── conftest.py            # Pytest fixtures and result capture hooks
├── scenarios.json         # Known Q&A pairs used as ground truth
├── requirements.txt       # Python dependencies
├── eval_runner.py         # Standalone evaluation runner (latency/length/confidence)
├── results/
│   ├── test_results_report.json   # Auto-generated after every pytest run
│   ├── load_latency_report.json   # Generated when test_load_latency_p95 runs
│   └── eval_report.json           # Evaluation runner output
└── tests/
    ├── test_data.json                  # Test inputs, keywords, thresholds
    ├── snapshot_reference.json         # Committed snapshot baseline for regression test
    ├── test_api_behavior.py            # A: API behavior tests
    ├── test_output_structure.py        # B: Output schema validation
    ├── test_quality_validation.py      # C: AI quality heuristics
    ├── test_edge_cases.py              # D: Edge case tests
    ├── test_seq_load_tests.py          # E: Sequential load tests
    └── test_snapshot_regression.py     # E: Snapshot regression test
```

---

## FastAPI Mock Server

The system under test is implemented in `mock_model.py` using **FastAPI**. It simulates a RAG query endpoint without requiring a real LLM or retrieval backend.

### Why FastAPI

FastAPI was chosen for the mock because:

- **`TestClient` integration** — FastAPI's `TestClient` (backed by `httpx`) lets the full test suite run in-process with no network stack, making tests fast and fully offline
- **Pydantic validation** — request and response models are defined with Pydantic, so invalid inputs (empty question, wrong field types) are rejected automatically with `422 Unprocessable Entity`, matching what a real production API would return

### Application structure (`mock_model.py`)

**Response model** — shapes every response from `/query`:

```python
class QueryResponse(BaseModel):
    answer: str
    confidence: float
    sources: list[str]
    latency_ms: int
```

**Endpoints:**

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/query` | Accepts a question, returns a deterministic answer for known questions or a low-confidence fallback for unknown ones |
| `GET` | `/health` | Returns `{"status": "ok"}` — used by the health-check test |

**Mock behaviour:**
- Known questions (from `scenarios.json`) return the configured answer and confidence, plus a small random jitter (`±0.03`) to simulate real model variance
- Unknown questions return `"I don't have enough information to answer that."` with a random confidence between `0.1` and `0.4`
- Simulated latency adds a random `50–300 ms` offset to every response

### How tests use FastAPI's TestClient

`conftest.py` creates a session-scoped `TestClient` fixture that wraps the FastAPI app directly — no server process is started:

```python
from fastapi.testclient import TestClient
from mock_model import app

@pytest.fixture(scope="session")
def client():
    return TestClient(app)
```

All test files receive this `client` fixture and call it like a real HTTP client:

```python
response = client.post("/query", json={"question": "What is the contract duration?"})
assert response.status_code == 200
```

Because `TestClient` runs in-process, tests are deterministic, require no port binding, and start instantly.

### Running the mock server standalone

The mock can also be started as a real HTTP server for manual exploration or integration with external tools:

```bash
python mock_model.py
```

This starts Uvicorn on `http://0.0.0.0:5055`. The interactive API docs are available at `http://localhost:5055/docs` (Swagger UI) and `http://localhost:5055/redoc`.

Example curl request:

```bash
curl -X POST http://localhost:5055/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is the contract duration?"}'
```

---

## Requirements

- Python **3.9 or higher**

## How to Run Tests

### 1. Clone the repository and navigate to the project root

```bash
git clone <repo-url>
cd <repo-folder>
```

> All commands below must be run from the **project root** directory. The test suite uses relative paths to load `scenarios.json` and `tests/test_data.json` — running pytest from inside the `tests/` folder will cause errors.

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the full test suite

```bash
pytest
```

### 4. Run with verbose output

```bash
pytest -v
```

### 5. Run a specific test file

```bash
pytest tests/test_api_behavior.py -v
pytest tests/test_edge_cases.py -v
```

### 6. Run with HTML report (optional)

```bash
pytest --html=results/report.html --self-contained-html
```

After each run, `results/test_results_report.json` is automatically written by the session-finish hook in `conftest.py`.

### 7. Run snapshot regression test

```bash
pytest tests/test_snapshot_regression.py -v
```

The reference snapshot is stored in `tests/snapshot_reference.json` and is committed to the repository. The test runs and compares on every invocation — no first-run setup needed.

**What is compared:**
- `answer` must match the snapshot exactly. The snapshot test uses exact answer matching because it runs against a deterministic mock. Against a real model, this test would need to be adapted. We would use one of the approaches: semantic similarity, keyword/fact presence, LLM-as-judge, or loose string matching.
- `sources` must match the snapshot exactly
- `confidence` is allowed to drift within `±0.05` to account for the model's random jitter

**To update the baseline** (e.g. after an intentional model update), edit `tests/snapshot_reference.json` directly with the new expected values.

### 8. Load test latency results

When `test_load_latency_p95` runs (as part of `pytest` or directly via `pytest tests/test_seq_load_tests.py`), it automatically saves `results/load_latency_report.json` with the full latency breakdown:

```json
{
    "total_requests": 50,
    "sla_p95_ms": 2000,
    "outcome": "passed",
    "latency_ms": {"min": 52, "avg": 174.3, "p95": 285, "max": 298},
    "all_latencies": [
        [142, 198, 165, 210, 88, 301, 177, 243, 159, 92, 188, 214, 76, 267, 134, 195, 221, 108, 256, 173],
        [189, 145, 233, 98, 178, 302, 164, 219, 87, 241, 156, 193, 277, 112, 248, 183, 136, 208, 261, 94],
        [171, 225, 147, 284, 103, 196, 237, 118, 269, 158]
    ]
}
```

`all_latencies` contains the raw latency value (in ms) for every request. The `outcome` field is `"passed"` if p95 stayed under the SLA, or `"failed"` if it exceeded it.

### 9. Run the evaluation runner

```bash
python eval_runner.py
```

The evaluation runner is a **standalone script** (not a pytest test). It runs all known questions and unknown questions through the API and collects per-query metrics.

**What it logs per query:**
- Question text and type (`known` / `unknown`)
- `latency_ms` — response time in milliseconds
- `answer_length` — character count of the answer
- `confidence` — model confidence score
- `sources` — source documents returned

**Output:**
- Prints a formatted summary table to stdout with aggregated stats (avg, min, max, p95 for latency; avg, min, max for confidence and answer length)
- Saves the full per-query report to `results/eval_report.json`

**Example stdout output:**
```
============================================================
EVALUATION RUNNER REPORT
============================================================
Total queries  : 6

Latency (ms)   : avg=185.0  min=89  max=290  p95=285
Confidence     : avg=0.6123  min=0.1842  max=0.9134
Answer length  : avg=38.5  min=20  max=62

#    Type      Conf   Lat   Len  Question
------------------------------------------------------------
1    known   0.9134  142ms   34c  What is the contract duration?
2    known   0.8512  198ms   52c  What is the termination clause?
...
============================================================

Full report saved to results/eval_report.json
```

---

## API Contract

**Endpoint:** `POST /query`

**Request:**
```json
{ "question": "What is the contract duration?" }
```

**Response:**
```json
{
  "answer": "The contract duration is 24 months.",
  "confidence": 0.81,
  "sources": ["contract_1.pdf"],
  "latency_ms": 312
}
```

**Health check:** `GET /health` → `{ "status": "ok" }`

---

## Test Coverage

| File | Category | What is tested |
|---|---|---|
| `test_api_behavior.py` | A — API Behavior | Happy path, all known questions, invalid inputs (422), missing body, malformed JSON, extra fields ignored, health endpoint |
| `test_output_structure.py` | B — Output Structure | `answer` is non-empty string, `confidence` is float 0–1, `sources` is non-empty list of strings, `latency_ms` is positive int |
| `test_quality_validation.py` | C — AI Quality | Domain keyword presence, banned phrase detection, uncertain answers must have low confidence, high-confidence answers must be substantive with sources, known > unknown confidence ordering |
| `test_edge_cases.py` | D — Edge Cases | Extremely long input, unicode/emoji, adversarial prompt injection, irrelevant questions, repeated query answer consistency, repeated query confidence stability |
| `test_seq_load_tests.py` | E — Load | 50 sequential requests with no failures, p95 latency under SLA, no empty answers under load |
| `test_snapshot_regression.py` | E — Snapshot Regression | Captures baseline on first run, then asserts answer/sources are unchanged and confidence stays within ±0.05 on subsequent runs |

---

## Approach to Non-Deterministic Outputs

This is the core challenge when testing AI systems. The approach used here:

- **Answer text is never asserted exactly.** Tests validate structure, type, and heuristic properties — not wording.
- **Confidence is validated as a range**, not a fixed value. The mock adds a small random jitter (`±0.03`) to simulate real model variance.
- **Stability is measured statistically.** `test_repeated_query_confidence_stability` asserts that standard deviation across N runs stays below a configured threshold rather than requiring identical values.
- **Consistency is separated from stability.** Answer text is expected to be deterministic (same input → same answer), while confidence is allowed to vary within a bounded range.
- **Thresholds are data-driven.** All numeric boundaries (confidence ceiling, SLA, stability max std) live in `tests/test_data.json` — they can be tuned without touching test logic.

---

## What Cannot Be Reliably Automated

| Concern | Why automation falls short |
|---|---|
| Factual correctness | Automated tests cannot verify whether an answer is *true*, only whether it is present and structurally valid |
| Hallucination detection | Detecting confident-sounding fabrications requires either a reference corpus or a second LLM judge |
| Answer quality and coherence | Fluency, relevance, and completeness are subjective — heuristics (keyword presence, length) are a weak proxy |
| Semantic drift over model updates | A new model version may change answer phrasing in ways that pass all structural checks but alter meaning |
| Confidence calibration | Asserting that `confidence = 0.85` is *appropriate* for a given answer requires ground truth and human judgment |

---

## Where Human Review Is Necessary

- **Regression on model updates** — after any change to the underlying model or retrieval pipeline, a human should spot-check a representative sample of answers before re-running automation
- **New domain coverage** — when new documents are added to the knowledge base, domain keyword lists and known Q&A pairs in `scenarios.json` must be reviewed and updated by a domain expert
- **Borderline confidence cases** — answers with confidence between 0.4 and 0.7 are ambiguous; automated checks cannot reliably flag them as acceptable or not
- **Adversarial prompt review** — prompt injection patterns evolve; the injection test case in `test_data.json` should be expanded periodically with new attack patterns identified by security review
- **Load test interpretation** — p95 latency passing an SLA threshold does not mean the system is performing well; a human should review latency distributions after infrastructure changes

---

## Use of LLMs in This Project

LLMs were not used as judges or evaluators for test output validation in this suite. All assertions are deterministic: structural checks, range validation, keyword matching, and statistical thresholds.

If an LLM-as-judge approach were introduced, the following validation steps would be required:

- **Prompt consistency** — the judge prompt must be fixed and versioned; any change to it invalidates historical comparisons
- **Agreement rate monitoring** — the judge must be calibrated against a human-labeled sample to confirm its verdicts align with human expectations
- **Failure case review** — every case the judge marks as failed should be spot-checked by a human before being treated as a real defect
- **Non-determinism handling** — judge outputs should be sampled multiple times and majority-voted to reduce noise

For this project, LLM-based evaluation was deliberately avoided in favor of heuristic checks that are transparent, reproducible, and do not introduce a second non-deterministic layer into the test pipeline.
