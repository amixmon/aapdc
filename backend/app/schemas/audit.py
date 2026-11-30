from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    actor_user_id: UUID | None
    action: str
    entity_type: str
    entity_id: str | None
    old_values: dict[str, object] | None
    new_values: dict[str, object] | None
    reason: str | None
    ip_address: str | None
    occurred_at: datetime
