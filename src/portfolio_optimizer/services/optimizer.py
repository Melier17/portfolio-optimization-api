"""Constrained portfolio optimization using annualized mean and covariance."""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from portfolio_optimizer.core.config import TRADING_DAYS_PER_YEAR


class OptimizationError(RuntimeError):
    """Raised when no feasible portfolio can be computed."""


@dataclass(frozen=True)
class OptimizationResult:
    """Optimized allocation and portfolio statistics."""

    weights: dict[str, float]
    expected_annual_return: float
    annualized_volatility: float


def optimize_portfolio(
    returns: pd.DataFrame,
    risk_level: float,
    max_weight: float,
) -> OptimizationResult:
    """Maximize annualized expected arithmetic return under a volatility cap.

    risk_level is an annualized standard-deviation limit in decimal units.
    The portfolio is long-only, fully invested, and each asset is capped.
    """
    if not 0 < risk_level <= 1:
        raise ValueError("risk_level must be greater than 0 and at most 1.")
    if not 0 < max_weight <= 1:
        raise ValueError("max_weight must be greater than 0 and at most 1.")

    asset_count = returns.shape[1]
    if max_weight * asset_count < 1.0 - 1e-12:
        raise ValueError(
            "Infeasible allocation: max_weight multiplied by the number of assets "
            "must be at least 1."
        )

    mean_returns = returns.mean().to_numpy() * TRADING_DAYS_PER_YEAR
    covariance = returns.cov().to_numpy() * TRADING_DAYS_PER_YEAR
    covariance = (covariance + covariance.T) / 2.0

    if not np.isfinite(mean_returns).all() or not np.isfinite(covariance).all():
        raise OptimizationError("Historical data produced invalid model parameters.")

    def variance(weights: np.ndarray) -> float:
        return float(weights @ covariance @ weights)

    def volatility(weights: np.ndarray) -> float:
        return float(np.sqrt(max(variance(weights), 0.0)))

    bounds = [(0.0, max_weight)] * asset_count
    budget_constraint = {
        "type": "eq",
        "fun": lambda weights: float(np.sum(weights) - 1.0),
    }
    initial = np.full(asset_count, 1.0 / asset_count)

    # First find the minimum-variance allocation. This provides a feasible
    # starting point for the risk-constrained return maximization.
    minimum_variance = minimize(
        fun=variance,
        x0=initial,
        method="SLSQP",
        bounds=bounds,
        constraints=[budget_constraint],
        options={"maxiter": 2_000, "ftol": 1e-12},
    )
    if not minimum_variance.success:
        raise OptimizationError("Could not determine a feasible minimum-risk portfolio.")

    start = np.asarray(minimum_variance.x, dtype=float)
    if volatility(start) > risk_level + 1e-7:
        raise OptimizationError(
            "The requested risk limit is below the minimum achievable portfolio risk."
        )

    result = minimize(
        fun=lambda weights: -float(mean_returns @ weights),
        x0=start,
        method="SLSQP",
        bounds=bounds,
        constraints=[
            budget_constraint,
            {"type": "ineq", "fun": lambda weights: risk_level**2 - variance(weights)},
        ],
        options={"maxiter": 2_000, "ftol": 1e-12},
    )
    if not result.success:
        raise OptimizationError(
            "No feasible portfolio was found for the supplied risk limit and constraints."
        )

    weights_array = np.asarray(result.x, dtype=float)
    tolerance = 1e-7
    if (
        not np.isfinite(weights_array).all()
        or abs(float(weights_array.sum()) - 1.0) > tolerance
        or (weights_array < -tolerance).any()
        or (weights_array > max_weight + tolerance).any()
    ):
        raise OptimizationError("Optimizer returned weights outside the allocation constraints.")

    weights_array = np.maximum(weights_array, 0.0)
    weights_array /= weights_array.sum()
    if (weights_array > max_weight + tolerance).any():
        raise OptimizationError("Normalized weights exceed the per-asset allocation cap.")
    if volatility(weights_array) > risk_level + tolerance:
        raise OptimizationError("Optimizer returned a portfolio above the risk limit.")

    weights = {
        asset: float(weight)
        for asset, weight in zip(returns.columns, weights_array, strict=True)
    }
    return OptimizationResult(
        weights=weights,
        expected_annual_return=float(mean_returns @ weights_array),
        annualized_volatility=volatility(weights_array),
    )
