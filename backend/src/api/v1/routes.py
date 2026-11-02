"""Registration point for API routers."""

from fastapi import APIRouter

from api.v1.system.endpoints import router as system_router

router = APIRouter()
router.include_router(system_router, prefix="/api/v1")
