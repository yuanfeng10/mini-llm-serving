# uv run pytest
from job_queue.req_queue import JobRequest, JobQueue, JobResult
from worker.inference_worker import process_one_job, process_batch_jobs
from storage.result_store import (
    RequestStatus,
    RequestRecord,
    RequestStore,
    RequestResult,
)
from server.schemas import GenerateRequest
from config import MAX_BATCH_SIZE


def test_process_one_job_success(mocker):
    request_id = "mock_request_id"
    expected_result = RequestResult(
        output="test", tokens_generated=10, model_name="test"
    )
    mock_generate = mocker.patch(
        "worker.inference_worker.run_generate",
        return_value=JobResult(
            request_id=request_id,
            request_result=expected_result,
        ),
    )

    request = GenerateRequest(prompt="test prompt", max_new_tokens=9, temperature=1.0)
    job = JobRequest(request_id=request_id, request=request)

    result_store = RequestStore()
    result_store.put(request_id, RequestRecord(status=RequestStatus.QUEUED))

    job_queue = JobQueue()
    job_queue.submit(job)

    process_one_job(job_queue, result_store)

    mock_generate.assert_called_once_with(job)

    assert job_queue.size() == 0
    record = result_store.get(request_id)
    assert record is not None
    assert record.status == RequestStatus.SUCCESS
    assert record.error is None
    assert record.result == expected_result


def test_process_one_job_failed(mocker):
    request_id = "mock_request_id"
    mock_generate = mocker.patch(
        "worker.inference_worker.run_generate",
        side_effect=RuntimeError("model failed"),
    )

    request = GenerateRequest(prompt="test prompt", max_new_tokens=9, temperature=1.0)
    job = JobRequest(request_id=request_id, request=request)

    result_store = RequestStore()
    result_store.put(request_id, RequestRecord(status=RequestStatus.QUEUED))

    job_queue = JobQueue()
    job_queue.submit(job)

    process_one_job(job_queue, result_store)

    mock_generate.assert_called_once_with(job)
    assert job_queue.size() == 0
    record = result_store.get(request_id)
    assert record is not None
    assert record.status == RequestStatus.FAILED
    assert record.error == "model failed"
    assert record.result is None

def test_process_batch_jobs_respects_max_batch_size(mocker):
    result_store = RequestStore()
    job_queue = JobQueue()
    for i in range(MAX_BATCH_SIZE + 2):
         request_id = f"mock_request_id{i}"
         request = GenerateRequest(prompt=f"test prompt{i}", max_new_tokens=9, temperature=1.0) 
         result_store.put(request_id, RequestRecord(status=RequestStatus.QUEUED))
         job = JobRequest(request_id=request_id, request=request)
         job_queue.submit(job)

    mock_generate_batch = mocker.patch(
        "worker.inference_worker.run_generate_batch",
        return_value=[],
    )
    
    process_batch_jobs(job_queue,result_store)
    mock_generate_batch.assert_called_once()
    batch = mock_generate_batch.call_args.args[0]
    assert len(batch) == MAX_BATCH_SIZE
    assert job_queue.size() == 2

def test_process_batch_jobs_processes_all_available_jobs(mocker):
    result_store = RequestStore()
    job_queue = JobQueue()
    for i in range(MAX_BATCH_SIZE - 1):
         request_id = f"mock_request_id{i}"
         request = GenerateRequest(prompt=f"test prompt{i}", max_new_tokens=9, temperature=1.0) 
         result_store.put(request_id, RequestRecord(status=RequestStatus.QUEUED))
         job = JobRequest(request_id=request_id, request=request)
         job_queue.submit(job)

    mock_generate_batch = mocker.patch(
        "worker.inference_worker.run_generate_batch",
        return_value=[],
    )
    
    process_batch_jobs(job_queue,result_store)
    mock_generate_batch.assert_called_once()
    batch = mock_generate_batch.call_args.args[0]
    assert len(batch) == MAX_BATCH_SIZE - 1
    assert job_queue.size() == 0

         

def test_process_batch_jobs_marks_all_jobs_failed_when_generator_raises(mocker):
    result_store = RequestStore()
    job_queue = JobQueue()
    for i in range(MAX_BATCH_SIZE):
         request_id = f"mock_request_id{i}"
         request = GenerateRequest(prompt=f"test prompt{i}", max_new_tokens=9, temperature=1.0) 
         result_store.put(request_id, RequestRecord(status=RequestStatus.QUEUED))
         job = JobRequest(request_id=request_id, request=request)
         job_queue.submit(job)

    mock_generate_batch = mocker.patch(
        "worker.inference_worker.run_generate_batch",
        side_effect=RuntimeError("model failed"),
    )
    process_batch_jobs(job_queue,result_store)
    mock_generate_batch.assert_called_once()
    assert job_queue.size() == 0
    for i in range(MAX_BATCH_SIZE):
        record = result_store.get(f"mock_request_id{i}")
        assert record is not None
        assert record.status == RequestStatus.FAILED
        assert record.error == "model failed"
        assert record.result is None

#todo add batch success



