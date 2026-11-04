"""HTTP endpoints for report-card batch import and lookup."""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from accounts.dependencies import (
    SessionDependency,
    get_current_user,
    require_administrator,
)
from accounts.models import User
from courses.services import CourseNotFound, get_course
from report_cards.schemas import (
    AcademicPeriodPayload,
    BatchCreatedResponse,
    ReportCardBatchDeletionResponse,
    ReportCardBatchListItem,
    ReportCardListItem,
    ReportCardSelectionClass,
    ReportCardSelectionCourse,
    ReportCardSelectionOptions,
    ReportCardSelectionStudent,
)
from report_cards.services import (
    AcademicDataMismatch,
    CurrentPeriodNotConfigured,
    DuplicateReportCardBatch,
    PdfProcessingError,
    ReportCardAccessDenied,
    ReportCardBatchNotFound,
    delete_report_card_batch,
    ensure_course_access,
    get_current_academic_period,
    list_report_card_batches,
    list_report_card_selection_options,
    list_report_cards,
    persist_processed_batch,
    process_batch_pdf,
    resolve_course_for_pdf,
    set_current_academic_period,
)
from report_cards.utils import MAX_UPLOAD_BYTES

router = APIRouter(prefix="/report-cards", tags=["report-cards"])


@router.post(
    "/batches",
    response_model=BatchCreatedResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_administrator)],
)
async def upload_batch(
    session: SessionDependency,
    file: Annotated[UploadFile, File(description="PDF institucional do lote")],
) -> BatchCreatedResponse:
    if file.content_type not in {"application/pdf", "application/octet-stream"}:
        raise HTTPException(status_code=415, detail="O arquivo enviado deve ser PDF.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="O PDF excede o limite de 20 MB.")

    try:
        processed = await asyncio.to_thread(process_batch_pdf, content)
        course = await resolve_course_for_pdf(session, processed.academic_period.course)
        batch = await persist_processed_batch(session, processed, course)
    except AcademicDataMismatch as error:
        raise HTTPException(
            status_code=422,
            detail="Os dados acadêmicos do PDF são inconsistentes.",
        ) from error
    except PdfProcessingError as error:
        raise HTTPException(
            status_code=422, detail="Não foi possível processar o PDF enviado."
        ) from error
    except CourseNotFound as error:
        raise HTTPException(
            status_code=422, detail="O curso informado no PDF não está cadastrado."
        ) from error
    except DuplicateReportCardBatch as error:
        raise HTTPException(
            status_code=409, detail="Este lote já foi enviado."
        ) from error
    except IntegrityError as error:
        raise HTTPException(
            status_code=500, detail="Não foi possível salvar o lote de boletins."
        ) from error
    finally:
        await file.close()

    if batch.id is None:
        raise HTTPException(
            status_code=500, detail="Não foi possível concluir a operação."
        )
    return BatchCreatedResponse(
        batch_id=batch.id,
        course=course.name,
        class_name=batch.class_name,
        academic_year=batch.academic_year,
        academic_term=batch.academic_term,
        report_count=len(processed.reports),
    )


@router.get(
    "/batches",
    response_model=list[ReportCardBatchListItem],
    dependencies=[Depends(require_administrator)],
)
async def report_card_batches(
    session: SessionDependency,
) -> list[ReportCardBatchListItem]:
    batches = await list_report_card_batches(session)
    return [
        ReportCardBatchListItem(
            batch_id=batch.batch_id,
            course=batch.course,
            class_name=batch.class_name,
            academic_year=batch.academic_year,
            academic_term=batch.academic_term,
            report_count=batch.report_count,
        )
        for batch in batches
    ]


@router.get("/options", response_model=ReportCardSelectionOptions)
async def report_card_selection_options(
    session: SessionDependency,
    user: Annotated[User, Depends(get_current_user)],
) -> ReportCardSelectionOptions:
    try:
        options = await list_report_card_selection_options(session, user)
    except CurrentPeriodNotConfigured as error:
        raise HTTPException(
            status_code=409,
            detail="O período letivo atual não está configurado.",
        ) from error
    return ReportCardSelectionOptions(
        academic_year=options.academic_year,
        academic_term=options.academic_term,
        courses=[
            ReportCardSelectionCourse(
                course_id=course.course_id,
                course_name=course.course_name,
                classes=[
                    ReportCardSelectionClass(
                        class_name=class_option.class_name,
                        students=[
                            ReportCardSelectionStudent(
                                report_card_id=student.report_card_id,
                                student_name=student.student_name,
                            )
                            for student in class_option.students
                        ],
                    )
                    for class_option in course.classes
                ],
            )
            for course in options.courses
        ],
    )


@router.delete(
    "/batches/{batch_id}",
    response_model=ReportCardBatchDeletionResponse,
    dependencies=[Depends(require_administrator)],
)
async def delete_report_card_batch_endpoint(
    batch_id: int,
    session: SessionDependency,
) -> ReportCardBatchDeletionResponse:
    try:
        result = await delete_report_card_batch(session, batch_id)
    except ReportCardBatchNotFound as error:
        raise HTTPException(status_code=404, detail="Lote não encontrado.") from error
    return ReportCardBatchDeletionResponse(
        batch_id=result.batch_id,
        course=result.course,
        class_name=result.class_name,
        academic_year=result.academic_year,
        academic_term=result.academic_term,
        deleted=result.deleted,
        initial_report_card_count=result.initial_report_card_count,
        deleted_report_card_count=result.deleted_report_card_count,
        deleted_file_count=result.deleted_file_count,
        missing_file_count=result.missing_file_count,
        remaining_report_card_count=result.remaining_report_card_count,
        errors=result.errors,
        error_count=len(result.errors),
    )


@router.get("", response_model=list[ReportCardListItem])
async def report_cards(
    session: SessionDependency,
    _user: Annotated[User, Depends(get_current_user)],
    course_id: Annotated[int, Query(gt=0)],
    class_name: Annotated[str, Query(min_length=1, max_length=100)],
    academic_year: Annotated[int | None, Query(gt=0)] = None,
    academic_term: Annotated[int | None, Query(ge=1, le=3)] = None,
) -> list[ReportCardListItem]:
    if (academic_year is None) != (academic_term is None):
        raise HTTPException(
            status_code=422,
            detail="Ano e período letivo devem ser informados juntos.",
        )
    if academic_year is not None and academic_term is not None:
        try:
            AcademicPeriodPayload(
                academic_year=academic_year,
                academic_term=academic_term,
            )
        except ValidationError as error:
            raise HTTPException(
                status_code=422, detail="Período letivo inválido."
            ) from error
    try:
        await get_course(session, course_id)
        await ensure_course_access(session, _user, course_id)
    except CourseNotFound:
        raise HTTPException(status_code=404, detail="Curso não encontrado.") from None
    except ReportCardAccessDenied as error:
        raise HTTPException(
            status_code=403, detail="Acesso ao curso negado."
        ) from error
    try:
        results = await list_report_cards(
            session, course_id, class_name, academic_year, academic_term
        )
    except CurrentPeriodNotConfigured as error:
        raise HTTPException(
            status_code=409,
            detail="O período letivo atual não foi configurado.",
        ) from error
    return [
        ReportCardListItem(
            course=item.course,
            class_name=item.class_name,
            academic_year=item.academic_year,
            academic_term=item.academic_term,
            report_card_id=item.report_card_id,
            student_name=item.student_name,
        )
        for item in results
    ]


@router.get("/current-period", response_model=AcademicPeriodPayload)
async def current_period(
    session: SessionDependency,
    _user: Annotated[User, Depends(get_current_user)],
) -> AcademicPeriodPayload:
    try:
        period = await get_current_academic_period(session)
    except CurrentPeriodNotConfigured as error:
        raise HTTPException(
            status_code=404, detail="O período letivo atual não está configurado."
        ) from error
    return AcademicPeriodPayload(
        academic_year=period.academic_year, academic_term=period.academic_term
    )


@router.put(
    "/current-period",
    response_model=AcademicPeriodPayload,
    dependencies=[Depends(require_administrator)],
)
async def update_current_period(
    data: AcademicPeriodPayload,
    session: SessionDependency,
) -> AcademicPeriodPayload:
    period = await set_current_academic_period(
        session, data.academic_year, data.academic_term
    )
    return AcademicPeriodPayload(
        academic_year=period.academic_year, academic_term=period.academic_term
    )
