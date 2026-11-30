from pydantic import BaseModel

from app.schemas.statistic import StatisticSourceRead


class DocumentCoverageRead(BaseModel):
    year: int
    calendar_system: str
    expected_banks: int
    banks_with_documents: int
    percentage: float
    missing_bank_ids: list[str]
    missing_bank_names: list[str]


class DocumentListRead(BaseModel):
    documents: list[StatisticSourceRead]
    coverage: DocumentCoverageRead | None = None
