import time
from fastapi.testclient import TestClient
from job_queue.req_queue import job_queue
from storage.result_store import result_store, RequestStatus
from config import CLIENT_POLL_REQUEST_TIME_OUT, ENABLE_BATCHING
from server.app import app
from concurrent.futures import ThreadPoolExecutor
import pytest


# POST /generate already triggers background processing,
# so the test only needs to poll for the result.
def test_generate_polling_eventually_returns_success():
    # this will not affect the production data since it is different process
    job_queue.clear()
    result_store.clear()
    client = TestClient(app)
    response = client.post(
        "/generate",
        json={
            "prompt": "hello",
            "max_new_tokens": 16,
            "temperature": 0.8,
        },
    )
    assert response.status_code == 200
    data = response.json()
    request_id = data["request_id"]
    assert request_id is not None

    record = result_store.get(request_id)
    assert record is not None
    assert record.status in [
        RequestStatus.QUEUED,
        RequestStatus.RUNNING,
        RequestStatus.SUCCESS,
    ]

    response_data = None
    start = time.time()

    while time.time() - start <= CLIENT_POLL_REQUEST_TIME_OUT:
        response = client.get(f"/result/{request_id}")
        assert response.status_code == 200

        response_data = response.json()
        if response_data["status"] == "success":
            break
        time.sleep(0.01)

    assert response_data is not None, "Polling never receive a response"
    assert response_data["status"] == "success"


def test_generate_polling_eventually_returns_failed_when_model_fails(mocker):
    job_queue.clear()
    result_store.clear()
    if ENABLE_BATCHING:
        mock_generate = mocker.patch(
            "worker.inference_worker.run_generate_batch",
            side_effect=RuntimeError("model failed"),
        )

    else:
        mock_generate = mocker.patch(
            "worker.inference_worker.run_generate",
            side_effect=RuntimeError("model failed"),
        )

    client = TestClient(app)
    response = client.post(
        "/generate",
        json={
            "prompt": "hello",
            "max_new_tokens": 16,
            "temperature": 0.8,
        },
    )
    assert response.status_code == 200

    data = response.json()
    request_id = data["request_id"]

    response_data = None
    start = time.time()

    while time.time() - start <= CLIENT_POLL_REQUEST_TIME_OUT:
        response = client.get(f"/result/{request_id}")
        assert response.status_code == 200

        response_data = response.json()
        if response_data["status"] == "failed":
            break
        time.sleep(0.01)

    mock_generate.assert_called_once()

    assert response_data is not None, "Polling never received a response"
    assert response_data["error"] == "model failed"
    assert response_data["status"] == "failed"


def test_get_unknown_request_returns_not_found_response():
    result_store.clear()
    client = TestClient(app)
    response = client.get("/result/unknown_request_id")

    assert response.status_code == 404
    assert response.json()["detail"] == "request_id not found"


def test_generate_rejects_invalid_request_body():
    job_queue.clear()
    result_store.clear()
    client = TestClient(app)

    response = client.post(
        "/generate",
        json={
            # missing "prompt"
            "max_new_tokens": 16,
            "temperature": 0.8,
        },
    )

    assert response.status_code == 422

def submit_and_poll_until_success(i: int):
    client = TestClient(app)

    response = client.post(
        "/generate",
        json={
            "prompt": f"hello {i}",
            "max_new_tokens": 16,
            "temperature": 0.8,
        },
    )

    assert response.status_code == 200

    request_id = response.json()["request_id"]
    assert request_id is not None

    response_data = None
    start = time.time()

    while time.time() - start <= CLIENT_POLL_REQUEST_TIME_OUT:
        response = client.get(f"/result/{request_id}")
        assert response.status_code == 200

        response_data = response.json()

        if response_data["status"] == "success":
            return request_id, response_data

        if response_data["status"] == "failed":
            raise AssertionError(f"Request failed unexpectedly: {response_data}")

        time.sleep(0.01)

    raise AssertionError(
        f"Request {request_id} did not finish before timeout. "
        f"Last response: {response_data}"
    )

@pytest.mark.slow
def test_concurrent_generate_requests_eventually_succeed():
    job_queue.clear()
    result_store.clear()

    num_clients = 10

    with ThreadPoolExecutor(max_workers=num_clients) as executor:
        futures = [
            executor.submit(submit_and_poll_until_success, i)
            for i in range(num_clients)
        ]

        results = [future.result() for future in futures]

    request_ids = [request_id for request_id, _ in results]

    assert len(request_ids) == num_clients
    assert len(set(request_ids)) == num_clients

    for _, response_data in results:
        assert response_data["status"] == "success"
