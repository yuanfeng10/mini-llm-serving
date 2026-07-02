from model.toy_model import ToyTextGenerator
from storage.result_store import RequestResult
from job_queue.req_queue import JobRequest, JobResult

# 全局只初始化一次 非常重要
_generator = ToyTextGenerator()
# _表示这个变量是内部用的，不希望外部乱用


def run_generate(job_request: JobRequest) -> JobResult:
    request_id = job_request.request_id
    request = job_request.request
    max_new_tokens = request.max_new_tokens
    temperature = request.temperature

    output = _generator.generate(
        prompt=request.prompt,
        max_new_tokens=max_new_tokens,
        temperature=temperature,
    )

    request_result = RequestResult(
        output=output,
        tokens_generated=max_new_tokens,
        model_name=_generator.model_name,
    )
    return JobResult(request_id=request_id, request_result=request_result)


def run_generate_batch(batch_requests: list[JobRequest]) -> list[JobResult]:
    prompts = [job_req.request.prompt for job_req in batch_requests]
    max_new_tokens = [job_req.request.max_new_tokens for job_req in batch_requests]
    temperatures = [job_req.request.temperature for job_req in batch_requests]

    outputs = _generator.generate_batch(
        prompts=prompts,
        max_new_tokens=max_new_tokens,
        temperature=temperatures,
    )
    job_results = []
    for output, job_req in zip(outputs, batch_requests):
        request_result = RequestResult(
            output=output,
            tokens_generated=job_req.request.max_new_tokens,
            model_name=_generator.model_name,
        )
        job_result = JobResult(
            request_id=job_req.request_id, request_result=request_result
        )
        job_results.append(job_result)

    return job_results
