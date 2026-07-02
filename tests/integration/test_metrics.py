from prometheus_client.parser import text_string_to_metric_families
from fastapi.testclient import TestClient
from server.app import app
from job_queue.req_queue import job_queue
from storage.result_store import result_store
import time
from config import CLIENT_POLL_REQUEST_TIME_OUT

def test_metrics_endpoint_returns_minillm_metrics():
    client = TestClient(app)

    response = client.get("/metrics/")

    assert response.status_code == 200
    assert "text/plain" in response.headers["content-type"]

    metrics_text = response.text

    assert "minillm_generate_requests_total" in metrics_text
    assert "minillm_poll_requests_total" in metrics_text
    assert "minillm_job_completed_total" in metrics_text
    assert "minillm_job_failures_total" in metrics_text
    assert "minillm_queue_size" in metrics_text
    assert "minillm_running_jobs" in metrics_text
    assert "minillm_generation_latency_seconds" in metrics_text
    assert "minillm_batch_generation_latency_seconds" in metrics_text
    assert "minillm_batch_size" in metrics_text
    assert "minillm_tokens_generated_total" in metrics_text

def get_metric_value(metrics_text: str, metric_name: str, labels: dict | None = None) -> float:
    labels = labels or {}

    for family in text_string_to_metric_families(metrics_text):
        for sample in family.samples:
            if sample.name != metric_name:
                continue

            if all(sample.labels.get(k) == v for k, v in labels.items()):
                return sample.value

    return 0.0

def get_metric_total(metrics_text: str, metric_name: str) -> float:
    total = 0.0

    for family in text_string_to_metric_families(metrics_text):
        for sample in family.samples:
            if sample.name == metric_name:
                total += sample.value

    return total

def test_generate_success_increments_metrics_counters():
    job_queue.clear()
    result_store.clear()
    client = TestClient(app)

    before_response = client.get("/metrics/")
    before_generate_request_count = get_metric_value(
        before_response.text,
        "minillm_generate_requests_total",
    )
    before_poll_request_count = get_metric_total(
        before_response.text,
        "minillm_poll_requests_total",
    )
    before_job_completed_count = get_metric_value(
        before_response.text,
        "minillm_job_completed_total",
        {"status": "success"},
    )
    before_job_failed_count = get_metric_total(
        before_response.text,
        "minillm_job_failures_total",
    )

    response = client.post(
        "/generate",
        json={
            "prompt": "hello",
            "max_new_tokens": 16,
            "temperature": 0.8,
        },
    )
    assert response.status_code == 200
    request_id = response.json()['request_id']

    response_data = None
    poll_count = 0
    start = time.time()

    while time.time() - start <= CLIENT_POLL_REQUEST_TIME_OUT:
        response = client.get(f"/result/{request_id}")
        poll_count += 1
        assert response.status_code == 200

        response_data = response.json()
        if response_data["status"] == "success":
            break
        time.sleep(0.01)

    assert response_data is not None
    assert response_data["status"] == "success"

    after_response = client.get("/metrics/")
    after_generate_request_count = get_metric_value(
        after_response.text,
        "minillm_generate_requests_total",
    )
    after_poll_request_count = get_metric_total(
        after_response.text,
        "minillm_poll_requests_total",
    )
    after_job_completed_count = get_metric_value(
        after_response.text,
        "minillm_job_completed_total",
        {"status": "success"},
    )
    after_job_failed_count = get_metric_total(
        after_response.text,
        "minillm_job_failures_total",
    )
    assert after_generate_request_count == before_generate_request_count + 1
    assert after_poll_request_count == before_poll_request_count + poll_count
    assert after_job_completed_count == before_job_completed_count + 1
    assert after_job_failed_count == before_job_failed_count
