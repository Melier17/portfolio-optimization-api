"""Integration tests for account registration, sessions, and private history."""

import asyncio
import os
from collections.abc import Iterator
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine

from portfolio_optimizer.api.routes.auth import router as auth_router
from portfolio_optimizer.core.database import create_session_factory
from portfolio_optimizer.db.models import Base
from portfolio_optimizer.services.auth import (
    create_session_token,
    hash_password,
    read_session_token,
    verify_password,
)
from portfolio_optimizer.services.persistence import OptimizationRepository


@pytest.fixture
def account_client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Provide an isolated SQLite-backed account API for each test."""
    async def setup_database():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        return engine, create_session_factory(engine)

    engine, session_factory = asyncio.run(setup_database())
    app = FastAPI()
    app.include_router(auth_router, prefix="/api/v1")
    app.state.session_factory = session_factory
    monkeypatch.setenv("AUTH_SECRET_KEY", "test-secret-key-with-at-least-32-characters")
    with TestClient(app, base_url="https://testserver") as client:
        yield client
    asyncio.run(engine.dispose())


def test_password_hashing_and_session_token_validation() -> None:
    password = "a-unique-test-password-123"
    password_hash = hash_password(password)

    assert password_hash != password
    assert verify_password(password, password_hash)
    assert not verify_password("different-password", password_hash)

    user_id = UUID("7a2f0a3c-1e3a-4e6a-8a2c-2b1f8d5e9c10")
    token = create_session_token(user_id, "test-secret-key-with-at-least-32-characters")
    assert read_session_token(
        token, "test-secret-key-with-at-least-32-characters"
    ) == user_id
    assert read_session_token(token, "a-different-secret-key-with-at-least-32-characters") is None
    assert read_session_token("not-a-jwt", "test-secret-key-with-at-least-32-characters") is None


def test_registration_login_current_account_and_logout(account_client: TestClient) -> None:
    credentials = {"email": "Person@example.com", "password": "a-unique-test-password-123"}

    registered = account_client.post("/api/v1/auth/register", json=credentials)
    assert registered.status_code == 201
    account = registered.json()
    assert account["email"] == "Person@example.com"
    assert account["id"]
    assert "aureon_session" in account_client.cookies

    current = account_client.get("/api/v1/auth/me")
    assert current.status_code == 200
    assert current.json() == account

    duplicate = account_client.post("/api/v1/auth/register", json=credentials)
    assert duplicate.status_code == 409

    account_client.post("/api/v1/auth/logout")
    assert account_client.get("/api/v1/auth/me").status_code == 401

    login = account_client.post("/api/v1/auth/login", json=credentials)
    assert login.status_code == 200
    assert login.json() == account

    bad_login = account_client.post(
        "/api/v1/auth/login",
        json={"email": credentials["email"], "password": "wrong-password-123"},
    )
    assert bad_login.status_code == 401


def test_history_is_private_to_the_authenticated_account(account_client: TestClient) -> None:
    repository = OptimizationRepository(account_client.app.state.session_factory)

    first = account_client.post(
        "/api/v1/auth/register",
        json={"email": "first@example.com", "password": "first-unique-password-123"},
    )
    assert first.status_code == 201
    first_id = UUID(first.json()["id"])

    account_client.post("/api/v1/auth/logout")
    second = account_client.post(
        "/api/v1/auth/register",
        json={"email": "second@example.com", "password": "second-unique-password-123"},
    )
    assert second.status_code == 201
    second_id = UUID(second.json()["id"])

    async def save_runs() -> None:
        await repository.save_optimization(
            weights={"ASSET_A": 1.0},
            user_id=first_id,
            expected_annual_return=0.12,
            annualized_volatility=0.08,
            risk_level=0.1,
            max_weight=1.0,
            observations=252,
        )
        await repository.save_optimization(
            weights={"ASSET_B": 1.0},
            user_id=second_id,
            expected_annual_return=0.20,
            annualized_volatility=0.10,
            risk_level=0.2,
            max_weight=1.0,
            observations=252,
        )

    asyncio.run(save_runs())

    history = account_client.get("/api/v1/auth/history")
    assert history.status_code == 200
    assert len(history.json()) == 1
    assert history.json()[0]["allocations"][0]["ticker"] == "ASSET_B"

    account_client.post("/api/v1/auth/logout")
    assert account_client.get("/api/v1/auth/history").status_code == 401


def test_registration_rejects_short_password(account_client: TestClient) -> None:
    response = account_client.post(
        "/api/v1/auth/register",
        json={"email": "short@example.com", "password": "too-short"},
    )
    assert response.status_code == 422
