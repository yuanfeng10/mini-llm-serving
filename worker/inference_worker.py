from job_queue.req_queue import job_queue, JobQueue
from worker.generator import run_generate, run_generate_batch
from config import MAX_BATCH_SIZE, BATCH_TIMEOUT
from storage.result_store import RequestStatus, result_store, RequestStore
from queue import Empty
from monitoring.metrics import (
    JOB_COMPLETED_TOTAL,
    JOB_FAILURES_TOTAL,
    BATCH_SIZE,
    GENERATION_LATENCY_SECONDS,
    RUNNING_JOBS,
    QUEUE_SIZE,
    TOKENS_GENERATED_TOTAL,
    BATCH_GENERATION_LATENCY_SECONDS,
)
import time



def process_batch_jobs(
    job_queue: JobQueue = job_queue,
    result_store: RequestStore = result_store,
) -> None:
    batch = []
    first_job_req = job_queue.get()
    batch.append(first_job_req)
    result_store.update_status(first_job_req.request_id, RequestStatus.RUNNING)

    while len(batch) < MAX_BATCH_SIZE:
        try:
            # if not queue.empty():
            # item = queue.get() this is not atomic operation it is not multithread safe
            # queue.get() is a atomic operattion it include “check + wait + remove”
            # so we check first if queue is empty then we break instead of first check queue and then get
            job_request = job_queue.get(timeout=BATCH_TIMEOUT)
            batch.append(job_request)
            result_store.update_status(job_request.request_id, RequestStatus.RUNNING)
        except Empty:
            break
        
    QUEUE_SIZE.set(job_queue.size())
    RUNNING_JOBS.inc(len(batch))
    BATCH_SIZE.observe(len(batch))
    start = time.perf_counter()
    try:

        job_results = run_generate_batch(batch)

        for job_result in job_results:
            result_store.mark_success(job_result.request_id, job_result.request_result)
            JOB_COMPLETED_TOTAL.labels(status='success').inc()
            TOKENS_GENERATED_TOTAL.inc(job_result.request_result.tokens_generated)
        
        print(f"batch_size={len(batch)} request_ids={[job.request_id for job in batch]} status=success")
    except Exception as e:
        for job_request in batch:
            result_store.mark_failed(job_request.request_id, str(e))
            JOB_COMPLETED_TOTAL.labels(status='failed').inc()
            JOB_FAILURES_TOTAL.labels(error_type=type(e).__name__).inc()

        print(f"batch_size={len(batch)} request_ids={[job.request_id for job in batch]} status=failed error={str(e)}")
        # we don't throw exception here because we want the server  to keep working instead of stop because of one request failure
    finally:
        latency = time.perf_counter() - start
        BATCH_GENERATION_LATENCY_SECONDS.observe(latency)
        for _ in batch:
            job_queue.task_done()
            RUNNING_JOBS.dec()


def process_one_job(
    job_queue: JobQueue = job_queue,
    result_store: RequestStore = result_store,
) -> None:
    job_request = job_queue.get()
    QUEUE_SIZE.set(job_queue.size())

    result_store.update_status(job_request.request_id, RequestStatus.RUNNING)
    RUNNING_JOBS.inc()
    start = time.perf_counter()

    try:
        job_result = run_generate(job_request)
    
        result_store.mark_success(job_result.request_id, job_result.request_result)

        JOB_COMPLETED_TOTAL.labels(status='success').inc()
        TOKENS_GENERATED_TOTAL.inc(job_result.request_result.tokens_generated)

        print(f"request_ids={job_result.request_id} status=success")
    except Exception as e:
        result_store.mark_failed(job_request.request_id, str(e))

        JOB_COMPLETED_TOTAL.labels(status='failed').inc()
        JOB_FAILURES_TOTAL.labels(error_type=type(e).__name__).inc()

        print(f"request_ids={job_request.request_id} status=failed error={str(e)}")
        # we don't throw exception here because we want the server  to keep working instead of stop because of one request failure
    finally:
        latency = time.perf_counter() - start
        GENERATION_LATENCY_SECONDS.observe(latency)

        job_queue.task_done()
        RUNNING_JOBS.dec()
        


def worker_loop(enable_batching: bool) -> None:
    if enable_batching:
        while True:
            process_batch_jobs()

    else:
        while True:
            process_one_job()
