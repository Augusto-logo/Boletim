"""HTTP response assembly for account entities."""

from sqlalchemy.ext.asyncio import AsyncSession

from accounts.models import User
from accounts.schemas import UserResponse
from accounts.services import list_course_ids_for_user


async def user_response(session: AsyncSession, user: User) -> UserResponse:
    """Build a user response with the course assignments visible to clients."""
    response = UserResponse.model_validate(user)
    if user.id is not None:
        response.course_ids = await list_course_ids_for_user(session, user.id)
    return response
