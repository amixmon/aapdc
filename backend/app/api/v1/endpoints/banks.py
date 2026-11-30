from math import ceil
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, File, Query, Request, UploadFile, status
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.core.exceptions import NotFoundError
from app.dependencies.auth import AdminUser, CurrentUser, SessionDep, enforce_bank_scope
from app.dependencies.request import client_ip
from app.repositories.bank import BankRepository
from app.schemas.bank import BankCreate, BankRead, BankUpdate
from app.schemas.common import ApiResponse, PaginationMeta, success_response
from app.services.bank import BankService
from app.services.bank_logo import BankLogoStorage

router = APIRouter(prefix="/banks", tags=["Banks"])


@router.get("", response_model=ApiResponse[list[BankRead]])
async def list_banks(
    session: SessionDep,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    search: str | None = Query(default=None, max_length=200),
    active_only: bool = False,
) -> ApiResponse[list[BankRead]]:
    if current_user.bank_id is not None:
        scoped = await BankRepository(session).get_by_id(current_user.bank_id)
        banks = [scoped] if scoped else []
        total = len(banks)
    else:
        banks, total = await BankRepository(session).list(
            page=page, page_size=page_size, search=search, active_only=active_only
        )
    pagination = PaginationMeta(
        page=page,
        page_size=page_size,
        total=total,
        pages=ceil(total / page_size) if total else 0,
    )
    return success_response(
        [BankRead.model_validate(bank) for bank in banks],
        meta={"pagination": pagination.model_dump()},
    )


@router.get("/{bank_id}", response_model=ApiResponse[BankRead])
async def get_bank(
    bank_id: UUID, session: SessionDep, current_user: CurrentUser
) -> ApiResponse[BankRead]:
    enforce_bank_scope(current_user, bank_id)
    bank = await BankRepository(session).get_by_id(bank_id)
    if not bank:
        raise NotFoundError("bank", bank_id)
    return success_response(BankRead.model_validate(bank))


@router.post("", response_model=ApiResponse[BankRead], status_code=status.HTTP_201_CREATED)
async def create_bank(
    payload: BankCreate,
    request: Request,
    session: SessionDep,
    administrator: AdminUser,
) -> ApiResponse[BankRead]:
    bank = await BankService(session).create(
        payload,
        actor_user_id=administrator.id,
        ip_address=client_ip(request),
    )
    return success_response(BankRead.model_validate(bank))


@router.patch("/{bank_id}", response_model=ApiResponse[BankRead])
async def update_bank(
    bank_id: UUID,
    payload: BankUpdate,
    request: Request,
    session: SessionDep,
    administrator: AdminUser,
) -> ApiResponse[BankRead]:
    bank = await BankService(session).update(
        bank_id,
        payload,
        actor_user_id=administrator.id,
        ip_address=client_ip(request),
    )
    return success_response(BankRead.model_validate(bank))


@router.post("/{bank_id}/logo", response_model=ApiResponse[BankRead])
async def upload_bank_logo(
    bank_id: UUID,
    request: Request,
    background_tasks: BackgroundTasks,
    session: SessionDep,
    administrator: AdminUser,
    logo: UploadFile = File(...),
) -> ApiResponse[BankRead]:
    settings = get_settings()
    storage = BankLogoStorage(
        settings.media_root,
        max_upload_bytes=settings.bank_logo_max_upload_bytes,
        max_dimension=settings.bank_logo_max_dimension,
        webp_quality=settings.bank_logo_webp_quality,
    )
    try:
        content = await logo.read(settings.bank_logo_max_upload_bytes + 1)
    finally:
        await logo.close()
    stored_logo = await run_in_threadpool(
        storage.store,
        bank_id,
        content,
        logo.content_type,
    )
    try:
        bank, previous_path = await BankService(session).update_logo(
            bank_id,
            stored_logo,
            actor_user_id=administrator.id,
            ip_address=client_ip(request),
        )
    except Exception:
        await run_in_threadpool(storage.delete, stored_logo.relative_path)
        raise
    if previous_path:
        background_tasks.add_task(storage.delete, previous_path)
    return success_response(BankRead.model_validate(bank))
