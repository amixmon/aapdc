from math import ceil
from uuid import UUID

from fastapi import APIRouter, Query

from app.dependencies.auth import AdminUser, SessionDep
from app.repositories.audit import AuditRepository
from app.schemas.audit import AuditLogRead
from app.schemas.common import ApiResponse, PaginationMeta, success_response

router = APIRouter(prefix="/audit-logs", tags=["Audit"])


@router.get("", response_model=ApiResponse[list[AuditLogRead]])
async def list_audit_logs(
    session: SessionDep,
    _: AdminUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    action: str | None = Query(default=None, max_length=100),
    entity_type: str | None = Query(default=None, max_length=100),
    actor_user_id: UUID | None = None,
) -> ApiResponse[list[AuditLogRead]]:
    logs, total = await AuditRepository(session).list(
        page=page,
        page_size=page_size,
        action=action,
        entity_type=entity_type,
        actor_user_id=actor_user_id,
    )
    pagination = PaginationMeta(
        page=page,
        page_size=page_size,
        total=total,
        pages=ceil(total / page_size) if total else 0,
    )
    return success_response(
        [AuditLogRead.model_validate(log) for log in logs],
        meta={"pagination": pagination.model_dump()},
    )
