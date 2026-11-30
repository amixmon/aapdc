from datetime import date, datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    computed_field,
    field_validator,
    model_validator,
)

from app.core.config import get_settings
from app.models.bank import BankType, OwnershipType


class BankProfileInput(BaseModel):
    year_established: int | None = Field(default=None, ge=1800, le=2500)
    establishment_calendar: str | None = Field(default=None, max_length=20)
    operational_start_date: date | None = None
    headquarters_address: str | None = None
    addis_ababa_sub_city: str | None = Field(default=None, max_length=100)
    website: HttpUrl | None = None
    notes: str | None = None


class BankProfileRead(BankProfileInput):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    bank_id: UUID
    created_at: datetime
    updated_at: datetime


class BankCreate(BaseModel):
    code: str = Field(min_length=2, max_length=30, pattern=r"^[A-Za-z0-9_]+$")
    name_en: str = Field(min_length=2, max_length=200)
    name_am: str | None = Field(default=None, max_length=200)
    short_name: str | None = Field(default=None, max_length=80)
    bank_type: BankType = BankType.COMMERCIAL
    ownership_type: OwnershipType = OwnershipType.PRIVATE
    is_active: bool = True
    profile: BankProfileInput | None = None

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()


class BankUpdate(BaseModel):
    name_en: str | None = Field(default=None, min_length=2, max_length=200)
    name_am: str | None = Field(default=None, max_length=200)
    short_name: str | None = Field(default=None, max_length=80)
    bank_type: BankType | None = None
    ownership_type: OwnershipType | None = None
    is_active: bool | None = None
    profile: BankProfileInput | None = None

    @model_validator(mode="after")
    def require_change(self) -> "BankUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be supplied")
        return self


class BankRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name_en: str
    name_am: str | None
    short_name: str | None
    bank_type: str
    ownership_type: str
    is_active: bool
    logo_path: str | None = Field(default=None, exclude=True, repr=False)
    logo_width: int | None
    logo_height: int | None
    logo_size_bytes: int | None
    profile: BankProfileRead | None
    created_at: datetime
    updated_at: datetime

    @computed_field
    def logo_url(self) -> str | None:
        prefix = get_settings().api_v1_prefix
        return f"{prefix}/media/{self.logo_path}" if self.logo_path else None
