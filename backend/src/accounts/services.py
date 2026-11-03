"""Application operations for local users and authentication."""

from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from accounts.models import User
from accounts.schemas import UserCreate, UserUpdate
from accounts.security import hash_password, verify_password


class UsernameAlreadyExists(Exception):
    """Raised when a username is already assigned to another user."""


class UserNotFound(Exception):
    """Raised when a requested user does not exist."""


class InvalidCredentials(Exception):
    """Raised when the username/password pair is invalid."""


class SuperUserImmutable(Exception):
    """Raised when a protected super-user field is being changed."""


class UserDeletionForbidden(Exception):
    """Raised when a user is not allowed to delete an account."""


async def create_user(session: AsyncSession, data: UserCreate) -> User:
    user = User(
        username=data.username.strip(),
        password_hash=hash_password(data.password),
        role=data.role.value,
        phone_number=data.phone_number,
    )
    session.add(user)
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise UsernameAlreadyExists from error
    await session.refresh(user)
    return user


async def list_users(session: AsyncSession) -> list[User]:
    result = await session.scalars(
        select(User).where(text("is_deleted = false")).order_by("id")
    )
    return list(result)


async def get_user(session: AsyncSession, user_id: int) -> User:
    user = await session.get(User, user_id)
    if user is None:
        raise UserNotFound
    return user


async def update_user(session: AsyncSession, user: User, data: UserUpdate) -> User:
    changes = data.model_dump(exclude_unset=True)
    if user.is_super_user and not set(changes).issubset({"password", "phone_number"}):
        raise SuperUserImmutable
    if "username" in changes:
        user.username = changes["username"]
    if "password" in changes:
        user.password_hash = hash_password(changes["password"])
    if "role" in changes:
        user.role = changes["role"].value
    if "phone_number" in changes:
        user.phone_number = changes["phone_number"]
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise UsernameAlreadyExists from error
    await session.refresh(user)
    return user


async def delete_user(session: AsyncSession, user: User, actor: User) -> User:
    if user.is_super_user or user.id == actor.id:
        raise UserDeletionForbidden
    user.is_deleted = True
    await session.commit()
    await session.refresh(user)
    return user


async def reactivate_user(session: AsyncSession, user: User) -> User:
    user.is_deleted = False
    await session.commit()
    await session.refresh(user)
    return user


async def authenticate(session: AsyncSession, username: str, password: str) -> User:
    user = await session.scalar(
        select(User).where(func.lower(User.username) == username.strip().lower())
    )
    if (
        user is None
        or user.is_deleted
        or not verify_password(password, user.password_hash)
    ):
        raise InvalidCredentials
    return user
