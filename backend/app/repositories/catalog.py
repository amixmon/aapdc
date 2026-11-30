from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.statistic import Currency, MetricDefinition, ReportingPeriod, Unit


class CatalogRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_units(self, *, active_only: bool = False) -> list[Unit]:
        statement = select(Unit)
        if active_only:
            statement = statement.where(Unit.is_active.is_(True))
        result = await self.session.execute(statement.order_by(Unit.category, Unit.name_en))
        return list(result.scalars().all())

    async def get_unit_by_code(self, code: str) -> Unit | None:
        result = await self.session.execute(select(Unit).where(Unit.code == code.strip().upper()))
        return result.scalar_one_or_none()

    async def list_currencies(self, *, active_only: bool = False) -> list[Currency]:
        statement = select(Currency)
        if active_only:
            statement = statement.where(Currency.is_active.is_(True))
        result = await self.session.execute(statement.order_by(Currency.code))
        return list(result.scalars().all())

    async def get_currency_by_code(self, code: str) -> Currency | None:
        result = await self.session.execute(
            select(Currency).where(Currency.code == code.strip().upper())
        )
        return result.scalar_one_or_none()

    async def list_metrics(self, *, active_only: bool = False) -> list[MetricDefinition]:
        statement = select(MetricDefinition).options(
            selectinload(MetricDefinition.default_unit),
            selectinload(MetricDefinition.default_currency),
        )
        if active_only:
            statement = statement.where(MetricDefinition.is_active.is_(True))
        result = await self.session.execute(
            statement.order_by(MetricDefinition.category, MetricDefinition.name_en)
        )
        return list(result.scalars().all())

    async def get_metric_by_code(self, code: str) -> MetricDefinition | None:
        result = await self.session.execute(
            select(MetricDefinition)
            .where(MetricDefinition.code == code.strip().upper())
            .options(
                selectinload(MetricDefinition.default_unit),
                selectinload(MetricDefinition.default_currency),
            )
        )
        return result.scalar_one_or_none()

    async def get_metric_by_id(self, metric_id: UUID) -> MetricDefinition | None:
        result = await self.session.execute(
            select(MetricDefinition)
            .where(MetricDefinition.id == metric_id)
            .options(
                selectinload(MetricDefinition.default_unit),
                selectinload(MetricDefinition.default_currency),
            )
        )
        return result.scalar_one_or_none()

    async def get_period(self, calendar_system: str, year: int) -> ReportingPeriod | None:
        result = await self.session.execute(
            select(ReportingPeriod).where(
                ReportingPeriod.calendar_system == calendar_system,
                ReportingPeriod.year == year,
            )
        )
        return result.scalar_one_or_none()

    def add(self, entity: Unit | Currency | MetricDefinition | ReportingPeriod) -> None:
        self.session.add(entity)
