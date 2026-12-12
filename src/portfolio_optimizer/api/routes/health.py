"""Health check route."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Response model for the service health endpoint."""

    status: Literal["ok"]


@router.get("/health", response_model=HealthResponse, summary="Check service health")
def health_check() -> HealthResponse:
    """Return a lightweight liveness response."""
    return HealthResponse(status="ok")
