"""Shared database-backed rate limiting for authentication endpoints."""

import hashlib
import hmac
from datetime import UTC, datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import case
from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from portfolio_optimizer.db.models import RateLimitBucket

LOGIN_MAX_ATTEMPTS = 10
LOGIN_WINDOW = timedelta(minutes=15)
REGISTER_MAX_ATTEMPTS = 5
REGISTER_WINDOW = timedelta(hours=1)


def _key_hash(action: str, identifier: str, secret: str) -> str:
    """Avoid storing raw email addresses in rate-limit records."""
    message = f"{action}:{identifier.strip().lower()}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


async def enforce_auth_rate_limit(
    session: AsyncSession,
    *,
    action: str,
    identifier: str,
    secret: str,
) -> None:
    """Atomically count all authentication requests across application instances."""
    if action == "login":
        maximum, window = LOGIN_MAX_ATTEMPTS, LOGIN_WINDOW
    elif action == "register":
        maximum, window = REGISTER_MAX_ATTEMPTS, REGISTER_WINDOW
    else:
        raise ValueError("Unsupported authentication rate-limit action.")

    now = datetime.now(UTC)
    cutoff = now - window
    key_hash = _key_hash(action, identifier, secret)
    dialect = session.get_bind().dialect.name
    insert_statement = postgres_insert if dialect == "postgresql" else sqlite_insert
    expired = RateLimitBucket.window_started_at <= cutoff
    statement = (
        insert_statement(RateLimitBucket)
        .values(key_hash=key_hash, window_started_at=now, attempts=1)
        .on_conflict_do_update(
            index_elements=[RateLimitBucket.key_hash],
            set_={
                "attempts": case(
                    (expired, 1), else_=RateLimitBucket.attempts + 1
                ),
                "window_started_at": case(
                    (expired, now), else_=RateLimitBucket.window_started_at
                ),
            },
        )
        .returning(RateLimitBucket.attempts, RateLimitBucket.window_started_at)
    )
    result = await session.execute(statement)
    attempts, window_started_at = result.one()
    await session.commit()

    if attempts > maximum:
        if window_started_at.tzinfo is None:
            window_started_at = window_started_at.replace(tzinfo=UTC)
        elapsed = now - window_started_at
        retry_after = max(1, int((window - elapsed).total_seconds()))
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many authentication attempts. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )
