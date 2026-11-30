from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.models.statistic import MetricValueType, UnitCategory


class UnitRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name_en: str
    name_am: str | None
    symbol: str | None
    category: UnitCategory
    multiplier_to_base: Decimal
    is_active: bool


class UnitCreate(BaseModel):
    code: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_]+$")
    name_en: str = Field(min_length=2, max_length=120)
    name_am: str | None = Field(default=None, max_length=120)
    symbol: str | None = Field(default=None, max_length=30)
    category: UnitCategory
    multiplier_to_base: Decimal = Field(default=Decimal("1"), gt=0)
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()


class CurrencyRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name_en: str
    name_am: str | None
    symbol: str | None
    decimal_places: int
    is_active: bool


class CurrencyCreate(BaseModel):
    code: str = Field(min_length=3, max_length=3, pattern=r"^[A-Za-z]{3}$")
    name_en: str = Field(min_length=2, max_length=100)
    name_am: str | None = Field(default=None, max_length=100)
    symbol: str | None = Field(default=None, max_length=12)
    decimal_places: int = Field(default=2, ge=0, le=6)
    is_active: bool = True

    @field_validator("code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()


class MetricRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name_en: str
    name_am: str | None
    category: str
    value_type: MetricValueType
    default_unit: UnitRead
    default_currency: CurrencyRead | None
    is_percentage: bool
    is_required: bool
    allow_negative: bool
    minimum_value: Decimal | None
    maximum_value: Decimal | None
    description: str | None
    is_active: bool


class MetricCreate(BaseModel):
    code: str = Field(min_length=2, max_length=80, pattern=r"^[A-Za-z0-9_]+$")
    name_en: str = Field(min_length=2, max_length=160)
    name_am: str | None = Field(default=None, max_length=160)
    category: str = Field(min_length=2, max_length=80)
    value_type: MetricValueType
    default_unit_code: str = Field(min_length=1, max_length=40)
    default_currency_code: str | None = Field(default=None, min_length=3, max_length=3)
    is_percentage: bool = False
    is_required: bool = False
    allow_negative: bool = False
    minimum_value: Decimal | None = None
    maximum_value: Decimal | None = None
    description: str | None = None
    is_active: bool = True

    @field_validator("code", "default_unit_code")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()

    @field_validator("default_currency_code")
    @classmethod
    def normalize_optional_code(cls, value: str | None) -> str | None:
        return value.strip().upper() if value else None

    @model_validator(mode="after")
    def validate_bounds(self) -> "MetricCreate":
        if (
            self.minimum_value is not None
            and self.maximum_value is not None
            and self.minimum_value > self.maximum_value
        ):
            raise ValueError("minimum_value cannot be greater than maximum_value")
        if self.value_type == MetricValueType.PERCENTAGE and not self.is_percentage:
            self.is_percentage = True
        return self


class MetricUpdate(BaseModel):
    name_en: str | None = Field(default=None, min_length=2, max_length=160)
    name_am: str | None = Field(default=None, max_length=160)
    category: str | None = Field(default=None, min_length=2, max_length=80)
    default_unit_code: str | None = Field(default=None, min_length=1, max_length=40)
    default_currency_code: str | None = Field(default=None, min_length=3, max_length=3)
    is_required: bool | None = None
    allow_negative: bool | None = None
    minimum_value: Decimal | None = None
    maximum_value: Decimal | None = None
    description: str | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def require_change(self) -> "MetricUpdate":
        if not self.model_fields_set:
            raise ValueError("At least one field must be supplied")
        return self


class CatalogSummary(BaseModel):
    metrics: list[MetricRead]
    units: list[UnitRead]
    currencies: list[CurrencyRead]
