"""Cross-cutting system endpoints."""

from fastapi import APIRouter, HTTPException, Request, status

from api.v1.system import services
from api.v1.system.schemas import DatabaseHealthResponse, HealthResponse

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return services.get_health()


@router.get(
    "/health-db",
    response_model=DatabaseHealthResponse,
    responses={503: {"description": "Banco de dados indisponível"}},
)
async def database_health(request: Request) -> DatabaseHealthResponse:
    if await services.check_database_health(request.app.state.database_engine):
        return DatabaseHealthResponse(status="ok")
    raise HTTPException(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        detail="O banco de dados está indisponível.",
    )
