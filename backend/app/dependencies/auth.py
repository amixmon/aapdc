from collections.abc import Awaitable, Callable
from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.permissions import Permission
from app.core.security import decode_token
from app.db.session import get_db_session
from app.models.user import User, UserStatus
from app.repositories.user import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)

SessionDep = Annotated[AsyncSession, Depends(get_db_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


async def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: SessionDep,
    settings: SettingsDep,
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AuthenticationError()
    payload = decode_token(credentials.credentials, expected_type="access", settings=settings)
    try:
        user_id = UUID(str(payload["sub"]))
    except (TypeError, ValueError) as exc:
        raise AuthenticationError("The token subject is invalid") from exc

    user = await UserRepository(session).get_by_id(user_id)
    if not user or user.status != UserStatus.ACTIVE:
        raise AuthenticationError("The account is not active")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def enforce_bank_scope(user: User, bank_id: UUID) -> None:
    if user.bank_id is not None and user.bank_id != bank_id:
        raise AuthorizationError("Your account is limited to its assigned bank")


def require_roles(*allowed_roles: str) -> Callable[[User], Awaitable[User]]:
    async def role_guard(current_user: CurrentUser) -> User:
        if not current_user.has_role(*allowed_roles):
            raise AuthorizationError()
        return current_user

    return role_guard


def require_permissions(*required: Permission) -> Callable[[User], Awaitable[User]]:
    async def permission_guard(current_user: CurrentUser) -> User:
        if not {permission.value for permission in required}.issubset(current_user.permissions):
            raise AuthorizationError()
        return current_user

    return permission_guard


AdminUser = Annotated[User, Depends(require_roles("ADMIN"))]
DataEntryUser = Annotated[User, Depends(require_roles("ADMIN", "DATA_ENTRY_OFFICER"))]
ReviewerUser = Annotated[User, Depends(require_roles("ADMIN", "REVIEWER"))]
ImportManager = Annotated[User, Depends(require_permissions(Permission.MANAGE_IMPORTS))]
CycleManager = Annotated[User, Depends(require_permissions(Permission.MANAGE_CYCLES))]
ReportExporter = Annotated[User, Depends(require_permissions(Permission.EXPORT_REPORTS))]
