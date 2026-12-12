# PostgreSQL persistence design

## Status

Proposed design only. This document does not add a database dependency, provision infrastructure, change the API contract, or alter the deployed Render service.

## Goals

- Persist optimization executions and their resulting allocations.
- Preserve reproducibility through explicit model and configuration metadata.
- Keep the quantitative optimizer independent from HTTP and database concerns.
- Retain the existing `POST /optimize-portfolio` response contract.
- Make persistence optional during local development and explicit in deployed environments.

## Non-goals for the first persistence increment

- User accounts, authentication, or authorization.
- Storing uploaded CSV files or raw daily return histories.
- Background job queues or asynchronous optimization jobs.
- AI-generated explanations.
- Investment recommendations.

Authentication and ownership must be designed before storing user-linked portfolio information. Until then, the first increment should store only execution metadata and computed allocations, with no claim that records belong to an authenticated user.

## Proposed components

- PostgreSQL as the durable relational store.
- SQLAlchemy 2.x for typed ORM models and database access.
- Alembic for versioned schema migrations.
- An asynchronous SQLAlchemy engine/session for use from the existing async FastAPI routes.
- A dedicated repository/persistence layer; route handlers must not contain SQL statements.
- Environment-based configuration. No credentials or connection strings are committed to Git.

The runtime driver and migration driver should be selected and pinned as explicit project dependencies when implementation begins. Migrations must run as a deliberate release step, not automatically on every application startup.

## Initial data model

### `optimization_runs`

One row per completed optimization request.

| Column | Type | Notes |
|---|---|---|
| `id` | UUID | Primary key |
| `created_at` | timestamptz | Server-generated UTC timestamp |
| `status` | varchar | Initially completed; reserve failed only if failures are deliberately persisted |
| `risk_level` | numeric/double precision | Requested annualized volatility cap |
| `max_weight` | numeric/double precision | Requested per-asset cap |
| `expected_annual_return` | numeric/double precision | Computed metric |
| `annualized_volatility` | numeric/double precision | Computed metric |
| `observations` | integer | Number of input observations |
| `asset_count` | integer | Number of assets |
| `model_version` | varchar | Optimizer version identifier |
| `annualization_days` | integer | Currently 252 |
| `input_fingerprint` | varchar, nullable | Optional keyed digest; do not store raw input data |

### `optimization_allocations`

One row per asset allocation in a run.

| Column | Type | Notes |
|---|---|---|
| `run_id` | UUID | Foreign key to `optimization_runs.id` |
| `ticker` | varchar | Asset identifier from the CSV header |
| `weight` | numeric/double precision | Computed portfolio weight |

Use a composite primary key on (`run_id`, `ticker`). Add an index on `optimization_runs.created_at`. A database check constraint may enforce non-negative weights; the application and existing numerical tests remain responsible for the full-investment and configured upper-bound invariants.

## Data lifecycle and privacy

- Do not persist uploaded CSV bytes or daily return series in this increment.
- Do not log raw uploads, database credentials, or financial input data.
- Define retention and deletion requirements before production use.
- Restrict database network access to the application service and use TLS where supported.
- Use a least-privilege database role; migrations should use a separate privileged role if the hosting platform supports it.
- Keep secrets in Render environment variables or a managed secret store.
- Do not introduce a `users` table until authentication and authorization are in scope.

## API and transaction behavior

1. Validate the CSV and request parameters using the existing code path.
2. Run the optimizer and validate the result as today.
3. In one database transaction, insert the run and all allocation rows.
4. Commit only after all rows are written; roll back the entire operation on failure.
5. Return the existing response model unchanged, optionally adding a run identifier only in a separately reviewed API-contract change.

Persistence failure policy must be explicit. The initial implementation should fail the request with a controlled server error if durable storage is required but unavailable; it must never return a success response while silently losing a promised history record. Local tests may use an isolated test database or dependency override.

## Migration and deployment sequence

1. Add models, engine/session lifecycle, repository, and configuration behind tests.
2. Add Alembic and an initial migration; verify upgrade and downgrade behavior.
3. Add integration tests against PostgreSQL, including transaction rollback and allocation consistency.
4. Keep the existing in-memory optimizer tests and production smoke test.
5. Provision a database only after the application change is reviewed and the hosting cost/retention requirements are accepted.
6. Configure the connection string as a secret; never commit it.
7. Apply migrations as a controlled deployment step, then deploy the application.
8. Verify health, optimization response contract, and persisted run retrieval before declaring completion.

## Acceptance criteria

- Existing optimization behavior and response contract remain compatible.
- A successful optimization creates exactly one run and the expected allocation rows.
- Allocation rows are committed atomically with the run.
- Failed transactions leave no partial run.
- Database unavailability produces a controlled error and no false success.
- No raw CSV content or credentials are persisted or logged.
- CI covers unit tests, PostgreSQL integration tests, and migration checks.
- The deployed service is not changed until the migration and deployment plan is reviewed.

## Open decisions before implementation

- Hosting provider and monthly budget for PostgreSQL.
- Retention period for execution history.
- Whether the API remains anonymous or gains authentication.
- Whether the API response should expose a `run_id`.
- Whether database persistence is mandatory in all environments or configurable for local development.
