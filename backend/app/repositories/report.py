from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.audit import AuditLog
from app.models.bank import Bank
from app.models.statistic import (
    MetricDefinition,
    QualityConfidence,
    ReportingPeriod,
    StatisticStatus,
    StatisticValue,
)


class ReportRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_verified_values(
        self,
        *,
        bank_id: UUID | None,
        year_from: int | None,
        year_to: int | None,
        metric_code: str | None,
        confidence: QualityConfidence | None,
    ) -> list[StatisticValue]:
        statement = (
            select(StatisticValue)
            .join(Bank, Bank.id == StatisticValue.bank_id)
            .join(ReportingPeriod, ReportingPeriod.id == StatisticValue.reporting_period_id)
            .join(MetricDefinition, MetricDefinition.id == StatisticValue.metric_id)
            .where(
                StatisticValue.status == StatisticStatus.VERIFIED,
                StatisticValue.is_current_approved.is_(True),
            )
            .options(
                selectinload(StatisticValue.bank),
                selectinload(StatisticValue.reporting_period),
                selectinload(StatisticValue.metric),
                selectinload(StatisticValue.unit),
                selectinload(StatisticValue.currency),
                selectinload(StatisticValue.source),
            )
        )
        if bank_id is not None:
            statement = statement.where(StatisticValue.bank_id == bank_id)
        if year_from is not None:
            statement = statement.where(ReportingPeriod.year >= year_from)
        if year_to is not None:
            statement = statement.where(ReportingPeriod.year <= year_to)
        if metric_code:
            statement = statement.where(MetricDefinition.code == metric_code)
        if confidence is not None:
            statement = statement.where(StatisticValue.quality_confidence == confidence)
        result = await self.session.execute(
            statement.order_by(Bank.name_en, ReportingPeriod.year, MetricDefinition.name_en)
        )
        return list(result.scalars().unique().all())

    async def list_recent_exports(self, *, limit: int = 8) -> list[AuditLog]:
        result = await self.session.execute(
            select(AuditLog)
            .where(
                AuditLog.action == "REPORT_EXPORTED",
                AuditLog.entity_type == "report",
            )
            .order_by(AuditLog.occurred_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())
