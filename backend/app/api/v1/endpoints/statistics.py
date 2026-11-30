from math import ceil
from uuid import UUID

from fastapi import APIRouter, Query, Request, status

from app.core.exceptions import NotFoundError
from app.dependencies.auth import CurrentUser, DataEntryUser, ReviewerUser, SessionDep
from app.dependencies.request import client_ip
from app.models.statistic import StatisticStatus
from app.repositories.statistic import SourceRepository, StatisticRepository
from app.schemas.common import ApiResponse, PaginationMeta, success_response
from app.schemas.statistic import (
    StatisticCreate,
    StatisticRead,
    StatisticReview,
    StatisticRevisionCreate,
    StatisticSourceCreate,
    StatisticSourceRead,
    StatisticUpdate,
)
from app.services.statistic import StatisticService

router = APIRouter(tags=["Statistics"])


@router.get("/sources", response_model=ApiResponse[list[StatisticSourceRead]])
async def list_sources(
    session: SessionDep,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
) -> ApiResponse[list[StatisticSourceRead]]:
    sources, total = await SourceRepository(session).list_sources(
        page=page, page_size=page_size, bank_id=current_user.bank_id
    )
    return success_response(
        [StatisticSourceRead.model_validate(source) for source in sources],
        meta={
            "pagination": PaginationMeta(
                page=page,
                page_size=page_size,
                total=total,
                pages=ceil(total / page_size) if total else 0,
            ).model_dump()
        },
    )


@router.post(
    "/sources",
    response_model=ApiResponse[StatisticSourceRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_source(
    payload: StatisticSourceCreate,
    request: Request,
    session: SessionDep,
    data_entry_user: DataEntryUser,
) -> ApiResponse[StatisticSourceRead]:
    source = await StatisticService(session).create_source(
        payload, actor=data_entry_user, ip_address=client_ip(request)
    )
    return success_response(StatisticSourceRead.model_validate(source))


@router.get("/statistics", response_model=ApiResponse[list[StatisticRead]])
async def list_statistics(
    session: SessionDep,
    current_user: CurrentUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    bank_id: UUID | None = None,
    metric_code: str | None = Query(default=None, max_length=80),
    year: int | None = Query(default=None, ge=1900, le=2500),
    statistic_status: StatisticStatus | None = Query(default=None, alias="status"),
    current_verified_only: bool = False,
) -> ApiResponse[list[StatisticRead]]:
    scoped_bank_id = current_user.bank_id or bank_id
    values, total = await StatisticRepository(session).list_values(
        page=page,
        page_size=page_size,
        bank_id=scoped_bank_id,
        metric_code=metric_code,
        year=year,
        status=statistic_status,
        current_verified_only=current_verified_only,
    )
    return success_response(
        [StatisticRead.model_validate(value) for value in values],
        meta={
            "pagination": PaginationMeta(
                page=page,
                page_size=page_size,
                total=total,
                pages=ceil(total / page_size) if total else 0,
            ).model_dump()
        },
    )


@router.get("/statistics/{statistic_id}", response_model=ApiResponse[StatisticRead])
async def get_statistic(
    statistic_id: UUID, session: SessionDep, current_user: CurrentUser
) -> ApiResponse[StatisticRead]:
    statistic = await StatisticRepository(session).get_by_id(statistic_id)
    if not statistic:
        raise NotFoundError("statistic", statistic_id)
    if current_user.bank_id and statistic.bank_id != current_user.bank_id:
        from app.core.exceptions import AuthorizationError

        raise AuthorizationError()
    return success_response(StatisticRead.model_validate(statistic))


@router.post(
    "/statistics",
    response_model=ApiResponse[StatisticRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_statistic(
    payload: StatisticCreate,
    request: Request,
    session: SessionDep,
    data_entry_user: DataEntryUser,
) -> ApiResponse[StatisticRead]:
    statistic = await StatisticService(session).create(
        payload, actor=data_entry_user, ip_address=client_ip(request)
    )
    return success_response(StatisticRead.model_validate(statistic))


@router.patch("/statistics/{statistic_id}", response_model=ApiResponse[StatisticRead])
async def update_statistic(
    statistic_id: UUID,
    payload: StatisticUpdate,
    request: Request,
    session: SessionDep,
    data_entry_user: DataEntryUser,
) -> ApiResponse[StatisticRead]:
    statistic = await StatisticService(session).update(
        statistic_id,
        payload,
        actor=data_entry_user,
        ip_address=client_ip(request),
    )
    return success_response(StatisticRead.model_validate(statistic))


@router.post("/statistics/{statistic_id}/submit", response_model=ApiResponse[StatisticRead])
async def submit_statistic(
    statistic_id: UUID,
    request: Request,
    session: SessionDep,
    data_entry_user: DataEntryUser,
) -> ApiResponse[StatisticRead]:
    statistic = await StatisticService(session).submit(
        statistic_id, actor=data_entry_user, ip_address=client_ip(request)
    )
    return success_response(StatisticRead.model_validate(statistic))


@router.post(
    "/statistics/{statistic_id}/revisions",
    response_model=ApiResponse[StatisticRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_statistic_revision(
    statistic_id: UUID,
    payload: StatisticRevisionCreate,
    request: Request,
    session: SessionDep,
    data_entry_user: DataEntryUser,
) -> ApiResponse[StatisticRead]:
    statistic = await StatisticService(session).create_revision(
        statistic_id,
        payload,
        actor=data_entry_user,
        ip_address=client_ip(request),
    )
    return success_response(StatisticRead.model_validate(statistic))


@router.post(
    "/statistics/{statistic_id}/review-requests",
    response_model=ApiResponse[StatisticRead],
    status_code=status.HTTP_201_CREATED,
)
async def request_statistic_review(
    statistic_id: UUID,
    payload: StatisticRevisionCreate,
    request: Request,
    session: SessionDep,
    current_user: CurrentUser,
) -> ApiResponse[StatisticRead]:
    statistic = await StatisticService(session).request_review(
        statistic_id,
        payload,
        actor=current_user,
        ip_address=client_ip(request),
    )
    return success_response(StatisticRead.model_validate(statistic))


@router.post("/statistics/{statistic_id}/approve", response_model=ApiResponse[StatisticRead])
async def approve_statistic(
    statistic_id: UUID,
    payload: StatisticReview,
    request: Request,
    session: SessionDep,
    reviewer: ReviewerUser,
) -> ApiResponse[StatisticRead]:
    statistic = await StatisticService(session).approve(
        statistic_id, payload, actor=reviewer, ip_address=client_ip(request)
    )
    return success_response(StatisticRead.model_validate(statistic))


@router.post("/statistics/{statistic_id}/reject", response_model=ApiResponse[StatisticRead])
async def reject_statistic(
    statistic_id: UUID,
    payload: StatisticReview,
    request: Request,
    session: SessionDep,
    reviewer: ReviewerUser,
) -> ApiResponse[StatisticRead]:
    statistic = await StatisticService(session).reject(
        statistic_id, payload, actor=reviewer, ip_address=client_ip(request)
    )
    return success_response(StatisticRead.model_validate(statistic))
