from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.bank import Bank
from app.models.statistic import MetricDefinition, ReportingPeriod, StatisticStatus, StatisticValue
from app.models.user import Role, User
from app.models.workflow import SubmissionCycle, SubmissionCycleStatus
from app.schemas.workflow import BankCycleProgress, CycleCreate, CycleRead
from app.services.audit import AuditService
from app.services.notification import NotificationService


class SubmissionCycleService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.audit = AuditService(session)
        self.notifications = NotificationService(session)

    async def list_cycles(self, actor: User) -> list[CycleRead]:
        cycles = list(
            (
                await self.session.execute(
                    select(SubmissionCycle)
                    .options(selectinload(SubmissionCycle.reporting_period))
                    .order_by(SubmissionCycle.created_at.desc())
                )
            )
            .scalars()
            .all()
        )
        return [await self._read(cycle, actor) for cycle in cycles]

    async def create(self, payload: CycleCreate, actor: User) -> CycleRead:
        period = (
            await self.session.execute(
                select(ReportingPeriod).where(
                    ReportingPeriod.year == payload.year,
                    ReportingPeriod.calendar_system == payload.calendar_system,
                )
            )
        ).scalar_one_or_none()
        if period is None:
            period = ReportingPeriod(
                calendar_system=payload.calendar_system,
                year=payload.year,
                label=(
                    f"{payload.year} "
                    f"{'E.C.' if payload.calendar_system.value == 'ETHIOPIAN' else 'G.C.'}"
                ),
                gregorian_start_year=payload.year + 7
                if payload.calendar_system.value == "ETHIOPIAN"
                else payload.year,
                gregorian_end_year=payload.year + 8
                if payload.calendar_system.value == "ETHIOPIAN"
                else payload.year,
            )
            self.session.add(period)
            await self.session.flush()
        existing = (
            await self.session.execute(
                select(SubmissionCycle).where(SubmissionCycle.reporting_period_id == period.id)
            )
        ).scalar_one_or_none()
        if existing:
            raise ConflictError("CYCLE_EXISTS", "A submission cycle already exists for this year")
        cycle = SubmissionCycle(
            reporting_period_id=period.id,
            reporting_period=period,
            due_date=payload.due_date,
            status=SubmissionCycleStatus.OPEN,
            created_by_id=actor.id,
        )
        self.session.add(cycle)
        await self.session.flush()
        await self.notifications.notify_roles(
            {"DATA_ENTRY_OFFICER"},
            kind="CYCLE_OPENED",
            title="Reporting cycle opened",
            message=f"The {period.label} reporting cycle is open.",
            link="/submission-cycles",
        )
        self.audit.record(
            action="SUBMISSION_CYCLE_OPENED",
            entity_type="submission_cycle",
            entity_id=cycle.id,
            actor_user_id=actor.id,
            new_values={
                "year": period.year,
                "due_date": str(payload.due_date) if payload.due_date else None,
            },
        )
        return await self._read(cycle, actor)

    async def set_status(
        self, cycle_id: UUID, status: SubmissionCycleStatus, actor: User
    ) -> CycleRead:
        cycle = await self._get(cycle_id)
        cycle.status = status
        cycle.closed_at = datetime.now(UTC) if status == SubmissionCycleStatus.CLOSED else None
        self.audit.record(
            action=f"SUBMISSION_CYCLE_{status.value}",
            entity_type="submission_cycle",
            entity_id=cycle.id,
            actor_user_id=actor.id,
        )
        return await self._read(cycle, actor)

    async def send_reminders(self, cycle_id: UUID, actor: User) -> int:
        cycle = await self._get(cycle_id)
        progress = await self._progress(cycle, actor)
        incomplete = {item.bank_id for item in progress if item.percentage < 100}
        users = list(
            (
                await self.session.execute(
                    select(User).join(User.roles).where(Role.code == "DATA_ENTRY_OFFICER")
                )
            )
            .scalars()
            .unique()
            .all()
        )
        count = 0
        for user in users:
            if user.bank_id is None or user.bank_id in incomplete:
                self.notifications.create(
                    user_id=user.id,
                    kind="MISSING_DATA",
                    title="Reporting data is incomplete",
                    message=f"Complete the required metrics for {cycle.reporting_period.label}.",
                    link="/data-entry",
                )
                count += 1
        self.audit.record(
            action="SUBMISSION_REMINDERS_SENT",
            entity_type="submission_cycle",
            entity_id=cycle.id,
            actor_user_id=actor.id,
            new_values={"recipients": count},
        )
        return count

    async def _get(self, cycle_id: UUID) -> SubmissionCycle:
        cycle = (
            await self.session.execute(
                select(SubmissionCycle)
                .where(SubmissionCycle.id == cycle_id)
                .options(selectinload(SubmissionCycle.reporting_period))
            )
        ).scalar_one_or_none()
        if cycle is None:
            raise NotFoundError("submission cycle", cycle_id)
        return cycle

    async def _read(self, cycle: SubmissionCycle, actor: User) -> CycleRead:
        return CycleRead(
            id=cycle.id,
            year=cycle.reporting_period.year,
            calendar_system=cycle.reporting_period.calendar_system,
            label=cycle.reporting_period.label,
            due_date=cycle.due_date,
            status=cycle.status,
            closed_at=cycle.closed_at,
            bank_progress=await self._progress(cycle, actor),
            created_at=cycle.created_at,
        )

    async def _progress(self, cycle: SubmissionCycle, actor: User) -> list[BankCycleProgress]:
        required = list(
            (
                await self.session.execute(
                    select(MetricDefinition).where(
                        MetricDefinition.is_required.is_(True), MetricDefinition.is_active.is_(True)
                    )
                )
            )
            .scalars()
            .all()
        )
        if not required:
            required = list(
                (
                    await self.session.execute(
                        select(MetricDefinition).where(
                            MetricDefinition.code.in_(
                                [
                                    "TOTAL_REVENUE",
                                    "TOTAL_EXPENSE",
                                    "PROFIT_BEFORE_TAX",
                                    "CUSTOMER_DEPOSITS",
                                    "TOTAL_CAPITAL",
                                    "NPL",
                                ]
                            )
                        )
                    )
                )
                .scalars()
                .all()
            )
        bank_statement = select(Bank).where(Bank.is_active.is_(True)).order_by(Bank.name_en)
        if actor.bank_id:
            bank_statement = bank_statement.where(Bank.id == actor.bank_id)
        banks = list((await self.session.execute(bank_statement)).scalars().all())
        values = (
            list(
                (
                    await self.session.execute(
                        select(StatisticValue).where(
                            StatisticValue.reporting_period_id == cycle.reporting_period_id,
                            StatisticValue.bank_id.in_([bank.id for bank in banks]),
                            StatisticValue.metric_id.in_([metric.id for metric in required]),
                            StatisticValue.status.in_(
                                [StatisticStatus.NEEDS_REVIEW, StatisticStatus.VERIFIED]
                            ),
                        )
                    )
                )
                .scalars()
                .all()
            )
            if banks and required
            else []
        )
        observed: dict[UUID, set[UUID]] = defaultdict(set)
        reviewed: dict[UUID, set[UUID]] = defaultdict(set)
        for value in values:
            observed[value.bank_id].add(value.metric_id)
            if value.status == StatisticStatus.VERIFIED:
                reviewed[value.bank_id].add(value.metric_id)
        expected_codes = {metric.id: metric.code for metric in required}
        result = []
        for bank in banks:
            count = len(observed[bank.id])
            expected = len(required)
            state = (
                "REVIEWED"
                if expected and len(reviewed[bank.id]) == expected
                else "SUBMITTED"
                if expected and count == expected
                else "MISSING"
            )
            result.append(
                BankCycleProgress(
                    bank_id=bank.id,
                    bank_name=bank.name_en,
                    observed=count,
                    expected=expected,
                    percentage=(count / expected * 100) if expected else 0,
                    state=state,
                    missing_metric_codes=sorted(
                        expected_codes[item] for item in set(expected_codes) - observed[bank.id]
                    ),
                )
            )
        return result
