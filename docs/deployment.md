# Deployment guide

## Render (Blueprint)

The repository includes a `render.yaml` blueprint for a Python web service.

1. Sign in to Render and choose **New → Blueprint**.
2. Connect the GitHub account that owns `Melier17/portfolio-optimization-api`.
3. Select this repository and the `main` branch.
4. Review the service settings from `render.yaml` and create the service.
5. Wait for the build and deployment to finish.
6. Open the service URL and verify `/api/v1/health` returns a healthy response.
7. Open `/docs` to verify the interactive OpenAPI documentation is reachable.

The blueprint currently disables automatic deploys. This allows deployments to be reviewed and triggered deliberately from the Render dashboard.

The free plan may have cold starts or availability limitations. It is suitable for a demonstration, not a production availability commitment.

## Upload request limits

The API limits an uploaded CSV file to 5 MiB and independently caps the complete HTTP request body at 5 MiB plus 64 KiB for multipart framing and form fields. The ASGI middleware enforces the request-body cap while streaming, including requests that do not provide a `Content-Length` header. Deployments behind another proxy should also configure a compatible request-body limit at that edge.

## Optional PostgreSQL persistence

The application supports PostgreSQL through the `DATABASE_URL` environment variable. The current Render service has no database attached and remains in stateless mode until a database is separately provisioned and approved.

For an environment with a configured database:

1. Store the connection string as a protected environment secret; never commit it.
2. Apply the Alembic migration with `alembic upgrade head` as a controlled release step.
3. Verify the migration revision with `alembic current` and check the service logs for a successful database connection.
4. Deploy the application only after the schema is ready.
5. Submit a test optimization and verify the run and allocation rows are committed together.

Migrations are intentionally not executed during application startup. Do not enable persistence in production until database cost, network access, credentials, backup, and retention requirements have been reviewed.

## Docker

Build and run the container locally:

```bash
docker build -t portfolio-optimization-api .
docker run --rm -p 8000:8000 portfolio-optimization-api
```

The container listens on the `PORT` environment variable when provided, or port 8000 by default.

## Pre-submission verification

- [ ] GitHub Actions checks pass on the latest `main` commit.
- [ ] Render deployment completes successfully.
- [ ] `GET /api/v1/health` responds successfully on the public service URL.
- [ ] `/docs` is reachable.
- [ ] A valid CSV request returns a portfolio response.
- [ ] Invalid CSV and infeasible constraints return a client error.
- [ ] The public deployment URL is added to the README.

Do not publish credentials, API keys, private financial data, or environment secrets in the repository.
