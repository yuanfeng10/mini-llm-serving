from queue import Queue, Empty
from pydantic import BaseModel
from server.schemas import GenerateRequest
from storage.result_store import RequestResult


class JobRequest(BaseModel):
    request_id: str
    request: GenerateRequest


class JobResult(BaseModel):
    request_id: str
    request_result: RequestResult


class JobQueue:
    def __init__(self):
        self._queue: Queue[JobRequest] = Queue()

    def submit(self, job: JobRequest) -> None:
        self._queue.put(job)

    def get(self, *, timeout: float | None = None) -> JobRequest:
        if timeout is None:
            return self._queue.get()
        return self._queue.get(timeout=timeout)

    def task_done(self) -> None:
        self._queue.task_done()

    def join(self) -> None:
        self._queue.join()

    def size(self) -> int:
        """Approximate queue size. Intended for metrics/testing only."""
        return self._queue.qsize()
    
    def clear(self) ->None:
        while True:
            try:
                self._queue.get_nowait()
            except Empty:
                break


job_queue = (
    JobQueue()
)  # open create once when we initiated the server and will disappear if we kill the server
