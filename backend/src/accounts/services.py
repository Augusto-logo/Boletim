"""Application operations for local users and authentication."""

from typing import Any, cast

from sqlalchemy import delete, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from accounts.models import AccountRole, User, UserCourseAssignment
from accounts.schemas import ProfileUpdate, UserCreate, UserUpdate
from accounts.security import hash_password, verify_password
from courses.models import Course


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


class InvalidCourseAssignment(Exception):
    """Raised when assignments do not reference valid Professor courses."""


async def create_user(session: AsyncSession, data: UserCreate) -> User:
    await _validate_course_assignments(session, data.role.value, data.course_ids)
    user = User(
        name=data.name,
        username=data.username.strip(),
        password_hash=hash_password(data.password),
        role=data.role.value,
        phone_number=data.phone_number,
    )
    try:
        session.add(user)
        await session.flush()
        if user.id is None:
            raise RuntimeError("User record was not assigned an ID")
        session.add_all(
            UserCourseAssignment(user_id=user.id, course_id=course_id)
            for course_id in sorted(set(data.course_ids))
        )
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise UsernameAlreadyExists from error
    await session.refresh(user)
    return user


async def list_users(session: AsyncSession) -> list[User]:
    result: Any = await session.scalars(
        select(User).where(text("is_deleted = false")).order_by("id")
    )
    return list(result)


async def get_user(session: AsyncSession, user_id: int) -> User:
    user = await session.get(User, user_id)
    if user is None:
        raise UserNotFound
    return user


async def update_user(session: AsyncSession, user: User, data: UserUpdate) -> User:
    assignment_model = cast(Any, UserCourseAssignment)
    changes = data.model_dump(exclude_unset=True)
    if user.is_super_user and not set(changes).issubset(
        {"name", "password", "phone_number"}
    ):
        raise SuperUserImmutable
    requested_course_ids = changes.pop("course_ids", None)
    previous_role = user.role
    resulting_role = changes.get("role", user.role)
    if isinstance(resulting_role, AccountRole):
        resulting_role = resulting_role.value
    if requested_course_ids is not None:
        await _validate_course_assignments(
            session, resulting_role, requested_course_ids
        )
    if "username" in changes:
        user.username = changes["username"]
    if "name" in changes:
        user.name = changes["name"]
    if "password" in changes:
        user.password_hash = hash_password(changes["password"])
    if "role" in changes:
        user.role = changes["role"].value
    if "phone_number" in changes:
        user.phone_number = changes["phone_number"]
    try:
        if resulting_role != "professor" and previous_role == "professor":
            await session.execute(
                delete(assignment_model).where(assignment_model.user_id == user.id)
            )
        if requested_course_ids is not None:
            await session.execute(
                delete(assignment_model).where(assignment_model.user_id == user.id)
            )
            if user.id is None:
                raise RuntimeError("User record has no ID")
            session.add_all(
                UserCourseAssignment(user_id=user.id, course_id=course_id)
                for course_id in sorted(set(requested_course_ids))
            )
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


async def update_profile(
    session: AsyncSession, user: User, data: ProfileUpdate
) -> User:
    changes = data.model_dump(exclude_unset=True)
    if user.is_super_user and "username" in changes:
        raise SuperUserImmutable
    if "name" in changes:
        user.name = changes["name"]
    if "username" in changes:
        user.username = changes["username"]
    if "password" in changes:
        user.password_hash = hash_password(changes["password"])
    if "phone_number" in changes:
        user.phone_number = changes["phone_number"]
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise UsernameAlreadyExists from error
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


async def list_course_ids_for_user(session: AsyncSession, user_id: int) -> list[int]:
    assignment_model = cast(Any, UserCourseAssignment)
    result: Any = await session.scalars(
        select(assignment_model.course_id)
        .where(assignment_model.user_id == user_id)
        .order_by(assignment_model.course_id)
    )
    return list(result)


async def _validate_course_assignments(
    session: AsyncSession, role: str, course_ids: list[int]
) -> None:
    unique_ids = set(course_ids)
    if role != "professor" and unique_ids:
        raise InvalidCourseAssignment("Only Professors can be assigned courses")
    if not unique_ids:
        return
    course_model = cast(Any, Course)
    found_ids: set[int] = set(
        await session.scalars(
            select(course_model.id).where(course_model.id.in_(unique_ids))
        )
    )
    if found_ids != unique_ids:
        raise InvalidCourseAssignment("One or more courses do not exist")
