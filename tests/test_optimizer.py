"""Tests for the quantitative optimization engine."""

import numpy as np
import pandas as pd
import pytest

from portfolio_optimizer.core.config import MAX_ASSETS, MAX_OBSERVATIONS
from portfolio_optimizer.services import optimizer
from portfolio_optimizer.services.optimizer import OptimizationError, optimize_portfolio


@pytest.fixture
def returns() -> pd.DataFrame:
    rng = np.random.default_rng(42)
    data = rng.normal(
        loc=[0.0005, 0.0007, 0.0003],
        scale=[0.008, 0.012, 0.006],
        size=(500, 3),
    )
    return pd.DataFrame(data, columns=["asset_a", "asset_b", "asset_c"])


def test_optimizer_respects_allocation_and_risk_constraints(
    returns: pd.DataFrame,
) -> None:
    result = optimize_portfolio(returns, risk_level=0.30, max_weight=0.60)
    assert sum(result.weights.values()) == pytest.approx(1.0, abs=1e-7)
    assert all(0 <= weight <= 0.60 + 1e-7 for weight in result.weights.values())
    assert result.annualized_volatility <= 0.30 + 1e-7
    assert np.isfinite(result.expected_annual_return)


def test_rejects_infeasible_max_weight(returns: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="Infeasible allocation"):
        optimize_portfolio(returns, risk_level=0.30, max_weight=0.20)


def test_rejects_invalid_risk_level(returns: pd.DataFrame) -> None:
    with pytest.raises(ValueError, match="risk_level"):
        optimize_portfolio(returns, risk_level=0, max_weight=0.60)


def test_reports_risk_limit_below_minimum_achievable_risk(
    returns: pd.DataFrame,
) -> None:
    with pytest.raises(OptimizationError, match="minimum achievable"):
        optimize_portfolio(returns, risk_level=1e-6, max_weight=0.60)


def test_minimum_variance_start_can_find_low_risk_portfolio() -> None:
    rng = np.random.default_rng(7)
    common = rng.normal(0.0003, 0.01, 500)
    noise = rng.normal(0, 0.0001, 500)
    frame = pd.DataFrame({"asset_a": common + noise, "asset_b": -common + noise})

    result = optimize_portfolio(frame, risk_level=0.01, max_weight=0.60)

    assert result.annualized_volatility <= 0.01 + 1e-7
    assert sum(result.weights.values()) == pytest.approx(1.0, abs=1e-7)


def test_accepts_singular_covariance_from_identical_assets() -> None:
    rng = np.random.default_rng(19)
    asset_returns = rng.normal(0.0004, 0.008, 300)
    frame = pd.DataFrame({"asset_a": asset_returns, "asset_b": asset_returns})

    result = optimize_portfolio(frame, risk_level=0.20, max_weight=0.60)

    assert result.annualized_volatility == pytest.approx(
        np.std(asset_returns, ddof=1) * np.sqrt(252),
        rel=1e-5,
    )
    assert sum(result.weights.values()) == pytest.approx(1.0, abs=1e-7)


def test_rejects_optimizer_input_with_too_many_observations() -> None:
    frame = pd.DataFrame(
        {
            "asset_a": np.linspace(0.001, 0.01, MAX_OBSERVATIONS + 1),
            "asset_b": np.linspace(0.002, 0.02, MAX_OBSERVATIONS + 1),
        }
    )

    with pytest.raises(OptimizationError, match="observations"):
        optimize_portfolio(frame, risk_level=0.30, max_weight=0.60)


def test_rejects_optimizer_input_with_too_many_assets() -> None:
    frame = pd.DataFrame(
        np.tile(np.arange(1, MAX_ASSETS + 2, dtype=float), (2, 1)),
        columns=[f"asset_{index}" for index in range(MAX_ASSETS + 1)],
    )

    with pytest.raises(OptimizationError, match="assets"):
        optimize_portfolio(frame, risk_level=0.30, max_weight=0.01)


def test_wraps_covariance_eigendecomposition_failure(
    returns: pd.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_eigendecomposition(_matrix: np.ndarray) -> np.ndarray:
        raise np.linalg.LinAlgError("synthetic decomposition failure")

    monkeypatch.setattr(optimizer.np.linalg, "eigvalsh", fail_eigendecomposition)

    with pytest.raises(OptimizationError, match="covariance matrix stability"):
        optimize_portfolio(returns, risk_level=0.30, max_weight=0.60)


def test_wraps_minimum_variance_solver_failure(
    returns: pd.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fail_solver(*_args: object, **_kwargs: object) -> object:
        raise np.linalg.LinAlgError("synthetic solver failure")

    monkeypatch.setattr(optimizer, "minimize", fail_solver)

    with pytest.raises(OptimizationError, match="Minimum-risk solver failed"):
        optimize_portfolio(returns, risk_level=0.30, max_weight=0.60)


@pytest.mark.parametrize(
    "frame",
    [
        pd.DataFrame({"asset_a": [0.01]}),
        pd.DataFrame({"asset_a": [0.01, 0.02]}),
        pd.DataFrame({"asset_a": [0.01, 0.02], "asset_b": [0.02, np.nan]}),
        pd.DataFrame({"asset_a": [0.01, 0.02], "asset_b": [0.02, np.inf]}),
        pd.DataFrame({"asset_a": [0.01, 0.01], "asset_b": [0.02, 0.03]}),
    ],
)
def test_rejects_invalid_optimizer_input(frame: pd.DataFrame) -> None:
    with pytest.raises(OptimizationError):
        optimize_portfolio(frame, risk_level=0.30, max_weight=0.60)
