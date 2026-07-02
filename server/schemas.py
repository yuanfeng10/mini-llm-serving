from pydantic import BaseModel, Field
#Pydantic is used for data validation and parsing in FastAPI.
# It allows us to define request and response schemas using Python classes, and ensures type safety automatically.

#Field in Pydantic is used to add validation rules and metadata to model fields, 
# such as constraints, default values, and descriptions.
from storage.result_store import RequestResult


class GenerateRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    max_new_tokens: int = Field(16, ge=1, le=256)
    temperature: float = Field(1.0, gt=0.0, le=2.0) #temperature = 控制随机性的参数


class GenerateResponse(BaseModel):
    output: str
    tokens_generated: int
    model_name: str

class QueueResponse(BaseModel):
    status: str
    prompt: str
    request_id: str

class ResultResponse(BaseModel):
    request_id: str
    status: str
    result: RequestResult | None = None
    error: str | None = None