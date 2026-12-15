"""HTTP endpoints for report-card batch import and lookup."""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from accounts.dependencies import (
    SessionDependency,
    get_current_user,
    require_super_user,
)
from accounts.models import User
from audit.config import AuditAction, AuditTargetType
from audit.services import actor_from_user, record_failure
from courses.services import CourseNotFound, get_course, get_or_create_course
from report_cards.schemas import (
    AcademicPeriodPayload,
    BatchCreatedItem,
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
    DuplicateReportCardBatches,
    PdfProcessingError,
    ReportCardBatchNotFound,
    batch_target_label,
    delete_report_card_batch,
    get_current_academic_period,
    list_report_card_batches,
    list_report_card_selection_options,
    list_report_cards,
    persist_processed_batches,
    process_batch_pdf,
    set_current_academic_period,
)
from report_cards.utils import MAX_UPLOAD_BYTES

router = APIRouter(prefix="/report-cards", tags=["report-cards"])


@router.post(
    "/batches",
    response_model=BatchCreatedResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_batch(
    session: SessionDependency,
    file: Annotated[UploadFile, File(description="PDF institucional do lote")],
    super_user: Annotated[User, Depends(require_super_user)],
) -> BatchCreatedResponse:
    actor = actor_from_user(super_user)
    if file.content_type not in {"application/pdf", "application/octet-stream"}:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.BATCH_IMPORT,
            target_type=AuditTargetType.BATCH,
            target_label="Lote de boletins",
            metadata={"reason": "unsupported_content_type"},
        )
        raise HTTPException(status_code=415, detail="O arquivo enviado deve ser PDF.")
    content = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(content) > MAX_UPLOAD_BYTES:
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.BATCH_IMPORT,
            target_type=AuditTargetType.BATCH,
            target_label="Lote de boletins",
            metadata={"reason": "file_too_large"},
        )
        raise HTTPException(status_code=413, detail="O PDF excede o limite de 20 MB.")

    target_label = "Lote de boletins"
    try:
        processed = await asyncio.to_thread(process_batch_pdf, content)
        if not processed:
            raise PdfProcessingError("PDF did not contain any class batches")
        academics = [processed_batch.academic_period for processed_batch in processed]
        academic = academics[0]
        target_label = batch_target_label(
            academic.course, academic.class_name, academic.year, academic.term
        )
        course_names = {item.course for item in academics}
        if len(course_names) != 1:
            raise AcademicDataMismatch("Course differs between classes")
        course = await get_or_create_course(session, academic.course, actor)
        course_id = course.id
        batches = await persist_processed_batches(
            session, processed, course, actor=actor
        )
        created_batches = [
            BatchCreatedItem(
                batch_id=batch.id or 0,
                course=course.name,
                class_name=batch.class_name,
                academic_year=batch.academic_year,
                academic_term=batch.academic_term,
                report_count=len(processed_batch.reports),
            )
            for batch, processed_batch in zip(batches, processed, strict=True)
        ]
    except AcademicDataMismatch as error:
        await session.rollback()
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.BATCH_IMPORT,
            target_type=AuditTargetType.BATCH,
            target_label=target_label,
            metadata={"reason": "academic_data_mismatch"},
        )
        raise HTTPException(
            status_code=422,
            detail="Os dados acadêmicos do PDF são inconsistentes.",
        ) from error
    except PdfProcessingError as error:
        await session.rollback()
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.BATCH_IMPORT,
            target_type=AuditTargetType.BATCH,
            target_label=target_label,
            metadata={"reason": "invalid_pdf"},
        )
        raise HTTPException(
            status_code=422, detail="Não foi possível processar o PDF enviado."
        ) from error
    except (DuplicateReportCardBatch, DuplicateReportCardBatches) as error:
        await session.rollback()
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.BATCH_IMPORT,
            target_type=AuditTargetType.BATCH,
            target_label=target_label,
            metadata={
                "reason": "duplicate_batch",
                "course_id": course_id,
                "class_names": [item.class_name for item in academics],
                "academic_year": academic.year,
                "academic_term": academic.term,
            },
        )
        detail = (
            "Este lote já foi enviado."
            if isinstance(error, DuplicateReportCardBatch)
            else "Uma ou mais turmas deste PDF já foram enviadas."
        )
        raise HTTPException(status_code=409, detail=detail) from error
    except IntegrityError as error:
        await session.rollback()
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.BATCH_IMPORT,
            target_type=AuditTargetType.BATCH,
            target_label=target_label,
            metadata={
                "reason": (
                    "duplicate_batch"
                    if "uq_report_card_batch_academic_period" in str(error.orig)
                    else "persistence_error"
                )
            },
        )
        if "uq_report_card_batch_academic_period" in str(error.orig):
            raise HTTPException(
                status_code=409,
                detail="Uma ou mais turmas deste PDF já foram enviadas.",
            ) from error
        raise HTTPException(
            status_code=500, detail="Não foi possível salvar o lote de boletins."
        ) from error
    except Exception as error:
        await session.rollback()
        await record_failure(
            session,
            actor=actor,
            action=AuditAction.BATCH_IMPORT,
            target_type=AuditTargetType.BATCH,
            target_label=target_label,
            metadata={"reason": "unexpected_error"},
        )
        raise HTTPException(
            status_code=500, detail="Não foi possível salvar o lote de boletins."
        ) from error
    finally:
        await file.close()

    if not created_batches or any(batch.batch_id is None for batch in created_batches):
        raise HTTPException(
            status_code=500, detail="Não foi possível concluir a operação."
        )
    return BatchCreatedResponse(batches=created_batches)


@router.get(
    "/batches",
    response_model=list[ReportCardBatchListItem],
    dependencies=[Depends(require_super_user)],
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
            password=batch.password,
        )
        for batch in batches
    ]


@router.get("/options", response_model=ReportCardSelectionOptions)
async def report_card_selection_options(
    session: SessionDependency,
    _user: Annotated[User, Depends(get_current_user)],
) -> ReportCardSelectionOptions:
    try:
        options = await list_report_card_selection_options(session)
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
)
async def delete_report_card_batch_endpoint(
    batch_id: int,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> ReportCardBatchDeletionResponse:
    try:
        result = await delete_report_card_batch(
            session, batch_id, actor_from_user(super_user)
        )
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
    except CourseNotFound:
        raise HTTPException(status_code=404, detail="Curso não encontrado.") from None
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
)
async def update_current_period(
    data: AcademicPeriodPayload,
    session: SessionDependency,
    super_user: Annotated[User, Depends(require_super_user)],
) -> AcademicPeriodPayload:
    period = await set_current_academic_period(
        session,
        data.academic_year,
        data.academic_term,
        actor_from_user(super_user),
    )
    return AcademicPeriodPayload(
        academic_year=period.academic_year, academic_term=period.academic_term
    )
