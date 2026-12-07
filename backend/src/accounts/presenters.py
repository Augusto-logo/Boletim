"""HTTP response assembly for account entities."""

from accounts.models import User
from accounts.schemas import UserResponse


def user_response(user: User) -> UserResponse:
    """Build a public user response without credentials."""
    return UserResponse.model_validate(user)
