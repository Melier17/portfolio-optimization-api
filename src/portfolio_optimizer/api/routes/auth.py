"""Registration and cookie-based session endpoints."""

import os
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Cookie, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from portfolio_optimizer.db.models import User
from portfolio_optimizer.services.auth import (
    create_session_token,
    hash_password,
    read_session_token,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["authentication"])
COOKIE_NAME = "aureon_session"
COOKIE_MAX_AGE = 30 * 60


class Credentials(BaseModel):
    """Validated registration or login credentials."""

    email: EmailStr
    password: Annotated[str, Field(min_length=12, max_length=128)]


class AccountResponse(BaseModel):
    """Public account details; never includes password hashes."""

    id: UUID
    email: EmailStr


def _repository(request: Request):
    factory = getattr(request.app.state, "session_factory", None)
    if factory is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Account services are not configured yet.",
        )
    return factory


def _secret() -> str:
    secret = os.getenv("AUTH_SECRET_KEY")
    if not secret or len(secret) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Account services are not configured yet.",
        )
    return secret


async def _current_user(request: Request, token: str | None) -> User:
    if not token:
        raise HTTPException(status_code=401, detail="Authentication required.")
    user_id = read_session_token(token, _secret())
    if user_id is None:
        raise HTTPException(status_code=401, detail="Session expired or invalid.")
    factory = _repository(request)
    async with factory() as session:
        user = await session.get(User, user_id)
        if user is None:
            raise HTTPException(status_code=401, detail="Account not found.")
        return user


@router.post("/register", response_model=AccountResponse, status_code=201)
async def register(credentials: Credentials, request: Request, response: Response) -> AccountResponse:
    """Create an account and establish a protected session."""
    factory = _repository(request)
    secret = _secret()
    normalized_email = str(credentials.email).strip().lower()
    async with factory() as session:
        user = User(email=normalized_email, password_hash=hash_password(credentials.password))
        session.add(user)
        try:
            await session.commit()
            await session.refresh(user)
        except IntegrityError as exc:
            await session.rollback()
            raise HTTPException(status_code=409, detail="An account with this email already exists.") from exc
        except SQLAlchemyError as exc:
            await session.rollback()
            raise HTTPException(status_code=503, detail="Account registration is temporarily unavailable.") from exc
    response.set_cookie(
        COOKIE_NAME,
        create_session_token(user.id, secret),
        max_age=COOKIE_MAX_AGE,
        httponly=True,
        secure=True,
        samesite="lax",
        path="/",
    )
    return AccountResponse(id=user.id, email=user.email)


@router.post("/login", response_model=AccountResponse)
async def login(credentials: Credentials, request: Request, response: Response) -> AccountResponse:
    """Verify credentials and establish a protected session."""
    factory = _repository(request)
    secret = _secret()
    normalized_email = str(credentials.email).strip().lower()
    async with factory() as session:
        user = await session.scalar(select(User).where(User.email == normalized_email))
        if user is None or not verify_password(credentials.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    response.set_cookie(
        COOKIE_NAME,
        create_session_token(user.id, secret),
        max_age=COOKIE_MAX_AGE,
        httponly=True,
        secure=True,
        samesite="lax",
        path="/",
    )
    return AccountResponse(id=user.id, email=user.email)


@router.get("/me", response_model=AccountResponse)
async def me(
    request: Request,
    token: Annotated[str | None, Cookie(alias=COOKIE_NAME)] = None,
) -> AccountResponse:
    """Return the currently authenticated account."""
    user = await _current_user(request, token)
    return AccountResponse(id=user.id, email=user.email)


@router.post("/logout", status_code=204)
async def logout(response: Response) -> Response:
    """Clear the browser session cookie."""
    response.delete_cookie(COOKIE_NAME, path="/", httponly=True, secure=True, samesite="lax")
    response.status_code = 204
    return response
