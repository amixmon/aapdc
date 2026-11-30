from uuid import UUID

from pydantic import BaseModel, Field

from app.schemas.bank import BankRead
from app.schemas.operations import BranchStatisticRead, InfrastructureRead


class AnalyticsPoint(BaseModel):
    year: int
    calendar_system: str = "ETHIOPIAN"
    value: float


class GrowthPoint(BaseModel):
    year: int
    percentage: float | None


class DescriptiveSummary(BaseModel):
    count: int
    mean: float | None
    median: float | None
    minimum: float | None
    maximum: float | None
    variance: float | None
    standard_deviation: float | None
    range: float | None
    percentage_change: float | None
    cagr: float | None
    trend_slope: float | None
    yoy_growth: list[GrowthPoint] = Field(default_factory=list)


class MetricSeriesRead(BaseModel):
    metric_code: str
    metric_name: str
    unit_code: str
    points: list[AnalyticsPoint]
    summary: DescriptiveSummary
    observations: list[str] = Field(default_factory=list)


class RankingEntryRead(BaseModel):
    bank_id: UUID
    bank_name: str
    value: float
    year: int


class MetricRankingRead(BaseModel):
    metric_code: str
    metric_name: str
    unit_code: str
    entries: list[RankingEntryRead]


class BranchDistributionRead(BaseModel):
    addis_ababa: int
    regional: int
    nationwide: int
    banks_reporting: int


class CompletenessCellRead(BaseModel):
    bank_id: UUID
    bank_name: str
    year: int
    observed: int
    expected: int
    percentage: float
    missing_metric_codes: list[str]


class CompletenessRead(BaseModel):
    expected_metric_codes: list[str]
    observed: int
    expected: int
    percentage: float
    cells: list[CompletenessCellRead]


class DashboardKpisRead(BaseModel):
    total_banks: int
    banks_with_verified_data: int
    reporting_periods: int
    current_verified_records: int
    low_confidence_records: int


class DashboardAnalyticsRead(BaseModel):
    available_years: list[int]
    kpis: DashboardKpisRead
    metric_trends: list[MetricSeriesRead]
    rankings: list[MetricRankingRead]
    branch_distribution: BranchDistributionRead
    completeness: CompletenessRead
    observations: list[str]


class CorrelationRead(BaseModel):
    first_metric_code: str
    second_metric_code: str
    coefficient: float
    observations: int


class DataQualitySummaryRead(BaseModel):
    total: int
    low_confidence: int
    missing: int
    without_source: int


class BankAnalyticsRead(BaseModel):
    bank: BankRead
    available_years: list[int]
    metric_series: list[MetricSeriesRead]
    ratio_series: list[MetricSeriesRead]
    correlations: list[CorrelationRead]
    completeness: CompletenessRead
    quality: DataQualitySummaryRead
    branches: list[BranchStatisticRead]
    infrastructure: list[InfrastructureRead]
    observations: list[str]


class ComparisonSeriesRead(MetricSeriesRead):
    bank_id: UUID
    bank_name: str


class ComparisonAnalyticsRead(BaseModel):
    mode: str
    available_years: list[int]
    series: list[ComparisonSeriesRead]
    rankings: list[MetricRankingRead]
