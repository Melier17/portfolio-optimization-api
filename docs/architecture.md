# Production architecture proposal

## Scope and principles

The API remains a stateless synchronous calculation service when `DATABASE_URL` is absent. An optional PostgreSQL persistence layer is now implemented for execution metadata and allocations; it does not store uploaded CSV files or raw return histories. Production database provisioning and connection are separate release steps. The HTTP contract and quantitative engine remain independent from persistence.

Goals: horizontal scaling, bounded resource consumption, reproducible model outputs, secure operations, and observable releases.

## Logical architecture

```mermaid
flowchart LR
    C[Client] --> E[CDN / WAF / TLS]
    E --> G[API Gateway / Rate Limits]
    G --> A[FastAPI service]
    A --> V[Validation and CSV ingestion]
    V --> O[Optimization engine]
    O --> P[Optional PostgreSQL repository]
    P --> R[JSON response]
    O --> R
    A -. telemetry .-> M[Logs, metrics, traces]
    A -. async jobs when needed .-> Q[Queue]
    Q --> W[Worker pool]
    W --> O
```

For the exercise and low traffic, calculations remain synchronous. If jobs become long-running or traffic becomes bursty, the API should enqueue work and return a job identifier; workers process the job and persist its state.

## Recommended components

| Concern | Technology | Rationale |
|---|---|---|
| API | FastAPI, Pydantic | Typed contracts, validation, OpenAPI |
| Quantitative engine | NumPy, Pandas, SciPy | Vectorized statistics and constrained optimization |
| Async workloads | Celery or Dramatiq with Redis | Isolate long calculations from HTTP workers |
| Execution persistence | PostgreSQL with SQLAlchemy and Alembic | Optional durable run metadata and asset allocations |
| Temporary files | S3-compatible object storage | Encrypted, lifecycle-managed storage when retention is required |
| Runtime | Docker on managed containers | Repeatable builds and horizontal scaling |
| Edge protection | Managed WAF/API gateway | TLS, request limits, rate limiting |
| Observability | OpenTelemetry plus managed telemetry | Correlated logs, metrics, and traces |
| CI/CD | GitHub Actions and container registry | Automated quality gates and immutable artifacts |

These are production proposals, not dependencies required by the MVP.

## Request lifecycle

1. Authenticate callers when private portfolios are supported.
2. Apply request-size, rate, and timeout limits at the edge.
3. Validate multipart fields and CSV schema.
4. Normalize dates and returns; reject missing, non-finite, or insufficient data.
5. Run the versioned optimization model with explicit constraints.
6. Validate weights, budget, risk cap, and numerical finiteness.
7. Return a stable JSON response with model metadata and a correlation ID.
8. Emit structured telemetry without logging raw uploaded return histories.

## Security and privacy

- Enforce HTTPS and least-privilege service identities.
- Store secrets in the platform secret manager, never in Git.
- Validate content and size; never trust a filename or MIME type alone.
- Set request timeouts, concurrency limits, and per-client rate limits.
- Keep uploads in memory or ephemeral storage for the shortest practical time.
- Encrypt required persisted data at rest and in transit; define retention and deletion policies.
- Do not log raw CSV contents, credentials, or personal financial information.
- Run dependency and container vulnerability scans in CI.

## Reliability and scalability

- Keep API instances stateless and scale horizontally.
- Introduce a worker queue only when latency or workload volume justifies asynchronous execution.
- Retry transient infrastructure failures only; deterministic validation failures should not be retried.
- Add health/readiness checks, graceful shutdown, and resource limits.
- Use Alembic migrations for the optional optimization-history schema; apply them as a controlled release step, never automatically at application startup.
- Monitor latency percentiles, request volume, 4xx/5xx rates, queue depth, worker utilization, and optimization failures.

## CI/CD and release strategy

1. On pull requests: lint, format, unit/integration tests, coverage, dependency audit, and Docker build.
2. On merge to protected main: build and publish a versioned container image.
3. Deploy to staging and run smoke tests against health and optimization endpoints.
4. Promote the same immutable image using rolling or blue/green deployment.
5. Verify health and latency/error dashboards; roll back automatically if release gates fail.
6. Tag releases and link deployment metadata to the source commit.

## Model governance

- Version the optimizer and its configuration.
- Record schema/model version, annualization convention, risk definition, and constraints with each result.
- Test invariants: weights sum to one, bounds hold, volatility stays under the cap, and outputs are finite.
- Evaluate sensitivity to historical windows and estimation error before real-world use.
- Disclose that historical mean-variance optimization is sensitive to input estimates and does not guarantee future performance.

## MVP versus production

Keep the assignment focused: one FastAPI service, validated CSV input, synchronous SciPy optimization, tests, Docker, and CI. The optional PostgreSQL layer stores only execution metadata and allocations when configured. Authentication, queue processing, object storage, and multi-region deployment remain deferred until product requirements and traffic justify them.
