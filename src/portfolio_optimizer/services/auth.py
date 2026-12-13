"""Password hashing and signed session token helpers."""

from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from pwdlib import PasswordHash

_password_hash = PasswordHash.recommended()
ALGORITHM = "HS256"
SESSION_MINUTES = 30


def hash_password(password: str) -> str:
    """Hash a password with the recommended Argon2 configuration."""
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Verify a password without exposing stored hash details."""
    return _password_hash.verify(password, password_hash)


def create_session_token(user_id: UUID, secret: str) -> str:
    """Create a short-lived signed session token."""
    expires = datetime.now(timezone.utc) + timedelta(minutes=SESSION_MINUTES)
    return jwt.encode({"sub": str(user_id), "exp": expires}, secret, algorithm=ALGORITHM)


def read_session_token(token: str, secret: str) -> UUID | None:
    """Validate a session token and return its subject."""
    try:
        payload = jwt.decode(token, secret, algorithms=[ALGORITHM])
        return UUID(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError, TypeError):
        return None
