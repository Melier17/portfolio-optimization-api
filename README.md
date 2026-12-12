# Portfolio Optimization API

A Python REST API for constructing constrained investment portfolios from historical daily asset returns.

> **Status:** Initial foundation. The optimization endpoint and deployment are not implemented yet.

## Objective

Implement the technical exercise as a maintainable service that accepts a CSV of daily asset returns, a maximum risk level, and a maximum per-asset allocation, then returns an optimized portfolio as JSON.

The service is an engineering demonstration. It is not investment advice and must not be used as the sole basis for real financial decisions.

## Planned capabilities

- Multipart CSV ingestion with strict schema and data validation.
- Explicitly documented risk metric and optimization objective.
- Long-only portfolio weights with per-asset and fully-invested constraints.
- Deterministic optimization behavior and meaningful failure responses.
- Automated unit, integration, and API tests.
- Containerized execution and continuous integration.

## Technology

- Python 3.11+
- FastAPI and Pydantic
- NumPy, Pandas, and SciPy
- Pytest and Ruff
- Docker and GitHub Actions

## Architecture

The codebase follows a src layout and separates HTTP concerns, validation, data ingestion, and quantitative optimization:

    src/portfolio_optimizer/
    ├── api/              # HTTP routes and API composition
    ├── core/             # Application configuration
    ├── schemas/          # Request/response contracts
    ├── services/         # CSV processing and optimization
    └── main.py           # ASGI application
    tests/
    docs/

## Local development

Create and activate a virtual environment, then install the project with development dependencies:

    python -m venv .venv
    # macOS/Linux
    source .venv/bin/activate
    # Windows PowerShell
    # .venv\Scripts\Activate.ps1

    python -m pip install --upgrade pip
    python -m pip install -e ".[dev]"
    uvicorn portfolio_optimizer.main:app --reload

The API documentation will be available at /docs while the development server is running.

Run the checks:

    ruff check .
    ruff format --check .
    pytest

## API contract

The target endpoint from the exercise is:

- POST /api/v1/optimize-portfolio
- Content type: multipart/form-data
- Fields: file, risk_level, max_weight

The exact interpretation and units of risk_level will be specified in the quantitative methodology before the optimizer is implemented.

## Engineering decisions

1. Separation of concerns: HTTP handlers will orchestrate services, not contain financial calculations.
2. Explicit mathematical assumptions: return frequency, annualization, risk measure, and constraints will be documented and tested.
3. Input validation at the boundary: malformed, non-finite, or insufficient data must fail with actionable errors.
4. Reproducibility: the same valid input and configuration should produce stable results within numerical tolerances.
5. No unsupported claims: deployment, performance, and test coverage will only be reported after they are verified.

## License

MIT. See LICENSE once the license file is added.
