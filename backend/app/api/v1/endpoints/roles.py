from fastapi import APIRouter

from app.dependencies.auth import AdminUser, SessionDep
from app.repositories.user import RoleRepository
from app.schemas.common import ApiResponse, success_response
from app.schemas.role import RoleRead

router = APIRouter(prefix="/roles", tags=["Role administration"])


@router.get("", response_model=ApiResponse[list[RoleRead]])
async def list_roles(session: SessionDep, _: AdminUser) -> ApiResponse[list[RoleRead]]:
    roles = await RoleRepository(session).list()
    return success_response([RoleRead.model_validate(role) for role in roles])
