from uuid import UUID

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import Response

from app.dependencies.auth import ImportManager, SessionDep
from app.schemas.common import ApiResponse, success_response
from app.schemas.data_import import ImportBatchRead
from app.services.data_import import DataImportService

router = APIRouter(prefix="/imports", tags=["Data imports"])


@router.get("", response_model=ApiResponse[list[ImportBatchRead]])
async def list_imports(session: SessionDep, _: ImportManager) -> ApiResponse[list[ImportBatchRead]]:
    return success_response(await DataImportService(session).list_batches())


@router.post("/preview", response_model=ApiResponse[ImportBatchRead])
async def preview_import(
    session: SessionDep, actor: ImportManager, file: UploadFile = File(...)
) -> ApiResponse[ImportBatchRead]:
    return success_response(
        await DataImportService(session).preview(
            filename=file.filename or "upload", content=await file.read(), actor=actor
        )
    )


@router.post("/{batch_id}/commit", response_model=ApiResponse[ImportBatchRead])
async def commit_import(
    batch_id: UUID, session: SessionDep, actor: ImportManager
) -> ApiResponse[ImportBatchRead]:
    return success_response(await DataImportService(session).commit(batch_id, actor))


@router.get("/{batch_id}/errors")
async def import_errors(batch_id: UUID, session: SessionDep, _: ImportManager) -> Response:
    return Response(
        await DataImportService(session).error_csv(batch_id),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="import-errors.csv"'},
    )
