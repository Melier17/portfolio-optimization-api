"""Portfolio optimization HTTP endpoint."""

import os
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError

from portfolio_optimizer.core.config import MAX_UPLOAD_BYTES
from portfolio_optimizer.services.auth import read_session_token
from portfolio_optimizer.services.csv_ingestion import DataValidationError, load_returns_csv
from portfolio_optimizer.services.optimizer import OptimizationError, optimize_portfolio

router = APIRouter(tags=["portfolio"])


class OptimizationResponse(BaseModel):
    """Response contract required by the Fintual evaluation."""

    optimal_portfolio: dict[str, float]
    expected_annual_return: float
    annualized_volatility: float
    risk_level: float
    max_weight: float
    observations: int


@router.post(
    "/optimize-portfolio",
    response_model=OptimizationResponse,
    status_code=status.HTTP_200_OK,
    summary="Optimize a constrained investment portfolio",
)
async def optimize(
    request: Request,
    file: Annotated[UploadFile, File(description="CSV with daily decimal returns")],
    risk_level: Annotated[float, Form(gt=0, le=1)],
    max_weight: Annotated[float, Form(gt=0, le=1)],
) -> OptimizationResponse:
    """Build a long-only portfolio subject to an annualized volatility cap."""
    accepted_types = {"text/csv", "application/vnd.ms-excel", "application/octet-stream"}
    if file.content_type not in accepted_types:
        raise HTTPException(status_code=415, detail="Upload a CSV file.")

    max_bytes = MAX_UPLOAD_BYTES
    chunks: list[bytes] = []
    total_bytes = 0
    while chunk := await file.read(64 * 1024):
        total_bytes += len(chunk)
        if total_bytes > max_bytes:
            raise HTTPException(status_code=413, detail="CSV file exceeds the 5 MiB limit.")
        chunks.append(chunk)
    content = b"".join(chunks)

    try:
        returns = load_returns_csv(content)
        result = optimize_portfolio(returns, risk_level, max_weight)
    except DataValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except OptimizationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    repository = getattr(request.app.state, "optimization_repository", None)
    if repository is not None:
        try:
            token = request.cookies.get("aureon_session")
            secret = os.getenv("AUTH_SECRET_KEY", "")
            user_id = read_session_token(token, secret) if token and len(secret) >= 32 else None
            await repository.save_optimization(
                weights=result.weights,
                user_id=user_id,
                expected_annual_return=result.expected_annual_return,
                annualized_volatility=result.annualized_volatility,
                risk_level=risk_level,
                max_weight=max_weight,
                observations=len(returns),
            )
        except SQLAlchemyError as exc:
            raise HTTPException(
                status_code=503,
                detail="Optimization history is temporarily unavailable.",
            ) from exc

    return OptimizationResponse(
        optimal_portfolio=result.weights,
        expected_annual_return=result.expected_annual_return,
        annualized_volatility=result.annualized_volatility,
        risk_level=risk_level,
        max_weight=max_weight,
        observations=len(returns),
    )
