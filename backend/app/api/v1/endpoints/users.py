from math import ceil
from uuid import UUID

from fastapi import APIRouter, Query, Request, status

from app.dependencies.auth import AdminUser, SessionDep
from app.dependencies.request import client_ip
from app.models.user import UserStatus
from app.repositories.user import UserRepository
from app.schemas.common import ApiResponse, PaginationMeta, success_response
from app.schemas.user import (
    PasswordResetResult,
    UserCreate,
    UserCreated,
    UserRead,
    UserUpdate,
)
from app.services.user import UserService

router = APIRouter(prefix="/users", tags=["User administration"])


@router.get("", response_model=ApiResponse[list[UserRead]])
async def list_users(
    session: SessionDep,
    _: AdminUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    search: str | None = Query(default=None, max_length=200),
    role: str | None = Query(default=None, max_length=50),
    user_status: UserStatus | None = Query(default=None, alias="status"),
) -> ApiResponse[list[UserRead]]:
    users, total = await UserRepository(session).list_users(
        page=page,
        page_size=page_size,
        search=search,
        role_code=role,
        status=user_status,
    )
    pagination = PaginationMeta(
        page=page,
        page_size=page_size,
        total=total,
        pages=ceil(total / page_size) if total else 0,
    )
    return success_response(
        [UserRead.model_validate(user) for user in users],
        meta={"pagination": pagination.model_dump()},
    )


@router.post("", response_model=ApiResponse[UserCreated], status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate,
    request: Request,
    session: SessionDep,
    administrator: AdminUser,
) -> ApiResponse[UserCreated]:
    created = await UserService(session).create(
        payload,
        actor_user_id=administrator.id,
        ip_address=client_ip(request),
    )
    return success_response(created)


@router.patch("/{user_id}", response_model=ApiResponse[UserRead])
async def update_user(
    user_id: UUID,
    payload: UserUpdate,
    request: Request,
    session: SessionDep,
    administrator: AdminUser,
) -> ApiResponse[UserRead]:
    user = await UserService(session).update(
        user_id,
        payload,
        actor_user_id=administrator.id,
        ip_address=client_ip(request),
    )
    return success_response(UserRead.model_validate(user))


@router.post("/{user_id}/reset-password", response_model=ApiResponse[PasswordResetResult])
async def reset_user_password(
    user_id: UUID,
    request: Request,
    session: SessionDep,
    administrator: AdminUser,
) -> ApiResponse[PasswordResetResult]:
    result = await UserService(session).reset_password(
        user_id,
        actor_user_id=administrator.id,
        ip_address=client_ip(request),
    )
    return success_response(result)
