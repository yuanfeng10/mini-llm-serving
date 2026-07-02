# Mini LLM Serving

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Framework-green)
![Test Coverage](https://img.shields.io/badge/Test%20Coverage-95%25-brightgreen)

A minimal LLM inference serving system built with **FastAPI**.

This project focuses on the infrastructure behind LLM serving: asynchronous request handling, background worker execution, dynamic batching, thread-safe request lifecycle management, failure handling, and Prometheus-compatible observability. The current implementation uses a lightweight toy model so that the serving architecture remains the primary focus.

---

## Why This Project?

Modern LLM serving is not only about model inference. A real serving system also needs to handle request scheduling, batching, concurrency, state management, monitoring, and failure handling.

This project was built to understand the core architecture behind inference serving systems such as **vLLM**, **TensorRT-LLM**, and other production LLM serving frameworks through a simplified implementation from scratch.

---

## Features

* Asynchronous request submission
* Polling-based result retrieval
* Background worker execution
* Dynamic batching
* Thread-safe request queue
* Thread-safe result store
* Request lifecycle tracking
* Worker success and failure handling
* Prometheus-compatible metrics endpoint
* Concurrent client script for testing simultaneous requests
* Unit and integration tests
* 95% production-code test coverage
* Modular toy model backend

---

## Architecture

```mermaid
flowchart TD

Client -->|POST /generate| API[FastAPI Server]
API --> Store[Result Store]
API --> Queue[Job Queue]

Queue --> Worker[Background Worker]
Worker --> Batch[Dynamic Batching]
Batch --> Model[Toy Model]
Model --> Worker
Worker --> Store

Client -->|GET /result/request_id| API
API --> Store

API --> Metrics[Prometheus Metrics]
Worker --> Metrics
Client -->|GET /metrics/| Metrics
```

---

## Request Flow

```mermaid
sequenceDiagram

participant Client
participant API as FastAPI Server
participant Queue as Job Queue
participant Worker as Background Worker
participant Model as Toy Model
participant Store as Result Store
participant Metrics as Metrics Registry

Client->>API: POST /generate
API->>Store: create request record
API->>Queue: enqueue job
API->>Metrics: increment generate request counter
API-->>Client: return request_id

Worker->>Queue: fetch jobs
Worker->>Worker: form batch
Worker->>Store: mark requests RUNNING
Worker->>Model: run generation
Model-->>Worker: generated results
Worker->>Store: save results and mark SUCCESS
Worker->>Metrics: record latency, batch size, completed jobs, and generated tokens

Client->>API: GET /result/{request_id}
API->>Store: lookup request status/result
API->>Metrics: increment polling counter
API-->>Client: return status/result
```

---

## Request Lifecycle

```mermaid
stateDiagram-v2

[*] --> QUEUED
QUEUED --> RUNNING
RUNNING --> SUCCESS
RUNNING --> FAILED
SUCCESS --> [*]
FAILED --> [*]
```

Each request is assigned a unique request ID and progresses through a well-defined lifecycle.

---

## Project Structure

```text
mini-llm-serving/

├── config.py
├── client.py
├── job_queue/
│   ├── __init__.py
│   └── req_queue.py
├── model/
│   ├── __init__.py
│   └── toy_model.py
├── monitoring/
│   └── metrics.py
├── server/
│   ├── __init__.py
│   ├── app.py
│   └── schemas.py
├── storage/
│   ├── __init__.py
│   └── result_store.py
├── worker/
│   ├── __init__.py
│   ├── generator.py
│   └── inference_worker.py
├── tests/
│   ├── integration/
│   │   ├── test_generate_polling_flow.py
│   │   └── test_metrics.py
│   └── unit/
│       ├── test_req_queue.py
│       ├── test_result_store.py
│       └── test_worker.py
└── README.md
```

---

## Quick Start

### Install Dependencies

```bash
uv sync
```

### Start the Server

```bash
uv run uvicorn server.app:app --reload
```

The server starts at:

```text
http://127.0.0.1:8000
```

---

## API

### `POST /generate`

Submits a generation request.

Example:

```bash
curl -X POST http://127.0.0.1:8000/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "hello",
    "max_new_tokens": 16,
    "temperature": 0.8
  }'
```

Example response:

```json
{
  "request_id": "1783026836-a1b2c3d4"
}
```

---

### `GET /result/{request_id}`

Retrieves the status and result of a submitted request.

Example:

```bash
curl http://127.0.0.1:8000/result/1783026836-a1b2c3d4
```

Example response while processing:

```json
{
  "request_id": "1783026836-a1b2c3d4",
  "status": "running",
  "result": null,
  "error": null
}
```

Example response after completion:

```json
{
  "request_id": "1783026836-a1b2c3d4",
  "status": "success",
  "result": {
    "output": "hello ... [generated 16 tokens by toy model]",
    "tokens_generated": 16,
    "model_name": "toy-pytorch-model"
  },
  "error": null
}
```

---

### `GET /metrics/`

Exposes Prometheus-compatible metrics.

Example:

```bash
curl -s http://127.0.0.1:8000/metrics/ | grep minillm
```

Example metrics:

```text
minillm_generate_requests_total 10.0
minillm_poll_requests_total{status="success"} 10.0
minillm_poll_requests_total{status="running"} 2.0
minillm_job_completed_total{status="success"} 10.0
minillm_queue_size 0.0
minillm_running_jobs 0.0
minillm_batch_size_count 3.0
minillm_batch_size_sum 10.0
minillm_tokens_generated_total 160.0
```

---

## Observability

The service exposes Prometheus-compatible metrics at:

```text
GET /metrics/
```

Tracked metrics include:

* `minillm_generate_requests_total`: total number of generate requests submitted
* `minillm_poll_requests_total`: total number of polling requests, labeled by result status
* `minillm_job_completed_total`: total number of completed jobs, labeled by status
* `minillm_job_failures_total`: total number of failed jobs, labeled by error type
* `minillm_queue_size`: current number of jobs waiting in the queue
* `minillm_running_jobs`: current number of jobs being processed
* `minillm_generation_latency_seconds`: generation latency
* `minillm_batch_generation_latency_seconds`: batch generation latency
* `minillm_batch_size`: number of jobs processed in one batch
* `minillm_tokens_generated_total`: total number of generated tokens

These metrics help monitor throughput, error rate, queue backlog, batching behavior, and model serving latency.

---

## Concurrent Client Test

The project includes a simple client script that sends multiple requests concurrently to exercise the async request flow, polling behavior, batching logic, and metrics updates.

Run the server first:

```bash
uv run uvicorn server.app:app --reload
```

Then run the client script:

```bash
uv run python client.py
```

The client script starts 10 concurrent client threads. Each thread submits a generation request through `POST /generate`, polls `GET /result/{request_id}` until completion, and prints the final response.

This is useful for manually validating:

* concurrent request submission
* background worker processing
* dynamic batching behavior
* polling-based result retrieval
* metrics updates under concurrent traffic

After running the client script, inspect the metrics:

```bash
curl -s http://127.0.0.1:8000/metrics/ | grep minillm
```

---

## Testing

The project includes both unit tests and integration tests.

Covered areas include:

* request queue behavior
* result store state transitions
* worker success path
* worker failure path
* async generate and polling flow
* dynamic batching behavior
* metrics endpoint
* metrics counter updates

Run all tests:

```bash
uv run pytest
```

Run tests with production-code coverage:

```bash
uv run pytest \
  --cov=config \
  --cov=job_queue \
  --cov=model \
  --cov=monitoring \
  --cov=server \
  --cov=storage \
  --cov=worker \
  --cov-report=term-missing
```

Current production-code test coverage:

```text
TOTAL: 95%
```

---

## Engineering Highlights

### Asynchronous API

The API returns a request ID immediately after enqueueing a request instead of blocking until inference completes.

This separates request handling from model execution and keeps the HTTP layer responsive.

### Worker-Based Execution

Inference runs in a background worker rather than inside the request handler.

The worker pulls requests from the queue, forms batches, runs generation, and updates request states.

### Dynamic Batching

The worker accumulates requests within a short batching window before running inference.

This mirrors a key throughput optimization used in real LLM serving systems, where multiple requests are grouped together to improve hardware utilization.

### Thread-Safe State Management

The result store protects shared request state with locks, allowing safe access from both the FastAPI server and the worker thread.

### Failure Handling

If model generation fails, the worker marks the request as failed and records the error message.

Failure metrics are also updated so that failed jobs can be monitored.

### Observability

The service exposes Prometheus-compatible metrics for request count, polling count, job completion, job failure, queue size, running jobs, latency, batch size, and generated tokens.

This makes the system easier to debug and reason about under concurrent traffic.

### Decoupled Model Interface

The serving pipeline is independent from the underlying model implementation.

The toy model can be replaced with a real backend such as Hugging Face Transformers or vLLM without changing the overall serving architecture.

---

## Configuration

Example configuration:

```python
MAX_BATCH_SIZE = 4
BATCH_TIMEOUT = 0.01
CLIENT_POLL_REQUEST_TIME_OUT = 10
ENABLE_BATCH = True
```

* `MAX_BATCH_SIZE`: maximum number of requests processed in one batch
* `BATCH_TIMEOUT`: maximum wait time used to collect additional requests before running inference
* `CLIENT_POLL_REQUEST_TIME_OUT`: maximum time the client/test waits for a result
* `ENABLE_BATCH`: controls whether the worker uses batch processing or single-job processing

---

## Current Limitations

This project intentionally keeps the implementation lightweight.

Not yet included:

* streaming responses
* request cancellation
* authentication
* rate limiting
* Redis-backed queue/result storage
* request TTL cleanup
* multi-worker scheduling
* GPU inference
* distributed serving
* OpenAI-compatible API format

---

## Future Work

Possible extensions:

* replace the in-memory queue and result store with Redis
* support multiple worker processes
* add request TTL cleanup
* add request cancellation
* add streaming generation
* integrate vLLM as the inference backend
* add OpenAI-compatible API endpoints
* add rate limiting and authentication
* add benchmark/load testing with p50/p95 latency and throughput
* add Grafana dashboard for metrics visualization

---

## Tech Stack

* Python 3.11
* FastAPI
* Pydantic
* pytest
* pytest-cov
* prometheus-client
* threading
* queue.Queue

---

## Learning Goals

This project is designed to build a deeper understanding of AI infrastructure and LLM serving systems, especially:

* asynchronous request handling
* producer-consumer architecture
* dynamic batching
* request lifecycle management
* concurrency and synchronization
* failure handling
* observability
* serving system design

The goal is not to build a production-ready inference server, but to implement and understand the core serving patterns from first principles.
