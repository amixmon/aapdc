from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator

from app.models.user import UserStatus
from app.schemas.role import RoleRead


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    email: EmailStr
    full_name: str
    status: UserStatus
    last_login_at: datetime | None
    roles: list[RoleRead]
    role_codes: list[str]
    permissions: list[str]
    bank_id: UUID | None
    created_at: datetime
    updated_at: datetime


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=200)
    role_codes: list[str] = Field(min_length=1)
    password: str | None = Field(default=None, min_length=12, max_length=128)
    status: UserStatus = UserStatus.INVITED
    bank_id: UUID | None = None


class UserCreated(BaseModel):
    user: UserRead
    one_time_password: str | None = None


class PasswordResetResult(BaseModel):
    user_id: UUID
    one_time_password: str


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=200)
    role_codes: list[str] | None = Field(default=None, min_length=1)
    status: UserStatus | None = None
    bank_id: UUID | None = None

    @model_validator(mode="after")
    def require_change(self) -> "UserUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be supplied")
        return self
