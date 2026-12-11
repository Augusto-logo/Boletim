"""Application operations for the canonical course catalog."""

import asyncio
from pathlib import Path
from typing import Any, cast

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from audit.config import AuditAction, AuditResult, AuditTargetType
from audit.schemas import AuditActor
from audit.services import record_event, record_event_safely
from courses.models import Course
from courses.schemas import (
    CourseCreate,
    CourseDeletionResponse,
    CourseUpdate,
    clean_course_name,
    normalize_course_name,
)
from report_cards.models import ReportCard, ReportCardBatch
from report_cards.utils import get_storage_dir


class CourseAlreadyExists(Exception):
    """Raised when a normalized course name already exists."""


class CourseNotFound(Exception):
    """Raised when a requested course does not exist."""


async def _add_course(
    session: AsyncSession,
    *,
    name: str,
    normalized_name: str,
    actor: AuditActor,
    origin: str,
) -> Course:
    course = Course(name=name, normalized_name=normalized_name)
    session.add(course)
    await session.flush()
    await record_event(
        session,
        actor=actor,
        action=AuditAction.COURSE_CREATE,
        target_type=AuditTargetType.COURSE,
        target_id=course.id,
        target_label=course.name,
        metadata={"origin": origin},
    )
    return course


async def create_course(
    session: AsyncSession, data: CourseCreate, actor: AuditActor
) -> Course:
    try:
        course = await _add_course(
            session,
            name=data.name,
            normalized_name=normalize_course_name(data.name),
            actor=actor,
            origin="manual",
        )
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise CourseAlreadyExists from error
    await session.refresh(course)
    return course


async def get_or_create_course(
    session: AsyncSession, extracted_name: str, actor: AuditActor
) -> Course:
    """Reuse a normalized course or create it inside a savepoint for the upload."""
    normalized_name = normalize_course_name(extracted_name)
    course_model = cast(Any, Course)
    course = await session.scalar(
        select(Course).where(course_model.normalized_name == normalized_name)
    )
    if course is not None:
        return course

    try:
        async with session.begin_nested():
            course = await _add_course(
                session,
                name=clean_course_name(extracted_name),
                normalized_name=normalized_name,
                actor=actor,
                origin="batch_import",
            )
    except IntegrityError:
        course = await session.scalar(
            select(Course).where(course_model.normalized_name == normalized_name)
        )
        if course is None:
            raise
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
    session: AsyncSession, course: Course, data: CourseUpdate, actor: AuditActor
) -> Course:
    previous_name = course.name
    course.name = data.name
    course.normalized_name = normalize_course_name(data.name)
    try:
        await record_event(
            session,
            actor=actor,
            action=AuditAction.COURSE_UPDATE,
            target_type=AuditTargetType.COURSE,
            target_id=course.id,
            target_label=course.name,
            metadata={"previous_name": previous_name},
        )
        await session.commit()
    except IntegrityError as error:
        await session.rollback()
        raise CourseAlreadyExists from error
    await session.refresh(course)
    return course


async def delete_course(
    session: AsyncSession, course: Course, actor: AuditActor
) -> CourseDeletionResponse:
    """Delete a course's data and files, reporting partial failures explicitly."""
    course_id = cast(int, course.id)
    course_name = course.name
    batch_model = cast(Any, ReportCardBatch)
    report_model = cast(Any, ReportCard)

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
    initial_report_count = len(report_rows)
    initial_batch_count = len(batch_ids)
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
    except Exception as error:
        await session.rollback()
        errors.append(f"Unable to count remaining batches: {error}")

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
    deleted = False
    if not (remaining_batch_count or remaining_report_count):
        try:
            await session.delete(course)
            await session.commit()
            deleted = True
        except Exception as error:
            await session.rollback()
            errors.append(f"Unable to remove course: {error}")

    result = CourseDeletionResponse(
        course_id=course_id,
        course_name=course_name,
        deleted=deleted,
        initial_batch_count=initial_batch_count,
        initial_report_card_count=initial_report_count,
        deleted_batch_count=deleted_batch_count,
        deleted_report_card_count=deleted_report_count,
        deleted_file_count=deleted_file_count,
        missing_file_count=missing_file_count,
        remaining_batch_count=remaining_batch_count,
        remaining_report_card_count=remaining_report_count,
        errors=errors,
        error_count=len(errors),
    )
    await record_event_safely(
        session,
        actor=actor,
        action=AuditAction.COURSE_DELETE,
        target_type=AuditTargetType.COURSE,
        target_id=course_id,
        target_label=course_name,
        result=(AuditResult.SUCCESS if deleted and not errors else AuditResult.FAILURE),
        metadata={
            "deleted": deleted,
            "initial_batch_count": initial_batch_count,
            "initial_report_card_count": initial_report_count,
            "deleted_batch_count": deleted_batch_count,
            "deleted_report_card_count": deleted_report_count,
            "deleted_file_count": deleted_file_count,
            "missing_file_count": missing_file_count,
            "remaining_batch_count": remaining_batch_count,
            "remaining_report_card_count": remaining_report_count,
            "error_count": len(errors),
            "errors": errors,
        },
    )
    return result


def _remove_report_card_file(path: Path) -> None:
    """Remove one PDF from private storage; kept separate for failure handling."""
    path.unlink()
