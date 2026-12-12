"""Tests for atomic optimization history persistence."""

import asyncio
from uuid import UUID

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import selectinload

from portfolio_optimizer.core.database import create_session_factory, normalize_database_url
from portfolio_optimizer.db.models import Base, OptimizationRun
from portfolio_optimizer.services.persistence import OptimizationRepository


def test_postgresql_urls_are_normalized_for_asyncpg() -> None:
    assert (
        normalize_database_url("postgres://user:pass@localhost/db")
        == "postgresql+asyncpg://user:pass@localhost/db"
    )
    assert (
        normalize_database_url("postgresql://user:pass@localhost/db")
        == "postgresql+asyncpg://user:pass@localhost/db"
    )


def test_optimization_and_allocations_are_persisted_together() -> None:
    async def scenario() -> None:
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        session_factory = create_session_factory(engine)
        repository = OptimizationRepository(session_factory)
        run_id = await repository.save_optimization(
            weights={"ASSET_A": 0.6, "ASSET_B": 0.4},
            expected_annual_return=0.12,
            annualized_volatility=0.08,
            risk_level=0.1,
            max_weight=0.6,
            observations=252,
        )

        assert isinstance(run_id, UUID)
        async with session_factory() as session:
            statement = (
                select(OptimizationRun)
                .options(selectinload(OptimizationRun.allocations))
                .where(OptimizationRun.id == run_id)
            )
            run = (await session.execute(statement)).scalar_one()
            assert run.status == "completed"
            assert run.observations == 252
            assert run.asset_count == 2
            assert run.annualization_days == 252
            assert {item.ticker: item.weight for item in run.allocations} == {
                "ASSET_A": pytest.approx(0.6),
                "ASSET_B": pytest.approx(0.4),
            }

        await engine.dispose()

    asyncio.run(scenario())


def test_failed_allocation_rolls_back_the_entire_run() -> None:
    async def scenario() -> None:
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

        session_factory = create_session_factory(engine)
        repository = OptimizationRepository(session_factory)
        with pytest.raises(IntegrityError):
            await repository.save_optimization(
                weights={"INVALID": -0.1},
                expected_annual_return=0.1,
                annualized_volatility=0.05,
                risk_level=0.1,
                max_weight=1.0,
                observations=100,
            )

        async with session_factory() as session:
            run_count = await session.scalar(
                select(func.count()).select_from(OptimizationRun)
            )
            assert run_count == 0

        await engine.dispose()

    asyncio.run(scenario())
