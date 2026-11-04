"""Application operations for the canonical course catalog."""

import asyncio
from pathlib import Path
from typing import Any, cast

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from accounts.models import UserCourseAssignment
from courses.models import Course
from courses.schemas import (
    CourseCreate,
    CourseDeletionResponse,
    CourseUpdate,
    normalize_course_name,
)
from report_cards.models import ReportCard, ReportCardBatch
from report_cards.utils import get_storage_dir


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


async def delete_course(
    session: AsyncSession, course: Course
) -> CourseDeletionResponse:
    """Delete a course's data and files, reporting partial failures explicitly."""
    course_id = cast(int, course.id)
    batch_model = cast(Any, ReportCardBatch)
    report_model = cast(Any, ReportCard)
    assignment_model = cast(Any, UserCourseAssignment)

    batch_ids = cast(
        list[int],
        list(
            await session.scalars(
                select(batch_model.id).where(batch_model.course_id == course_id)
            )
        ),
    )
    report_rows = cast(
        list[tuple[int, str]],
        list(
            await session.execute(
                select(report_model.id, report_model.storage_key)
                .join(batch_model, report_model.batch_id == batch_model.id)
                .where(batch_model.course_id == course_id)
            )
        ),
    )
    assignment_ids = cast(
        list[int],
        list(
            await session.scalars(
                select(assignment_model.user_id).where(
                    assignment_model.course_id == course_id
                )
            )
        ),
    )
    initial_report_count = len(report_rows)
    initial_batch_count = len(batch_ids)
    initial_assignment_count = len(assignment_ids)
    errors: list[str] = []
    deleted_file_count = 0
    missing_file_count = 0
    removable_report_ids: list[int] = []
    storage_root = get_storage_dir().resolve()

    for report_id, storage_key in report_rows:
        try:
            path = (storage_root / storage_key).resolve()
            if not path.is_relative_to(storage_root):
                raise OSError("Stored file path is outside the report-card volume")
            await asyncio.to_thread(_remove_report_card_file, path)
            deleted_file_count += 1
            removable_report_ids.append(report_id)
        except FileNotFoundError:
            missing_file_count += 1
            removable_report_ids.append(report_id)
        except OSError as error:
            errors.append(f"Report card {report_id}: unable to remove PDF ({error})")

    try:
        if removable_report_ids:
            await session.execute(
                delete(report_model).where(report_model.id.in_(removable_report_ids))
            )
            await session.commit()
    except Exception as error:
        await session.rollback()
        errors.append(f"Unable to remove report-card records: {error}")

    deleted_report_count = 0
    try:
        remaining_report_ids: set[int] = set(
            await session.scalars(
                select(report_model.id)
                .join(batch_model, report_model.batch_id == batch_model.id)
                .where(batch_model.course_id == course_id)
            )
        )
        deleted_report_count = initial_report_count - len(remaining_report_ids)
        empty_batch_ids: list[int] = list(
            await session.scalars(
                select(batch_model.id)
                .where(batch_model.course_id == course_id)
                .where(
                    ~select(report_model.id)
                    .where(report_model.batch_id == batch_model.id)
                    .exists()
                )
            )
        )
        if empty_batch_ids:
            await session.execute(
                delete(batch_model).where(batch_model.id.in_(empty_batch_ids))
            )
            await session.commit()
    except Exception as error:
        await session.rollback()
        errors.append(f"Unable to remove empty batches: {error}")

    deleted_batch_count = 0
    try:
        remaining_batch_ids: set[int] = set(
            await session.scalars(
                select(batch_model.id).where(batch_model.course_id == course_id)
            )
        )
        deleted_batch_count = initial_batch_count - len(remaining_batch_ids)
        await session.execute(
            delete(assignment_model).where(assignment_model.course_id == course_id)
        )
        await session.commit()
    except Exception as error:
        await session.rollback()
        errors.append(f"Unable to remove course assignments: {error}")

    remaining_assignment_count = int(
        await session.scalar(
            select(func.count())
            .select_from(assignment_model)
            .where(assignment_model.course_id == course_id)
        )
        or 0
    )
    remaining_batch_count = int(
        await session.scalar(
            select(func.count())
            .select_from(batch_model)
            .where(batch_model.course_id == course_id)
        )
        or 0
    )
    remaining_report_count = int(
        await session.scalar(
            select(func.count())
            .select_from(report_model)
            .join(batch_model, report_model.batch_id == batch_model.id)
            .where(batch_model.course_id == course_id)
        )
        or 0
    )
    deleted_assignment_count = initial_assignment_count - remaining_assignment_count
    deleted = False
    if not (
        remaining_assignment_count or remaining_batch_count or remaining_report_count
    ):
        try:
            await session.delete(course)
            await session.commit()
            deleted = True
        except Exception as error:
            await session.rollback()
            errors.append(f"Unable to remove course: {error}")

    return CourseDeletionResponse(
        course_id=course_id,
        course_name=course.name,
        deleted=deleted,
        initial_batch_count=initial_batch_count,
        initial_report_card_count=initial_report_count,
        initial_assignment_count=initial_assignment_count,
        deleted_batch_count=deleted_batch_count,
        deleted_report_card_count=deleted_report_count,
        deleted_assignment_count=deleted_assignment_count,
        deleted_file_count=deleted_file_count,
        missing_file_count=missing_file_count,
        remaining_batch_count=remaining_batch_count,
        remaining_report_card_count=remaining_report_count,
        remaining_assignment_count=remaining_assignment_count,
        errors=errors,
        error_count=len(errors),
    )


def _remove_report_card_file(path: Path) -> None:
    """Remove one PDF from private storage; kept separate for failure handling."""
    path.unlink()
