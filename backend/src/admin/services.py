"""Application operations for the administrator dashboard."""

from typing import Any, cast

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from accounts.models import AccountRole, User


async def count_professors(session: AsyncSession) -> int:
    """Count registered Professor accounts, including deactivated accounts."""
    count = await session.scalar(
        select(func.count())
        .select_from(User)
        .where(cast(Any, User.role) == AccountRole.PROFESSOR.value)
    )
    return count or 0
