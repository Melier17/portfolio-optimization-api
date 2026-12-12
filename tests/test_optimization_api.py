"""Integration tests for the optimization endpoint."""

import pytest
from fastapi.testclient import TestClient

from portfolio_optimizer.main import app

client = TestClient(app)


def test_optimization_endpoint_returns_valid_portfolio() -> None:
    csv = (
        "date,asset_a,asset_b,asset_c\n"
        "2025-01-01,0.010,0.004,0.006\n"
        "2025-01-02,-0.004,0.003,0.002\n"
        "2025-01-03,0.006,-0.002,0.004\n"
        "2025-01-04,0.002,0.005,-0.001\n"
        "2025-01-05,-0.003,0.002,0.003\n"
        "2025-01-06,0.008,0.001,0.005\n"
        "2025-01-07,0.001,-0.003,0.002\n"
        "2025-01-08,0.004,0.006,0.001\n"
    )
    response = client.post(
        "/api/v1/optimize-portfolio",
        files={"file": ("returns.csv", csv, "text/csv")},
        data={"risk_level": "1.0", "max_weight": "0.60"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert sum(payload["weights"].values()) == pytest.approx(1.0, abs=1e-6)
    assert payload["annualized_volatility"] <= 1.0 + 1e-6
