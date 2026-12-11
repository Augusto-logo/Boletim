"""HTTP endpoints for the canonical course catalog."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from accounts.dependencies import (
    SessionDependency,
    get_current_user,
    require_super_user,
)
from accounts.models import User
from api.v1.problems import field_http_exception
from audit.config import AuditAction, AuditTargetType
from audit.services import actor_from_user, record_failure
from courses.models import Course
from courses.schemas import (
    CourseCreate,
    CourseDeletionResponse,
    CourseResponse,
    CourseUpdate,
)
from courses.services import (
    CourseAlreadyExists,
    CourseNotFound,
    create_course,
    delete_course,
    get_course,
    list_courses,
    update_course,
)

router = APIRouter(prefix="/courses", tags=["courses"])
super_user_dependency = Depends(require_super_user)
authenticated_dependency = Depends(get_current_user)


@router.post(
    "",
    response_model=CourseResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[super_user_dependency],
)
async def create_course_endpoint(
    data: CourseCreate,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> Course:
    actor = actor_from_user(super_user)
    try:
        return await create_course(session, data, actor)
    except CourseAlreadyExists as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.COURSE_CREATE,
            target_type=AuditTargetType.COURSE,
            target_label=data.name,
            metadata={"origin": "manual", "reason": "duplicate_name"},
        )
        raise field_http_exception(
            409, "name", "Já existe um curso com esse nome."
        ) from error


@router.get(
    "",
    response_model=list[CourseResponse],
    dependencies=[authenticated_dependency],
)
async def courses(session: SessionDependency) -> list[Course]:
    return await list_courses(session)


@router.get(
    "/{course_id}",
    response_model=CourseResponse,
    dependencies=[authenticated_dependency],
)
async def course_by_id(course_id: int, session: SessionDependency) -> Course:
    try:
        return await get_course(session, course_id)
    except CourseNotFound as error:
        raise HTTPException(status_code=404, detail="Curso não encontrado.") from error


@router.patch(
    "/{course_id}",
    response_model=CourseResponse,
    dependencies=[super_user_dependency],
)
async def update_course_endpoint(
    course_id: int,
    data: CourseUpdate,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> Course:
    try:
        course = await get_course(session, course_id)
    except CourseNotFound as error:
        raise HTTPException(status_code=404, detail="Curso não encontrado.") from error
    actor = actor_from_user(super_user)
    target_id = course.id
    target_label = course.name
    try:
        return await update_course(session, course, data, actor)
    except CourseAlreadyExists as error:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.COURSE_UPDATE,
            target_type=AuditTargetType.COURSE,
            target_id=target_id,
            target_label=target_label,
            metadata={"reason": "duplicate_name"},
        )
        raise field_http_exception(
            409, "name", "Já existe um curso com esse nome."
        ) from error


@router.delete(
    "/{course_id}",
    response_model=CourseDeletionResponse,
    dependencies=[super_user_dependency],
)
async def delete_course_endpoint(
    course_id: int,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> CourseDeletionResponse:
    try:
        course = await get_course(session, course_id)
        return await delete_course(session, course, actor_from_user(super_user))
    except CourseNotFound as error:
        raise HTTPException(status_code=404, detail="Curso não encontrado.") from error
