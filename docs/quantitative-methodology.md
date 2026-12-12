# Quantitative methodology

## Purpose

The optimizer is a transparent mean-variance baseline. It maximizes estimated annualized arithmetic return while respecting a maximum annualized volatility, long-only allocations, a fully-invested budget, and a per-asset allocation cap.

This is a technical demonstration, not investment advice or a guarantee of future performance.

## Input data

The API accepts a wide-format CSV:

- Each row represents one observation date.
- Each asset is represented by one numeric column.
- Values are daily simple returns expressed as decimals (for example, `0.01` means 1%).
- The date/index column is used as the observation index and is not treated as an asset return.

The ingestion layer validates the uploaded data before optimization. Missing, non-numeric, non-finite, or insufficient observations are rejected. To bound CPU and memory use, an upload is limited to 5 MiB, 10,000 observations, and 100 assets. The optimizer enforces the row and asset limits independently, including when called without the HTTP/CSV layer.

## Annualization

The implementation assumes 252 trading days per year.

For daily asset return vector observations, the estimated annualized arithmetic mean vector is:

`mu_annual = 252 * mean(daily_returns)`

The annualized sample covariance matrix is:

`Sigma_annual = 252 * cov(daily_returns)`

For portfolio weights `w`, estimated annualized return is `mu_annual.T @ w` and annualized volatility is:

`sqrt(w.T @ Sigma_annual @ w)`

## Optimization problem

The objective is to maximize expected annualized arithmetic return:

`maximize mu_annual.T @ w`

Subject to:

- Full investment: `sum(w) = 1`.
- Long-only: `w_i >= 0`.
- Per-asset cap: `w_i <= max_weight`.
- Risk cap: `sqrt(w.T @ Sigma_annual @ w) <= risk_level`.

Both `risk_level` and `max_weight` are decimal inputs. For example, `risk_level=0.15` means a 15% annualized volatility limit and `max_weight=0.40` means no asset may exceed 40%.

The implementation validates the optimizer input independently of the CSV ingestion layer, including numeric, finite, multi-asset, and non-zero-variance requirements. It symmetrizes the estimated covariance matrix and checks that it is positive semidefinite within a relative numerical tolerance. Failures during covariance decomposition or numerical solver execution are converted into controlled optimization errors. Singular covariance matrices are not rejected automatically: perfectly correlated assets can produce a valid singular matrix, so the solver is tested against that case.

The implementation first solves a minimum-variance problem under the allocation constraints. This solution is then used as the starting point for the return-maximization problem with the additional volatility constraint. SciPy's SLSQP solver is used for both stages, and the returned minimum-risk allocation is checked before it is used as the second solver's starting point.

If the allocation cap makes full investment impossible, or the requested volatility is below the minimum achievable volatility, the API rejects the request rather than returning an invalid portfolio.

## Interpretation and limitations

- Historical sample means and covariances are estimates, not forecasts.
- The model uses variance as its risk measure; it does not model tail risk or drawdown directly.
- The baseline does not include transaction costs, taxes, liquidity, turnover constraints, or market impact.
- It assumes the uploaded observations are aligned and representative.
- Numerical optimization can be sensitive to data quality and estimation error.

Production use would require stronger data governance, model validation, stress testing, operational controls, and review by qualified investment and risk professionals.
