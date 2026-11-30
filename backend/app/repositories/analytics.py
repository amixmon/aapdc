from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.bank import Bank
from app.models.operations import BankInfrastructure, BranchStatistic
from app.models.statistic import (
    MetricDefinition,
    ReportingPeriod,
    StatisticStatus,
    StatisticValue,
)


class AnalyticsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_banks(self, bank_ids: list[UUID] | None = None) -> list[Bank]:
        statement = select(Bank).options(selectinload(Bank.profile)).order_by(Bank.name_en)
        if bank_ids:
            statement = statement.where(Bank.id.in_(bank_ids))
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def get_bank(self, bank_id: UUID) -> Bank | None:
        result = await self.session.execute(
            select(Bank).where(Bank.id == bank_id).options(selectinload(Bank.profile))
        )
        return result.scalar_one_or_none()

    async def list_verified_values(
        self,
        *,
        bank_ids: list[UUID] | None = None,
        metric_codes: list[str] | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
    ) -> list[StatisticValue]:
        statement = (
            select(StatisticValue)
            .where(
                StatisticValue.status == StatisticStatus.VERIFIED,
                StatisticValue.is_current_approved.is_(True),
            )
            .options(
                selectinload(StatisticValue.bank).selectinload(Bank.profile),
                selectinload(StatisticValue.reporting_period),
                selectinload(StatisticValue.metric).selectinload(MetricDefinition.default_unit),
                selectinload(StatisticValue.unit),
                selectinload(StatisticValue.source),
            )
        )
        if bank_ids:
            statement = statement.where(StatisticValue.bank_id.in_(bank_ids))
        if metric_codes:
            statement = statement.join(StatisticValue.metric).where(
                MetricDefinition.code.in_(metric_codes)
            )
        if year_from is not None or year_to is not None:
            statement = statement.join(StatisticValue.reporting_period)
            if year_from is not None:
                statement = statement.where(ReportingPeriod.year >= year_from)
            if year_to is not None:
                statement = statement.where(ReportingPeriod.year <= year_to)
        result = await self.session.execute(
            statement.order_by(
                StatisticValue.bank_id,
                StatisticValue.metric_id,
                StatisticValue.reporting_period_id,
            )
        )
        return list(result.scalars().unique().all())

    async def list_branches(
        self,
        *,
        bank_ids: list[UUID] | None = None,
        year_from: int | None = None,
        year_to: int | None = None,
    ) -> list[BranchStatistic]:
        statement = select(BranchStatistic).options(
            selectinload(BranchStatistic.reporting_period),
            selectinload(BranchStatistic.source),
        )
        if bank_ids:
            statement = statement.where(BranchStatistic.bank_id.in_(bank_ids))
        if year_from is not None or year_to is not None:
            statement = statement.join(BranchStatistic.reporting_period)
            if year_from is not None:
                statement = statement.where(ReportingPeriod.year >= year_from)
            if year_to is not None:
                statement = statement.where(ReportingPeriod.year <= year_to)
        result = await self.session.execute(
            statement.order_by(BranchStatistic.bank_id, BranchStatistic.reporting_period_id)
        )
        return list(result.scalars().unique().all())

    async def list_infrastructure(self, bank_id: UUID) -> list[BankInfrastructure]:
        result = await self.session.execute(
            select(BankInfrastructure)
            .where(BankInfrastructure.bank_id == bank_id)
            .options(selectinload(BankInfrastructure.source))
            .order_by(BankInfrastructure.created_at.desc())
        )
        return list(result.scalars().all())
