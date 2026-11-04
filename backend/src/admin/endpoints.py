"""HTTP endpoints for administrator-facing features."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from accounts.dependencies import SessionDependency, get_authenticated_user
from accounts.models import AccountRole, User
from admin.schemas import DashboardSummary
from admin.services import count_professors

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/dashboard", response_model=DashboardSummary)
async def dashboard_summary(
    session: SessionDependency,
    user: Annotated[User, Depends(get_authenticated_user)],
) -> DashboardSummary:
    """Return read-only dashboard data, including before the initial password change."""
    if user.role != AccountRole.ADMINISTRATOR.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito ao Administrador.",
        )
    return DashboardSummary(professor_count=await count_professors(session))
