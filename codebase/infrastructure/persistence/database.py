"""
Database Connection Management using asyncpg.

This module manages a connection pool and provides database connections
for repositories. It is the single source of database access in the application.
"""

from collections.abc import AsyncGenerator

import asyncpg
from asyncpg import Pool

from ..settings import settings


class Database:
    """
    Manages asyncpg connection pool lifecycle.
    """

    def __init__(self):
        self._pool: Pool | None = None

    async def connect(self) -> None:
        """
        Initialize the connection pool.
        """

        if self._pool is None:
            self._pool = await asyncpg.create_pool(
                dsn=settings.ASYNCPG_DSN_DOCKER,
                min_size=5,
                max_size=20,
                command_timeout=60.0,
                timeout=30.0,
            )

    async def disconnect(self) -> None:
        """
        Close the connection pool gracefully.
        """

        if self._pool:
            await self._pool.close()
            self._pool = None

    async def get_connection(self) -> AsyncGenerator[asyncpg.Connection, None]:
        """
        Yield a connection from the pool.
        Use in FastAPI dependencies.
        """

        if not self._pool:
            await self.connect()

        async with self._pool.acquire() as connection:
            yield connection


# Global database instance
database = Database()
