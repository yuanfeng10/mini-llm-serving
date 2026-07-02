from prometheus_client import Counter, Gauge, Histogram


GENERATE_REQUESTS_TOTAL = Counter(
    "minillm_generate_requests_total",
    "Total number of generate requests submitted.",
)

POLL_REQUESTS_TOTAL = Counter(
    "minillm_poll_requests_total",
    "Total number of polling requests.",
    ["status"],
)

JOB_COMPLETED_TOTAL = Counter(
    "minillm_job_completed_total",
    "Total number of completed jobs.",
    ["status"],
)

JOB_FAILURES_TOTAL = Counter(
    "minillm_job_failures_total",
    "Total number of failed jobs.",
    ["error_type"],
)

QUEUE_SIZE = Gauge(
    "minillm_queue_size",
    "Current number of jobs waiting in the queue.",
)

RUNNING_JOBS = Gauge(
    "minillm_running_jobs",
    "Current number of jobs being processed.",
)

GENERATION_LATENCY_SECONDS = Histogram(
    "minillm_generation_latency_seconds",
    "Time spent generating model output.",
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10],
)

BATCH_GENERATION_LATENCY_SECONDS = Histogram(
    "minillm_batch_generation_latency_seconds",
    "Time spent generating batched model output.",
    buckets=[0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 5, 10],
)

BATCH_SIZE = Histogram(
    "minillm_batch_size",
    "Number of jobs processed in one batch.",
    buckets=[1, 2, 4, 8, 16],
)

TOKENS_GENERATED_TOTAL = Counter(
    "minillm_tokens_generated_total",
    "Total number of generated tokens.",
)

