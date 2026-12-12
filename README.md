# Portfolio Optimization API

A Python REST API that builds constrained portfolios from historical daily asset returns.

**Project status:** Core API, automated tests, CI, container definition, and deployment blueprint are implemented. A public deployment URL is not yet configured.

## What it does

The service accepts a CSV of daily asset returns plus two constraints, then returns an optimized long-only portfolio as JSON.

- Maximizes estimated annualized arithmetic return.
- Enforces a maximum annualized volatility.
- Enforces full investment and a maximum weight per asset.
- Rejects malformed data and infeasible constraints.

This is an engineering demonstration, not investment advice or a guarantee of future performance.

## Technology

- Python 3.11+
- FastAPI and Pydantic
- NumPy, Pandas, and SciPy
- Pytest and Ruff
- Docker and GitHub Actions

## Project structure

```text
src/portfolio_optimizer/
├── api/routes/       # HTTP endpoints
├── core/             # Shared configuration
├── services/         # CSV ingestion and quantitative optimizer
└── main.py           # ASGI application
tests/                # Unit and API tests
docs/                 # Methodology and production architecture
```

## Run locally

Create a virtual environment, activate it, and install the project with development dependencies:

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell
# .venv\\Scripts\\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
uvicorn portfolio_optimizer.main:app --reload
```

Open `http://localhost:8000/docs` for the interactive API documentation.

Run quality checks:

```bash
ruff check .
ruff format --check .
pytest --cov=portfolio_optimizer --cov-report=term-missing
```

## API contract

### Fintual portfolio optimization endpoint

**Required path:** `POST /optimize-portfolio`

Content type: `multipart/form-data`

| Field | Type | Description |
|---|---|---|
| `file` | CSV upload | Daily simple returns in wide format, as decimal values |
| `risk_level` | Decimal | Maximum annualized volatility; `0.15` means 15% |
| `max_weight` | Decimal | Maximum weight per asset; `0.40` means 40% |

Example:

```bash
curl -X POST "http://localhost:8000/optimize-portfolio" \\
  -F "file=@returns.csv;type=text/csv" \\
  -F "risk_level=0.20" \\
  -F "max_weight=0.40"
```

The response includes the required `optimal_portfolio` object, where each ticker is a key and its portfolio weight is the numeric value:

```json
{
  "optimal_portfolio": {
    "ASSET_A": 0.6,
    "ASSET_B": 0.4
  },
  "expected_annual_return": 0.12,
  "annualized_volatility": 0.15,
  "risk_level": 0.20,
  "max_weight": 0.60,
  "observations": 252
}
```

The numeric values above illustrate the response shape only; they are not a fixed optimizer result.

The legacy versioned alias `POST /api/v1/optimize-portfolio` is also retained. The health check remains at `GET /api/v1/health`.

Invalid input or infeasible constraints return a client error. The upload limit is 5 MiB. See [quantitative methodology](docs/quantitative-methodology.md) for assumptions and limitations.

## Deployment

A Render blueprint is provided in `render.yaml`. Deployment still requires creating/connecting a Render service from the repository and confirming the resulting public URL. See [deployment guide](docs/deployment.md).

A Docker image can also be built and run:

```bash
docker build -t portfolio-optimization-api .
docker run --rm -p 8000:8000 portfolio-optimization-api
```

## Production architecture

The production-oriented architecture, including API gateway, stateless application instances, asynchronous processing options, persistence, observability, CI/CD, and security considerations, is documented in [architecture.md](docs/architecture.md).

## License

MIT. See [LICENSE](LICENSE).
