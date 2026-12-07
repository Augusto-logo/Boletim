"""HTTP endpoints for the Superusuário dashboard."""

from fastapi import APIRouter, Depends

from accounts.dependencies import SessionDependency, get_authenticated_user
from dashboard.schemas import DashboardSummary
from dashboard.services import count_users

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get(
    "",
    response_model=DashboardSummary,
    dependencies=[Depends(get_authenticated_user)],
)
async def dashboard_summary(session: SessionDependency) -> DashboardSummary:
    """Return read-only dashboard data, including before the initial password change."""
    return DashboardSummary(user_count=await count_users(session))
