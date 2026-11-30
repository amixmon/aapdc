from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.operations import BankInfrastructure, BranchStatistic
from app.models.statistic import CalendarSystem, ReportingPeriod, StatisticSource, StatisticStatus
from app.models.user import User
from app.repositories.bank import BankRepository
from app.repositories.catalog import CatalogRepository
from app.repositories.operations import OperationsRepository
from app.repositories.statistic import SourceRepository
from app.schemas.operations import BranchStatisticCreate, InfrastructureCreate
from app.services.audit import AuditService


class OperationsService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = OperationsRepository(session)
        self.banks = BankRepository(session)
        self.catalog = CatalogRepository(session)
        self.sources = SourceRepository(session)
        self.audit = AuditService(session)

    async def create_branch_statistic(
        self,
        bank_id: UUID,
        payload: BranchStatisticCreate,
        *,
        actor: User,
        ip_address: str | None,
    ) -> BranchStatistic:
        if not await self.banks.get_by_id(bank_id):
            raise NotFoundError("bank", bank_id)
        period = await self._get_or_create_period(payload.calendar_system, payload.year)
        if await self.repository.branch_period_exists(bank_id, period.id):
            raise ConflictError(
                "BRANCH_PERIOD_EXISTS", "Branch statistics already exist for this reporting period"
            )
        source = await self._resolve_source(payload.source_id)
        branch = BranchStatistic(
            bank_id=bank_id,
            reporting_period=period,
            addis_ababa_branches=payload.addis_ababa_branches,
            regional_branches=payload.regional_branches,
            nationwide_total_branches=payload.nationwide_total_branches,
            branch_growth_percentage=payload.branch_growth_percentage,
            source=source,
            status=StatisticStatus.DRAFT,
            notes=payload.notes,
            created_by_id=actor.id,
            updated_by_id=actor.id,
        )
        self.repository.add(branch)
        await self.session.flush()
        self.audit.record(
            action="BRANCH_STATISTIC_CREATED",
            entity_type="bank_branch",
            entity_id=branch.id,
            actor_user_id=actor.id,
            new_values={
                "bank_id": str(bank_id),
                "period": period.label,
                "nationwide_total": branch.nationwide_total_branches,
            },
            ip_address=ip_address,
        )
        return branch

    async def create_infrastructure(
        self,
        bank_id: UUID,
        payload: InfrastructureCreate,
        *,
        actor: User,
        ip_address: str | None,
    ) -> BankInfrastructure:
        if not await self.banks.get_by_id(bank_id):
            raise NotFoundError("bank", bank_id)
        currency = None
        if payload.currency_code:
            currency = await self.catalog.get_currency_by_code(payload.currency_code)
            if not currency:
                raise NotFoundError("currency", payload.currency_code)
        source = await self._resolve_source(payload.source_id)
        values = payload.model_dump(exclude={"currency_code", "source_id"})
        infrastructure = BankInfrastructure(
            **values,
            bank_id=bank_id,
            currency_id=currency.id if currency else None,
            source=source,
            created_by_id=actor.id,
            updated_by_id=actor.id,
        )
        self.repository.add(infrastructure)
        await self.session.flush()
        self.audit.record(
            action="BANK_INFRASTRUCTURE_CREATED",
            entity_type="bank_infrastructure",
            entity_id=infrastructure.id,
            actor_user_id=actor.id,
            new_values={
                "bank_id": str(bank_id),
                "ownership": infrastructure.headquarters_ownership.value,
                "building_name": infrastructure.building_name,
            },
            ip_address=ip_address,
        )
        return infrastructure

    async def _get_or_create_period(
        self, calendar_system: CalendarSystem, year: int
    ) -> ReportingPeriod:
        period = await self.catalog.get_period(calendar_system.value, year)
        if period:
            return period
        suffix = "E.C." if calendar_system == CalendarSystem.ETHIOPIAN else "G.C."
        period = ReportingPeriod(
            calendar_system=calendar_system,
            year=year,
            label=f"{year} {suffix}",
        )
        self.catalog.add(period)
        await self.session.flush()
        return period

    async def _resolve_source(self, source_id: UUID | None) -> StatisticSource | None:
        if source_id is None:
            return None
        source = await self.sources.get_by_id(source_id)
        if not source:
            raise NotFoundError("statistic_source", source_id)
        return source
