"""Application operations for the canonical course catalog."""

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from courses.models import Course
from courses.schemas import CourseCreate, CourseUpdate, normalize_course_name


class CourseAlreadyExists(Exception):
    """Raised when a normalized course name already exists."""


class CourseNotFound(Exception):
    """Raised when a requested course does not exist."""


async def create_course(session: AsyncSession, data: CourseCreate) -> Course:
    course = Course(name=data.name, normalized_name=normalize_course_name(data.name))
    session.add(course)
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise CourseAlreadyExists from error
    await session.refresh(course)
    return course


async def list_courses(session: AsyncSession) -> list[Course]:
    result = await session.scalars(select(Course).order_by(Course.normalized_name))
    return list(result)


async def get_course(session: AsyncSession, course_id: int) -> Course:
    course = await session.get(Course, course_id)
    if course is None:
        raise CourseNotFound
    return course


async def update_course(
    session: AsyncSession, course: Course, data: CourseUpdate
) -> Course:
    course.name = data.name
    course.normalized_name = normalize_course_name(data.name)
    try:
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise CourseAlreadyExists from error
    await session.refresh(course)
    return course


async def delete_course(session: AsyncSession, course: Course) -> None:
    await session.delete(course)
    await session.commit()
