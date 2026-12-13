"""Persistence operations for completed portfolio optimizations."""

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from portfolio_optimizer import __version__
from portfolio_optimizer.core.config import TRADING_DAYS_PER_YEAR
from portfolio_optimizer.db.models import OptimizationAllocation, OptimizationRun


class OptimizationRepository:
    """Store optimization metadata and allocations atomically."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def save_optimization(
        self,
        *,
        weights: dict[str, float],
        user_id: UUID | None = None,
        expected_annual_return: float,
        annualized_volatility: float,
        risk_level: float,
        max_weight: float,
        observations: int,
    ) -> UUID:
        """Insert one run and all its allocations in a single transaction."""
        run = OptimizationRun(
            user_id=user_id,
            risk_level=risk_level,
            max_weight=max_weight,
            expected_annual_return=expected_annual_return,
            annualized_volatility=annualized_volatility,
            observations=observations,
            asset_count=len(weights),
            model_version=__version__,
            annualization_days=TRADING_DAYS_PER_YEAR,
            allocations=[
                OptimizationAllocation(ticker=ticker, weight=weight)
                for ticker, weight in weights.items()
            ],
        )
        async with self._session_factory() as session:
            async with session.begin():
                session.add(run)
                await session.flush()
        return run.id
