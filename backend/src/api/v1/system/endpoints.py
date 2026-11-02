"""Cross-cutting system endpoints."""

from fastapi import APIRouter, Request, Response

from api.v1.system import services
from api.v1.system.schemas import DatabaseHealthResponse, HealthResponse

router = APIRouter(tags=["system"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return services.get_health()


@router.get(
    "/health-db",
    response_model=DatabaseHealthResponse,
    responses={503: {"model": DatabaseHealthResponse}},
)
async def database_health(
    request: Request, response: Response
) -> DatabaseHealthResponse:
    if await services.check_database_health(request.app.state.database_engine):
        return DatabaseHealthResponse(status="ok")
    response.status_code = 503
    return DatabaseHealthResponse(status="unavailable")
