"""ASGI application entry point."""

from fastapi import FastAPI

from portfolio_optimizer import __version__
from portfolio_optimizer.api.middleware import RequestBodyLimitMiddleware
from portfolio_optimizer.api.routes.health import router as health_router
from portfolio_optimizer.api.routes.optimization import router as optimization_router
from portfolio_optimizer.core.config import MAX_REQUEST_BODY_BYTES

app = FastAPI(
    title="Portfolio Optimization API",
    description="Constrained portfolio optimization from historical daily asset returns.",
    version=__version__,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

app.add_middleware(RequestBodyLimitMiddleware, max_body_bytes=MAX_REQUEST_BODY_BYTES)

app.include_router(health_router, prefix="/api/v1")

# The Fintual evaluation contract requires this exact unversioned path.
app.include_router(optimization_router)
# Keep the versioned route as a backwards-compatible alias.
app.include_router(optimization_router, prefix="/api/v1")
