"""HTTP endpoints for the administrative course catalog."""

from fastapi import APIRouter, Depends, HTTPException, status

from accounts.dependencies import SessionDependency, require_administrator
from api.v1.problems import field_http_exception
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

router = APIRouter(
    prefix="/courses",
    tags=["courses"],
    dependencies=[Depends(require_administrator)],
)


@router.post("", response_model=CourseResponse, status_code=status.HTTP_201_CREATED)
async def create_course_endpoint(
    data: CourseCreate, session: SessionDependency
) -> Course:
    try:
        return await create_course(session, data)
    except CourseAlreadyExists as error:
        raise field_http_exception(
            409, "name", "Já existe um curso com esse nome."
        ) from error


@router.get("", response_model=list[CourseResponse])
async def courses(session: SessionDependency) -> list[Course]:
    return await list_courses(session)


@router.get("/{course_id}", response_model=CourseResponse)
async def course_by_id(course_id: int, session: SessionDependency) -> Course:
    try:
        return await get_course(session, course_id)
    except CourseNotFound as error:
        raise HTTPException(status_code=404, detail="Curso não encontrado.") from error


@router.patch("/{course_id}", response_model=CourseResponse)
async def update_course_endpoint(
    course_id: int, data: CourseUpdate, session: SessionDependency
) -> Course:
    try:
        course = await get_course(session, course_id)
        return await update_course(session, course, data)
    except CourseNotFound as error:
        raise HTTPException(status_code=404, detail="Curso não encontrado.") from error
    except CourseAlreadyExists as error:
        raise field_http_exception(
            409, "name", "Já existe um curso com esse nome."
        ) from error


@router.delete("/{course_id}", response_model=CourseDeletionResponse)
async def delete_course_endpoint(
    course_id: int, session: SessionDependency
) -> CourseDeletionResponse:
    try:
        course = await get_course(session, course_id)
        return await delete_course(session, course)
    except CourseNotFound as error:
        raise HTTPException(status_code=404, detail="Curso não encontrado.") from error
