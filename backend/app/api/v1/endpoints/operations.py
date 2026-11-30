from uuid import UUID

from fastapi import APIRouter, Request, status

from app.dependencies.auth import CurrentUser, DataEntryUser, SessionDep, enforce_bank_scope
from app.dependencies.request import client_ip
from app.repositories.operations import OperationsRepository
from app.schemas.common import ApiResponse, success_response
from app.schemas.operations import (
    BranchStatisticCreate,
    BranchStatisticRead,
    InfrastructureCreate,
    InfrastructureRead,
)
from app.services.operations import OperationsService

router = APIRouter(prefix="/banks/{bank_id}", tags=["Bank operations"])


@router.get("/branches", response_model=ApiResponse[list[BranchStatisticRead]])
async def list_branch_statistics(
    bank_id: UUID, session: SessionDep, current_user: CurrentUser
) -> ApiResponse[list[BranchStatisticRead]]:
    enforce_bank_scope(current_user, bank_id)
    records = await OperationsRepository(session).list_branches(bank_id)
    return success_response([BranchStatisticRead.model_validate(record) for record in records])


@router.post(
    "/branches",
    response_model=ApiResponse[BranchStatisticRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_branch_statistic(
    bank_id: UUID,
    payload: BranchStatisticCreate,
    request: Request,
    session: SessionDep,
    data_entry_user: DataEntryUser,
) -> ApiResponse[BranchStatisticRead]:
    enforce_bank_scope(data_entry_user, bank_id)
    record = await OperationsService(session).create_branch_statistic(
        bank_id,
        payload,
        actor=data_entry_user,
        ip_address=client_ip(request),
    )
    return success_response(BranchStatisticRead.model_validate(record))


@router.get("/infrastructure", response_model=ApiResponse[list[InfrastructureRead]])
async def list_infrastructure(
    bank_id: UUID, session: SessionDep, current_user: CurrentUser
) -> ApiResponse[list[InfrastructureRead]]:
    enforce_bank_scope(current_user, bank_id)
    records = await OperationsRepository(session).list_infrastructure(bank_id)
    return success_response([InfrastructureRead.model_validate(record) for record in records])


@router.post(
    "/infrastructure",
    response_model=ApiResponse[InfrastructureRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_infrastructure(
    bank_id: UUID,
    payload: InfrastructureCreate,
    request: Request,
    session: SessionDep,
    data_entry_user: DataEntryUser,
) -> ApiResponse[InfrastructureRead]:
    enforce_bank_scope(data_entry_user, bank_id)
    record = await OperationsService(session).create_infrastructure(
        bank_id,
        payload,
        actor=data_entry_user,
        ip_address=client_ip(request),
    )
    return success_response(InfrastructureRead.model_validate(record))
