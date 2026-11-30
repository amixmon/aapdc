from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog


class AuditRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list(
        self,
        *,
        page: int,
        page_size: int,
        action: str | None = None,
        entity_type: str | None = None,
        actor_user_id: UUID | None = None,
    ) -> tuple[list[AuditLog], int]:
        statement = select(AuditLog)
        if action:
            statement = statement.where(AuditLog.action == action.upper())
        if entity_type:
            statement = statement.where(AuditLog.entity_type == entity_type.lower())
        if actor_user_id:
            statement = statement.where(AuditLog.actor_user_id == actor_user_id)

        total = int(
            (
                await self.session.execute(
                    select(func.count()).select_from(statement.order_by(None).subquery())
                )
            ).scalar_one()
        )
        result = await self.session.execute(
            statement.order_by(AuditLog.occurred_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(result.scalars().all()), total
