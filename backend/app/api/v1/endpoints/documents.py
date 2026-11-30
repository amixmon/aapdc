from uuid import UUID

from fastapi import APIRouter, File, Form, Query, UploadFile
from fastapi.responses import FileResponse

from app.core.config import get_settings
from app.dependencies.auth import CurrentUser, DataEntryUser, SessionDep
from app.models.statistic import CalendarSystem
from app.schemas.common import ApiResponse, success_response
from app.schemas.document import DocumentCoverageRead
from app.schemas.statistic import StatisticSourceRead
from app.services.document import DocumentService
from app.services.document_storage import DocumentStorage

router = APIRouter(prefix="/documents", tags=["Source documents"])


def _service(session: SessionDep) -> DocumentService:
    settings = get_settings()
    return DocumentService(
        session,
        DocumentStorage(settings.media_root, settings.document_max_upload_bytes),
    )


@router.get("", response_model=ApiResponse[list[StatisticSourceRead]])
async def list_documents(
    session: SessionDep,
    current_user: CurrentUser,
    bank_id: UUID | None = None,
    year: int | None = Query(default=None, ge=1900, le=2500),
    calendar_system: CalendarSystem = CalendarSystem.ETHIOPIAN,
) -> ApiResponse[list[StatisticSourceRead]]:
    documents = await _service(session).list_documents(
        actor=current_user,
        bank_id=bank_id,
        year=year,
        calendar_system=calendar_system,
    )
    return success_response(
        [StatisticSourceRead.model_validate(document) for document in documents]
    )


@router.get("/coverage", response_model=ApiResponse[DocumentCoverageRead])
async def document_coverage(
    session: SessionDep,
    current_user: CurrentUser,
    year: int = Query(ge=1900, le=2500),
    calendar_system: CalendarSystem = CalendarSystem.ETHIOPIAN,
) -> ApiResponse[DocumentCoverageRead]:
    return success_response(
        await _service(session).coverage(
            actor=current_user, year=year, calendar_system=calendar_system
        )
    )


@router.post("", response_model=ApiResponse[StatisticSourceRead])
async def upload_document(
    session: SessionDep,
    actor: DataEntryUser,
    bank_id: UUID = Form(),
    year: int = Form(ge=1900, le=2500),
    calendar_system: CalendarSystem = Form(default=CalendarSystem.ETHIOPIAN),
    title: str = Form(min_length=2, max_length=300),
    notes: str | None = Form(default=None, max_length=2000),
    file: UploadFile = File(...),
) -> ApiResponse[StatisticSourceRead]:
    settings = get_settings()
    try:
        content = await file.read(settings.document_max_upload_bytes + 1)
    finally:
        await file.close()
    service = _service(session)
    document = await service.upload(
        actor=actor,
        bank_id=bank_id,
        year=year,
        calendar_system=calendar_system,
        title=title,
        notes=notes,
        filename=file.filename or "document",
        content=content,
    )
    return success_response(StatisticSourceRead.model_validate(document))


@router.get("/{document_id}/download")
async def download_document(
    document_id: UUID, session: SessionDep, current_user: CurrentUser
) -> FileResponse:
    path, source = await _service(session).get_download(document_id, current_user)
    return FileResponse(
        path=path,
        media_type=source.mime_type,
        filename=source.document_name or path.name,
    )
