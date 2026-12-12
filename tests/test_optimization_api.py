"""Integration tests for the optimization endpoint."""

import pytest
from fastapi.testclient import TestClient

from portfolio_optimizer.main import app

CSV = (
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


@pytest.fixture
def client():
    """Run each request inside the application lifespan."""
    with TestClient(app) as test_client:
        yield test_client


def _post_optimization(client: TestClient, path: str):
    return client.post(
        path,
        files={"file": ("returns.csv", CSV, "text/csv")},
        data={"risk_level": "1.0", "max_weight": "0.60"},
    )


def test_fintual_endpoint_returns_required_response_contract(client: TestClient) -> None:
    response = _post_optimization(client, "/optimize-portfolio")

    assert response.status_code == 200
    payload = response.json()
    assert "optimal_portfolio" in payload
    assert isinstance(payload["optimal_portfolio"], dict)
    assert set(payload["optimal_portfolio"]) == {"asset_a", "asset_b", "asset_c"}
    assert sum(payload["optimal_portfolio"].values()) == pytest.approx(1.0, abs=1e-6)
    assert all(0 <= weight <= 0.60 + 1e-6 for weight in payload["optimal_portfolio"].values())
    assert payload["annualized_volatility"] <= 1.0 + 1e-6
    assert "weights" not in payload


def test_versioned_optimization_alias_remains_available(client: TestClient) -> None:
    response = _post_optimization(client, "/api/v1/optimize-portfolio")

    assert response.status_code == 200
    assert "optimal_portfolio" in response.json()


def test_unsupported_upload_content_type_returns_415(client: TestClient) -> None:
    response = client.post(
        "/optimize-portfolio",
        files={"file": ("payload.bin", b"not a csv", "application/pdf")},
        data={"risk_level": "1.0", "max_weight": "0.60"},
    )

    assert response.status_code == 415
    assert response.json()["detail"] == "Upload a CSV file."


def test_upload_over_five_mib_returns_413(client: TestClient) -> None:
    oversized_csv = b"x" * (5 * 1024 * 1024 + 1)
    response = client.post(
        "/optimize-portfolio",
        files={"file": ("large.csv", oversized_csv, "text/csv")},
        data={"risk_level": "1.0", "max_weight": "0.60"},
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "CSV file exceeds the 5 MiB limit."


def test_invalid_csv_returns_422(client: TestClient) -> None:
    response = client.post(
        "/optimize-portfolio",
        files={"file": ("empty.csv", b"", "text/csv")},
        data={"risk_level": "1.0", "max_weight": "0.60"},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "The uploaded CSV is empty."
