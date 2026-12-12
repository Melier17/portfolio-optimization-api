"""Database engine and session factory construction."""

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


def normalize_database_url(database_url: str) -> str:
    """Normalize common PostgreSQL URLs to the asyncpg SQLAlchemy dialect."""
    if database_url.startswith("postgres://"):
        return database_url.replace("postgres://", "postgresql+asyncpg://", 1)
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    if database_url.startswith("sqlite:///") and not database_url.startswith(
        "sqlite+aiosqlite:///"
    ):
        return database_url.replace("sqlite://", "sqlite+aiosqlite://", 1)
    return database_url


def create_database_engine(database_url: str) -> AsyncEngine:
    """Create an async engine without opening a connection immediately."""
    return create_async_engine(normalize_database_url(database_url), pool_pre_ping=True)


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    """Create sessions that remain usable after commit."""
    return async_sessionmaker(engine, expire_on_commit=False)
