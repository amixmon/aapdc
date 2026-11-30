from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from app.models.data_import import ImportBatchStatus, ImportRowStatus


class ImportRowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    row_number: int
    record_type: str
    bank_code: str | None
    raw_year: str | None
    raw_label: str | None
    raw_value: str | None
    raw_unit: str | None
    normalized_data: dict[str, object] | None
    issues: list[str]
    status: ImportRowStatus


class ImportBatchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    source_type: str
    source_name: str
    status: ImportBatchStatus
    total_rows: int
    ready_rows: int
    review_rows: int
    error_rows: int
    imported_rows: int
    created_at: datetime
    rows: list[ImportRowRead]
