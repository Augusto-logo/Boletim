"""Application operations for system endpoints."""

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from api.v1.system.schemas import HealthResponse


def get_health() -> HealthResponse:
    """Report process readiness without checking external dependencies."""
    return HealthResponse(status="ok")


async def check_database_health(engine: AsyncEngine) -> bool:
    """Check database connectivity without exposing internal errors."""
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        return False
    return True
