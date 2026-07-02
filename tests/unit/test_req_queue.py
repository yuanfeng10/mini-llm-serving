# uv run pytest
from job_queue.req_queue import JobRequest, JobQueue
from server.schemas import GenerateRequest
import threading
import pytest
import queue


def test_submit_increases_queue_size():
    request_id = "mock_request_id"
    request = GenerateRequest(prompt="test prompt", max_new_tokens=9, temperature=1.0)
    new_job = JobRequest(request_id=request_id, request=request)

    job_queue = JobQueue()
    assert job_queue.size() == 0
    job_queue.submit(new_job)
    assert job_queue.size() == 1


def test_submit_and_get_returns_same_job():
    request_id = "mock_request_id"
    request = GenerateRequest(prompt="test prompt", max_new_tokens=9, temperature=1.0)
    new_job = JobRequest(request_id=request_id, request=request)

    job_queue = JobQueue()
    job_queue.submit(new_job)
    assert job_queue.get() == new_job
    assert job_queue.size() == 0


def test_get_on_empty_queue_times_out():
    job_queue = JobQueue()
    with pytest.raises(queue.Empty):
        job_queue.get(timeout=0.001)


def test_fifo_order():
    request_id1 = "mock_request_id_1"
    request1 = GenerateRequest(prompt="test prompt1", max_new_tokens=9, temperature=1.0)
    new_job1 = JobRequest(request_id=request_id1, request=request1)

    request_id2 = "mock_request_id_2"
    request2 = GenerateRequest(prompt="test prompt2", max_new_tokens=9, temperature=1.0)
    new_job2 = JobRequest(request_id=request_id2, request=request2)

    job_queue = JobQueue()
    job_queue.submit(new_job1)
    job_queue.submit(new_job2)
    assert job_queue.get() == new_job1
    assert job_queue.get() == new_job2


def test_task_done_and_join():
    request_id = "mock_request_id"
    request = GenerateRequest(prompt="test prompt1", max_new_tokens=9, temperature=1.0)
    new_job = JobRequest(request_id=request_id, request=request)

    job_queue = JobQueue()
    job_queue.submit(new_job)

    job = job_queue.get()
    assert job == new_job
    job_queue.task_done()

    job_queue.join()  # should not block


def test_concurrent_enqueue():
    def enqueue(i: int, job_queue: JobQueue):
        request_id = f"mock_request_id_{i}"
        request = GenerateRequest(
            prompt="test prompt", max_new_tokens=9, temperature=1.0
        )
        new_job = JobRequest(request_id=request_id, request=request)
        job_queue.submit(new_job)

    threads = []
    job_queue = JobQueue()
    for i in range(10):
        t = threading.Thread(
            target=enqueue,
            args=(
                i,
                job_queue,
            ),
        )
        threads.append(t)

    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert job_queue.size() == 10

    request_ids = set()
    for _ in range(10):
        request_ids.add(job_queue.get().request_id)

    assert request_ids == {f"mock_request_id_{i}" for i in range(10)}

    assert job_queue.size() == 0