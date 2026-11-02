"""Database engine setup and lifecycle."""

import asyncio
import os
from collections.abc import AsyncIterator

from fastapi import Request
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

DATABASE_CONNECT_ATTEMPTS = 5
DATABASE_RETRY_DELAY_SECONDS = 1


def get_database_url() -> str:
    """Return the required database URL from the process environment."""
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL must be configured")
    return database_url


async def initialize_database() -> AsyncEngine:
    """Create an engine and verify connectivity, retrying transient failures."""
    engine = create_async_engine(get_database_url(), pool_pre_ping=True)
    for attempt in range(DATABASE_CONNECT_ATTEMPTS):
        try:
            async with engine.connect() as connection:
                await connection.execute(text("SELECT 1"))
            return engine
        except SQLAlchemyError:
            if attempt == DATABASE_CONNECT_ATTEMPTS - 1:
                await engine.dispose()
                raise
            await asyncio.sleep(DATABASE_RETRY_DELAY_SECONDS)

    raise RuntimeError("Database connection attempts exhausted")


async def shutdown_database(engine: AsyncEngine) -> None:
    """Close pooled database connections during application shutdown."""
    await engine.dispose()


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    """Yield a database session for an API request."""
    session_factory: async_sessionmaker[AsyncSession] = (
        request.app.state.session_factory
    )
    async with session_factory() as session:
        yield session
