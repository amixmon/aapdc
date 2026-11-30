from typing import Literal

from pydantic import BaseModel, Field


class HealthStatus(BaseModel):
    status: Literal["ok", "ready", "not_ready"]
    environment: str
    components: dict[str, str] = Field(default_factory=dict)
