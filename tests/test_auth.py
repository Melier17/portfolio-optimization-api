"""Integration tests for account registration, sessions, and private history."""

from collections.abc import Iterator
from contextlib import asynccontextmanager
from uuid import UUID

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine

from portfolio_optimizer.api.routes.auth import router as auth_router
from portfolio_optimizer.api.routes.optimization import router as optimization_router
from portfolio_optimizer.core.database import create_session_factory
from portfolio_optimizer.db.models import Base
from portfolio_optimizer.services.auth import (
    create_session_token,
    hash_password,
    read_session_token,
    verify_password,
)
from portfolio_optimizer.services.persistence import OptimizationRepository

CSV_ROWS = (
    "date,{a},{b},{c}\n"
    "2025-01-01,0.010,0.004,0.006\n"
    "2025-01-02,-0.004,0.003,0.002\n"
    "2025-01-03,0.006,-0.002,0.004\n"
    "2025-01-04,0.002,0.005,-0.001\n"
    "2025-01-05,-0.003,0.002,0.003\n"
    "2025-01-06,0.008,0.001,0.005\n"
    "2025-01-07,0.001,-0.003,0.002\n"
    "2025-01-08,0.004,0.006,0.001\n"
)


@pytest.fixture
def account_client(monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    """Provide an isolated SQLite-backed account API for each test."""

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        session_factory = create_session_factory(engine)
        app.state.session_factory = session_factory
        app.state.optimization_repository = OptimizationRepository(session_factory)
        yield
        await engine.dispose()

    app = FastAPI(lifespan=lifespan)
    app.include_router(auth_router, prefix="/api/v1")
    app.include_router(optimization_router)
    monkeypatch.setenv("AUTH_SECRET_KEY", "test-secret-key-with-at-least-32-characters")
    with TestClient(
        app,
        base_url="https://testserver",
        headers={"Origin": "https://testserver"},
    ) as client:
        yield client


def test_password_hashing_and_session_token_validation() -> None:
    password = "a-unique-test-password-123"
    password_hash = hash_password(password)

    assert password_hash != password
    assert verify_password(password, password_hash)
    assert not verify_password("different-password", password_hash)

    user_id = UUID("7a2f0a3c-1e3a-4e6a-8a2c-2b1f8d5e9c10")
    token = create_session_token(user_id, "test-secret-key-with-at-least-32-characters")
    assert read_session_token(token, "test-secret-key-with-at-least-32-characters") == user_id
    assert read_session_token(token, "a-different-secret-key-with-at-least-32-characters") is None
    assert read_session_token("not-a-jwt", "test-secret-key-with-at-least-32-characters") is None


def test_registration_login_current_account_and_logout(account_client: TestClient) -> None:
    credentials = {"email": "Person@example.com", "password": "a-unique-test-password-123"}

    registered = account_client.post("/api/v1/auth/register", json=credentials)
    assert registered.status_code == 201
    account = registered.json()
    assert account["email"] == "person@example.com"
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


def _optimize(client: TestClient, prefix: str) -> None:
    csv_data = CSV_ROWS.format(a=f"{prefix}_A", b=f"{prefix}_B", c=f"{prefix}_C")
    response = client.post(
        "/optimize-portfolio",
        files={"file": ("returns.csv", csv_data, "text/csv")},
        data={"risk_level": "1.0", "max_weight": "1.0"},
    )
    assert response.status_code == 200


def test_history_is_private_to_the_authenticated_account(account_client: TestClient) -> None:
    first = account_client.post(
        "/api/v1/auth/register",
        json={"email": "first@example.com", "password": "first-unique-password-123"},
    )
    assert first.status_code == 201
    _optimize(account_client, "FIRST")

    account_client.post("/api/v1/auth/logout")
    second = account_client.post(
        "/api/v1/auth/register",
        json={"email": "second@example.com", "password": "second-unique-password-123"},
    )
    assert second.status_code == 201
    _optimize(account_client, "SECOND")

    history = account_client.get("/api/v1/auth/history")
    assert history.status_code == 200
    assert len(history.json()) == 1
    tickers = {item["ticker"] for item in history.json()[0]["allocations"]}
    assert tickers
    assert all(ticker.startswith("SECOND_") for ticker in tickers)

    account_client.post("/api/v1/auth/logout")
    assert account_client.get("/api/v1/auth/history").status_code == 401


def test_registration_rejects_short_password(account_client: TestClient) -> None:
    response = account_client.post(
        "/api/v1/auth/register",
        json={"email": "short@example.com", "password": "too-short"},
    )
    assert response.status_code == 422


def test_auth_mutations_reject_untrusted_origins(account_client: TestClient) -> None:
    payload = {"email": "origin-check@example.com", "password": "unique-password-123"}
    response = account_client.post(
        "/api/v1/auth/register",
        json=payload,
        headers={"Origin": "https://attacker.example"},
    )
    assert response.status_code == 403
    assert response.json()["detail"] == "Cross-origin request rejected."


def test_login_rate_limit_blocks_repeated_invalid_credentials(account_client: TestClient) -> None:
    credentials = {"email": "limited@example.com", "password": "wrong-password-123"}
    for _ in range(10):
        response = account_client.post("/api/v1/auth/login", json=credentials)
        assert response.status_code == 401

    blocked = account_client.post("/api/v1/auth/login", json=credentials)
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) > 0


def test_login_rate_limit_is_scoped_to_email(account_client: TestClient) -> None:
    for _ in range(10):
        response = account_client.post(
            "/api/v1/auth/login",
            json={"email": "limited@example.com", "password": "wrong-password-123"},
        )
        assert response.status_code == 401

    other_email = account_client.post(
        "/api/v1/auth/login",
        json={"email": "other@example.com", "password": "wrong-password-123"},
    )
    assert other_email.status_code == 401


def test_registration_rate_limit_blocks_repeated_attempts(account_client: TestClient) -> None:
    credentials = {"email": "registration-limit@example.com", "password": "unique-password-123"}
    first = account_client.post("/api/v1/auth/register", json=credentials)
    assert first.status_code == 201

    for _ in range(4):
        duplicate = account_client.post("/api/v1/auth/register", json=credentials)
        assert duplicate.status_code == 409

    blocked = account_client.post("/api/v1/auth/register", json=credentials)
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) > 0
