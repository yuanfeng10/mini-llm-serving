# mini-llm-serving

Toy LLM inference serving system. FastAPI + PyTorch (placeholder model). Python 3.11+, managed by `uv`.

## Run

```
# Start server (worker runs as daemon thread, batching enabled by default)
uv run uvicorn server.app:app --reload

# Run demo client (open a second terminal)
uv run python client.py
```

Server docs: `http://127.0.0.1:8000/docs`

## Config

Edit `config.py` — controls worker behavior:

| Key | Default | Effect |
|---|---|---|
| `ENABLE_BATCHING` | `True` | Batch vs. single-request processing |
| `MAX_BATCH_SIZE` | `4` | Max jobs collected per batch |
| `BATCH_TIMEOUT` | `0.01` | Seconds to wait for batch fill (skip-batch timeout) |

## Architecture

```
client → POST /generate → server (FastAPI)
                          ├─ result_store: status tracking (QUEUED → RUNNING → SUCCESS/FAILED)
                          └─ job_queue → worker_loop (daemon thread)
                                                ├─ batch mode: collect up to MAX_BATCH_SIZE in BATCH_TIMEOUT
                                                └─ generator.run_generate(batch) → ToyTextGenerator
```

| Module | Role |
|---|---|
| `server/app.py` | FastAPI entrypoint — creates `/generate` (async enqueue) and `/health` endpoints |
| `server/schemas.py` | Pydantic models for request/response |
| `job_queue/req_queue.py` | `Queue[JobRequest]` — in-memory blocking queue shared between server and worker |
| `worker/inference_worker.py` | `worker_loop()` — daemon thread consuming the queue, batch or single mode |
| `worker/generator.py` | Calls `ToyTextGenerator` to run generation; single and batch paths |
| `model/toy_model.py` | `ToyModel` (single `nn.Linear(8,8)`) + `ToyTextGenerator` (wraps model, returns placeholder text) |
| `storage/result_store.py` | In-memory dict tracking RequestRecord by request_id — status lifecycle and result storage |
| `config.py` | Tunable parameters above |

## Notes

- No test suite. This is a demo/educational project.
- No lint/typecheck configuration.
- `ToyTextGenerator.generate()` drops the tensor computation and returns a formatted string — the model is illustrative only.
- `result_store` is an in-memory `dict` with no TTL, concurrency protection, or persistence.
- `RequestStore.update_status()` skips state-transition validation (QUEUED→RUNNING enforced but no explicit guard).
