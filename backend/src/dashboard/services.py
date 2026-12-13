"""Application operations for the Superusuário dashboard."""

from typing import Any, cast

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from accounts.models import User


async def count_users(session: AsyncSession) -> int:
    """Count all Usuário accounts, excluding the Superusuário."""
    count = await session.scalar(
        select(func.count())
        .select_from(User)
        .where(cast(Any, User.is_super_user).is_(False))
    )
    return count or 0
