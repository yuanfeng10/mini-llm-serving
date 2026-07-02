# mini-llm-serving % uv run uvicorn server.app:app --reload(启动 HTTP server runtime+ 把 FastAPI app 挂进去)
# unicorn: ASGI web server => listen port,receive HTTP,run async loop,dispatch request
# http://127.0.0.1:8000/docs FastAPI 用 OpenAPI + Swagger UI 自动生成的一个网页
from fastapi import FastAPI, HTTPException  # 用fast api 创建一个web server
from server.schemas import GenerateRequest, QueueResponse, ResultResponse

# from worker.generator import run_generate # import 的时候 初始化了 _generator
from job_queue.req_queue import job_queue, JobRequest
from worker.inference_worker import worker_loop
from config import ENABLE_BATCHING
from uuid import uuid4
from storage.result_store import RequestStatus, RequestRecord, result_store
import time
import threading
from prometheus_client import make_asgi_app
from monitoring.metrics import GENERATE_REQUESTS_TOTAL, QUEUE_SIZE, POLL_REQUESTS_TOTAL

app = FastAPI(title="mini_llm_serving")  # 创建这个server

metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)

# 后台同时运行worker,主程序shut down 以后worker 也会shut down
# args=(ENABLE_BATCHING,) 这里by default args是tuple 但是必须要记得加上那个小逗号
threading.Thread(target=worker_loop, args=(ENABLE_BATCHING,), daemon=True).start()


# 如果有人访问 GET /health
# 就调用这个函数”
@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/generate")
def generate(req: GenerateRequest) -> QueueResponse:
    request_id = f"{int(time.time())}-{uuid4().hex[:8]}"
    new_job = JobRequest(request_id=request_id, request=req)
    # first create record and then put into queue to avoid race condition
    new_record = RequestRecord(status=RequestStatus.QUEUED)
    result_store.put(request_id, new_record)
    job_queue.submit(new_job)

    #increase counter
    GENERATE_REQUESTS_TOTAL.inc()
    QUEUE_SIZE.set(job_queue.size())

    return QueueResponse(
        status="queued",
        prompt=req.prompt,
        request_id=request_id,
    )


@app.get("/result/{request_id}")
def get_result(request_id: str) -> ResultResponse:
    result_record = result_store.get(request_id)
    if result_record is None:
        POLL_REQUESTS_TOTAL.labels(status="not_found").inc()
        raise HTTPException(status_code=404, detail="request_id not found")
    
    POLL_REQUESTS_TOTAL.labels(status=result_record.status.value.lower()).inc()
    return ResultResponse(
        request_id=request_id,
        status=result_record.status.value,
        result=result_record.result,
        error=result_record.error,
    )
