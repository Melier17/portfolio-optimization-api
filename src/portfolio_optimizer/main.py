"""ASGI application entry point."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from portfolio_optimizer import __version__
from portfolio_optimizer.api.middleware import RequestBodyLimitMiddleware
from portfolio_optimizer.api.routes.auth import router as auth_router
from portfolio_optimizer.api.routes.health import router as health_router
from portfolio_optimizer.api.routes.optimization import router as optimization_router
from portfolio_optimizer.core.config import MAX_REQUEST_BODY_BYTES
from portfolio_optimizer.core.database import create_database_engine, create_session_factory
from portfolio_optimizer.services.persistence import OptimizationRepository


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Initialize optional persistence resources and release them on shutdown."""
    database_url = os.getenv("DATABASE_URL")
    engine = None
    application.state.optimization_repository = None
    application.state.session_factory = None

    if database_url:
        engine = create_database_engine(database_url)
        try:
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
        except Exception:
            await engine.dispose()
            raise
        session_factory = create_session_factory(engine)
        application.state.session_factory = session_factory
        application.state.optimization_repository = OptimizationRepository(session_factory)

    try:
        yield
    finally:
        if engine is not None:
            await engine.dispose()


app = FastAPI(
    title="Portfolio Optimization API",
    description=(
        "Constrained portfolio optimization from historical daily asset returns.\n\n"
        "## AUREON Dashboard\n\n"
        "[Open the interactive financial dashboard][aureon-dashboard] "
        "to explore portfolio allocations, risk indicators, and performance analytics.\n\n"
        "[aureon-dashboard]: https://portfolio-optimizer-dashboard-v2.onrender.com\n\n"
        "This project is an engineering demonstration. Estimates rely on historical data "
        "and are not investment advice or guarantees of future performance."
    ),
    version=__version__,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(RequestBodyLimitMiddleware, max_body_bytes=MAX_REQUEST_BODY_BYTES)

app.include_router(health_router, prefix="/api/v1")
app.include_router(auth_router, prefix="/api/v1")

# The Fintual evaluation contract requires this exact unversioned path.
app.include_router(optimization_router)
# Keep the versioned route as a backwards-compatible alias.
app.include_router(optimization_router, prefix="/api/v1")
