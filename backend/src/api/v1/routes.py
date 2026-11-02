"""Registration point for API routers."""

from fastapi import APIRouter

from accounts.endpoints import auth_router, users_router
from api.v1.system.endpoints import router as system_router

router = APIRouter()
router.include_router(system_router, prefix="/api/v1")
router.include_router(auth_router, prefix="/api/v1")
router.include_router(users_router, prefix="/api/v1")
