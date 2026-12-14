"""Registration point for API routers."""

from fastapi import APIRouter

from accounts.endpoints import auth_router, profile_router, users_router
from api.v1.system.endpoints import router as system_router
from audit.endpoints import router as audit_router
from courses.endpoints import router as courses_router
from dashboard.endpoints import router as dashboard_router
from report_cards.endpoints import router as report_cards_router
from whatsapp.endpoints import router as whatsapp_router

router = APIRouter()
router.include_router(system_router, prefix="/api/v1")
router.include_router(dashboard_router, prefix="/api/v1")
router.include_router(auth_router, prefix="/api/v1")
router.include_router(profile_router, prefix="/api/v1")
router.include_router(users_router, prefix="/api/v1")
router.include_router(audit_router, prefix="/api/v1")
router.include_router(courses_router, prefix="/api/v1")
router.include_router(report_cards_router, prefix="/api/v1")
router.include_router(whatsapp_router, prefix="/api/v1")
