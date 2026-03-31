"""
Provides database engine and session management using SQLAlchemy AsyncSession.
This module defines the async engine creation, session factory, and a
dependency provider for obtaining sessions in an async context.
Designed for use in async frameworks like FastAPI.
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from ...infrastructure.settings import settings

# Create asynchronous engine for PostgreSQL.
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=False,   # Set True for SQL query logging in development.
    future=True,  # SQLAlchemy 2.0 style.
)

# Async session factory bound to engine.
async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,  # Prevent automatic expiration after commit.
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Async generator that yields a database session and ensures proper closing.
    """

    async with async_session_factory() as session:
        yield session
