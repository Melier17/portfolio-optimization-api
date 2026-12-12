"""Tests for the quantitative optimization engine."""

import numpy as np
import pandas as pd
import pytest

from portfolio_optimizer.services.optimizer import optimize_portfolio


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
