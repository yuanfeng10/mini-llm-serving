from enum import Enum
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from typing import Optional
import threading


class RequestStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"

class RequestResult(BaseModel):
    output: str
    tokens_generated: int
    model_name: str

class RequestRecord(BaseModel):
    status: RequestStatus
    result: RequestResult | None = None
    error: str | None = None

    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    #todo handle update at
    # updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))



class RequestStore:
    def __init__(self, ):
        self.result_store: dict[str, RequestRecord] = {}
        self.lock = threading.Lock()
        
    def put(self, request_id: str, request_record:RequestRecord) -> None:
        with self.lock:
            self.result_store[request_id]  = request_record

    def get(self, request_id: str) -> RequestRecord | None:
        # TODO: add request expiration / TTL cleanup
        with self.lock: 
            record = self.result_store.get(request_id)
            if record is None:
                return None
            
            # Return a copy instead of the original object so that all updates
            # go through RequestStore methods (which are protected by locks).
            return RequestRecord(
                status=record.status,
                result=record.result,
                error=record.error,
            )
    
    def update_status(self, request_id: str, status: RequestStatus) -> None:
        #todo:limit the status in queueed and running not allow success/fail
        # TODO: validate legal state transitions
    # e.g. QUEUED -> RUNNING -> SUCCESS / FAILED
        with self.lock:
            self.result_store[request_id].status = status
    
    def mark_success(self, request_id: str, result: RequestResult) -> None:
        # TODO: emit metrics for latency and token count
        with self.lock:
            record = self.result_store[request_id]
            record.result = result
            record.status = RequestStatus.SUCCESS
            record.error = None
       
    def mark_failed(self, request_id: str, error: Optional[str]) -> None:
        # TODO: log failure reason for debugging
        with self.lock:
            record = self.result_store[request_id]
            record.status = RequestStatus.FAILED
            record.error = error
    
    def clear(self) -> None:
        with self.lock:
            self.result_store.clear()
        

result_store =  RequestStore()   #open create once when we initiated the server(this file is first imported) and will disappear if we kill the server

