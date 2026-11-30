from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditLog


class AuditService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def record(
        self,
        *,
        action: str,
        entity_type: str,
        entity_id: object | None,
        actor_user_id: UUID | None,
        old_values: dict[str, object] | None = None,
        new_values: dict[str, object] | None = None,
        reason: str | None = None,
        ip_address: str | None = None,
    ) -> None:
        self.session.add(
            AuditLog(
                actor_user_id=actor_user_id,
                action=action,
                entity_type=entity_type,
                entity_id=str(entity_id) if entity_id is not None else None,
                old_values=old_values,
                new_values=new_values,
                reason=reason,
                ip_address=ip_address,
                occurred_at=datetime.now(UTC),
            )
        )
