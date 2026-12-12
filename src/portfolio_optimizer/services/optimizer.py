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

    risk_level is an annualized standard-deviation limit in decimal units
    (0.15 means 15%). The portfolio is long-only, fully invested, and each
    asset is capped at max_weight.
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

    def risk_constraint(weights: np.ndarray) -> float:
        return risk_level**2 - variance(weights)

    initial = np.full(asset_count, 1.0 / asset_count)
    bounds = [(0.0, max_weight)] * asset_count
    constraints = [
        {"type": "eq", "fun": lambda weights: float(np.sum(weights) - 1.0)},
        {"type": "ineq", "fun": risk_constraint},
    ]

    result = minimize(
        fun=lambda weights: -float(mean_returns @ weights),
        x0=initial,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 2_000, "ftol": 1e-12},
    )

    if not result.success:
        raise OptimizationError(
            "No feasible portfolio was found for the supplied risk limit and constraints."
        )

    weights_array = np.clip(result.x, 0.0, max_weight)
    weights_array = weights_array / weights_array.sum()

    if volatility(weights_array) > risk_level + 1e-7:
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
