"""Application operations for system endpoints."""

from api.v1.system.schemas import HealthResponse


def get_health() -> HealthResponse:
    """Report process readiness without checking external dependencies."""
    return HealthResponse(status="ok")
