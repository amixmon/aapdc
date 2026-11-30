from uuid import UUID

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sqlalchemy.sql.base import ExecutableOption

from app.models.statistic import (
    MetricDefinition,
    ReportingPeriod,
    StatisticSource,
    StatisticStatus,
    StatisticValue,
)


def _statistic_loaders() -> tuple[ExecutableOption, ...]:
    return (
        selectinload(StatisticValue.reporting_period),
        selectinload(StatisticValue.metric).selectinload(MetricDefinition.default_unit),
        selectinload(StatisticValue.metric).selectinload(MetricDefinition.default_currency),
        selectinload(StatisticValue.unit),
        selectinload(StatisticValue.currency),
        selectinload(StatisticValue.source),
    )


class StatisticRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, statistic_id: UUID) -> StatisticValue | None:
        result = await self.session.execute(
            select(StatisticValue)
            .where(StatisticValue.id == statistic_id)
            .options(*_statistic_loaders())
        )
        return result.scalar_one_or_none()

    async def list_values(
        self,
        *,
        page: int,
        page_size: int,
        bank_id: UUID | None = None,
        metric_code: str | None = None,
        year: int | None = None,
        status: StatisticStatus | None = None,
        current_verified_only: bool = False,
    ) -> tuple[list[StatisticValue], int]:
        statement = select(StatisticValue).options(*_statistic_loaders())
        if bank_id:
            statement = statement.where(StatisticValue.bank_id == bank_id)
        if metric_code:
            statement = statement.join(StatisticValue.metric).where(
                MetricDefinition.code == metric_code.strip().upper()
            )
        if year:
            statement = statement.join(StatisticValue.reporting_period).where(
                ReportingPeriod.year == year
            )
        if status:
            statement = statement.where(StatisticValue.status == status)
        if current_verified_only:
            statement = statement.where(
                StatisticValue.status == StatisticStatus.VERIFIED,
                StatisticValue.is_current_approved.is_(True),
            )
        total = int(
            (
                await self.session.execute(
                    select(func.count()).select_from(statement.order_by(None).subquery())
                )
            ).scalar_one()
        )
        result = await self.session.execute(
            statement.order_by(StatisticValue.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(result.scalars().unique().all()), total

    async def next_version(self, bank_id: UUID, period_id: UUID, metric_id: UUID) -> int:
        result = await self.session.execute(
            select(func.coalesce(func.max(StatisticValue.version), 0)).where(
                StatisticValue.bank_id == bank_id,
                StatisticValue.reporting_period_id == period_id,
                StatisticValue.metric_id == metric_id,
            )
        )
        return int(result.scalar_one()) + 1

    async def has_open_revision(self, bank_id: UUID, period_id: UUID, metric_id: UUID) -> bool:
        result = await self.session.execute(
            select(func.count())
            .select_from(StatisticValue)
            .where(
                StatisticValue.bank_id == bank_id,
                StatisticValue.reporting_period_id == period_id,
                StatisticValue.metric_id == metric_id,
                StatisticValue.status.in_(
                    [
                        StatisticStatus.DRAFT,
                        StatisticStatus.VALIDATED,
                        StatisticStatus.NEEDS_REVIEW,
                    ]
                ),
            )
        )
        return int(result.scalar_one()) > 0

    async def clear_current_approved(self, bank_id: UUID, period_id: UUID, metric_id: UUID) -> None:
        await self.session.execute(
            update(StatisticValue)
            .where(
                StatisticValue.bank_id == bank_id,
                StatisticValue.reporting_period_id == period_id,
                StatisticValue.metric_id == metric_id,
                StatisticValue.is_current_approved.is_(True),
            )
            .values(is_current_approved=False)
        )

    def add(self, statistic: StatisticValue) -> None:
        self.session.add(statistic)


class SourceRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, source_id: UUID) -> StatisticSource | None:
        return await self.session.get(StatisticSource, source_id)

    async def list_sources(
        self, *, page: int, page_size: int, bank_id: UUID | None = None
    ) -> tuple[list[StatisticSource], int]:
        statement = select(StatisticSource)
        if bank_id is not None:
            statement = statement.where(
                or_(StatisticSource.bank_id.is_(None), StatisticSource.bank_id == bank_id)
            )
        total = int(
            (
                await self.session.execute(
                    select(func.count()).select_from(statement.order_by(None).subquery())
                )
            ).scalar_one()
        )
        result = await self.session.execute(
            statement.order_by(StatisticSource.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        return list(result.scalars().all()), total

    def add(self, source: StatisticSource) -> None:
        self.session.add(source)
