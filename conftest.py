import os
import json
import pytest
from fastapi.testclient import TestClient
from mock_model import app

QUERY_ENDPOINT = "/query"

test_results = []
load_report = {}

@pytest.fixture(scope="session")
def client():
    return TestClient(app)

@pytest.fixture(scope="session")
def test_data():
    with open("tests/test_data.json", encoding="utf-8") as f:
        return json.load(f)

@pytest.fixture(scope="session")
def scenarios():
    with open("scenarios.json", encoding="utf-8") as f:
        return json.load(f)

@pytest.fixture(scope="session")
def endpoint():
    return QUERY_ENDPOINT

@pytest.fixture(scope="session")
def load_report_store():
    return load_report


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()

    if report.when == "call":
        result = {
            "name": f"{item.nodeid.replace('::', '__').replace('/', '_')}",
            "outcome": report.outcome,
            "elapsed_time": round(report.duration, 2),
            "error": "No errors",
        }

        if report.outcome == "failed":
            if hasattr(report.longrepr, "reprcrash"):
                result["error"] = report.longrepr.reprcrash.message
            else:
                result["error"] = str(report.longrepr)

        test_results.append(result)


@pytest.hookimpl(trylast=True)
def pytest_sessionfinish(session, exitstatus):
    output_dir = "results"
    os.makedirs(output_dir, exist_ok=True)
    result_file = os.path.join(output_dir, "test_results_report.json")

    with open(result_file, "w") as f:
        json.dump(test_results, f, indent=4)

    print(f"\nTest results saved to {result_file}")

    if load_report:
        latencies = load_report["all_latencies"]
        chunks = [latencies[i:i + 20] for i in range(0, len(latencies), 20)]
        latencies_lines = ",\n".join("        " + json.dumps(chunk) for chunk in chunks)

        load_report_file = os.path.join(output_dir, "load_latency_report.json")
        with open(load_report_file, "w") as f:
            f.write(
                "{\n"
                f'    "total_requests": {load_report["total_requests"]},\n'
                f'    "sla_p95_ms": {load_report["sla_p95_ms"]},\n'
                f'    "outcome": "{load_report["outcome"]}",\n'
                f'    "latency_ms": {json.dumps(load_report["latency_ms"])},\n'
                f'    "all_latencies": [\n{latencies_lines}\n    ]\n'
                "}\n"
            )
        print(f"Load latency report saved to {load_report_file}")