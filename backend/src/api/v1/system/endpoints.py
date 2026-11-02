"""Cross-cutting system endpoints."""

from fastapi import APIRouter

from api.v1.system.schemas import HealthResponse
from api.v1.system.services import get_health

router = APIRouter(tags=["system"])


@router.get("/health/", response_model=HealthResponse, include_in_schema=False)
def health() -> HealthResponse:
    return get_health()
