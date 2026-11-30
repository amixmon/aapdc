from fastapi import APIRouter, Request, status

from app.core.config import get_settings
from app.dependencies.auth import CurrentUser, SessionDep
from app.dependencies.request import client_ip
from app.schemas.auth import LoginRequest, LogoutRequest, RefreshRequest, TokenPair
from app.schemas.common import ApiResponse, success_response
from app.schemas.user import UserRead
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=ApiResponse[TokenPair])
async def login(
    payload: LoginRequest, request: Request, session: SessionDep
) -> ApiResponse[TokenPair]:
    tokens = await AuthService(session, get_settings()).login(
        str(payload.email), payload.password, ip_address=client_ip(request)
    )
    return success_response(tokens)


@router.post("/refresh", response_model=ApiResponse[TokenPair])
async def refresh(
    payload: RefreshRequest, request: Request, session: SessionDep
) -> ApiResponse[TokenPair]:
    tokens = await AuthService(session, get_settings()).refresh(
        payload.refresh_token, ip_address=client_ip(request)
    )
    return success_response(tokens)


@router.post(
    "/logout",
    response_model=ApiResponse[dict[str, bool]],
    status_code=status.HTTP_200_OK,
)
async def logout(
    payload: LogoutRequest,
    request: Request,
    session: SessionDep,
    current_user: CurrentUser,
) -> ApiResponse[dict[str, bool]]:
    await AuthService(session, get_settings()).logout(
        payload.refresh_token,
        actor_user_id=current_user.id,
        ip_address=client_ip(request),
    )
    return success_response({"logged_out": True})


@router.get("/me", response_model=ApiResponse[UserRead])
async def me(current_user: CurrentUser) -> ApiResponse[UserRead]:
    return success_response(UserRead.model_validate(current_user))
