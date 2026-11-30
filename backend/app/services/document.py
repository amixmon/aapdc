from __future__ import annotations

from pathlib import Path
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from starlette.concurrency import run_in_threadpool

from app.core.exceptions import NotFoundError
from app.dependencies.auth import enforce_bank_scope
from app.models.bank import Bank
from app.models.statistic import CalendarSystem, ReportingPeriod, StatisticSource
from app.models.user import User
from app.schemas.document import DocumentCoverageRead
from app.services.audit import AuditService
from app.services.document_storage import DocumentStorage, StoredDocument


class DocumentService:
    def __init__(self, session: AsyncSession, storage: DocumentStorage) -> None:
        self.session = session
        self.storage = storage
        self.audit = AuditService(session)

    async def list_documents(
        self,
        *,
        actor: User,
        bank_id: UUID | None,
        year: int | None,
        calendar_system: CalendarSystem,
    ) -> list[StatisticSource]:
        scoped_bank_id = actor.bank_id or bank_id
        statement = (
            select(StatisticSource)
            .where(StatisticSource.mime_type.is_not(None))
            .options(selectinload(StatisticSource.reporting_period))
        )
        if scoped_bank_id is not None:
            statement = statement.where(StatisticSource.bank_id == scoped_bank_id)
        if year is not None:
            statement = statement.join(StatisticSource.reporting_period).where(
                ReportingPeriod.year == year,
                ReportingPeriod.calendar_system == calendar_system,
            )
        result = await self.session.execute(statement.order_by(StatisticSource.created_at.desc()))
        return list(result.scalars().unique().all())

    async def upload(
        self,
        *,
        actor: User,
        bank_id: UUID,
        year: int,
        calendar_system: CalendarSystem,
        title: str,
        notes: str | None,
        filename: str,
        content: bytes,
    ) -> StatisticSource:
        enforce_bank_scope(actor, bank_id)
        bank = await self.session.get(Bank, bank_id)
        if bank is None:
            raise NotFoundError("bank", bank_id)
        period = await self._period(year, calendar_system)
        stored = await run_in_threadpool(self.storage.store, bank_id, content, filename)
        try:
            version = await self._next_version(bank_id, period.id, title)
            source = self._source(
                actor=actor,
                bank=bank,
                period=period,
                title=title,
                notes=notes,
                stored=stored,
                version=version,
            )
            self.session.add(source)
            await self.session.flush()
        except Exception:
            await run_in_threadpool(self.storage.delete, stored.relative_path)
            raise
        self.audit.record(
            action="SOURCE_DOCUMENT_UPLOADED",
            entity_type="statistic_source",
            entity_id=source.id,
            actor_user_id=actor.id,
            new_values={
                "bank_id": str(bank.id),
                "year": year,
                "title": source.title,
                "version": version,
                "filename": stored.original_filename,
                "size_bytes": stored.size_bytes,
            },
        )
        return source

    async def get_download(self, source_id: UUID, actor: User) -> tuple[Path, StatisticSource]:
        source = (
            await self.session.execute(
                select(StatisticSource)
                .where(StatisticSource.id == source_id)
                .options(selectinload(StatisticSource.reporting_period))
            )
        ).scalar_one_or_none()
        if source is None or source.mime_type is None or source.file_path is None:
            raise NotFoundError("document", source_id)
        if source.bank_id is not None:
            enforce_bank_scope(actor, source.bank_id)
        return await run_in_threadpool(self.storage.resolve, source.file_path), source

    async def coverage(
        self, *, actor: User, year: int, calendar_system: CalendarSystem
    ) -> DocumentCoverageRead:
        bank_statement = select(Bank).where(Bank.is_active.is_(True)).order_by(Bank.name_en)
        if actor.bank_id is not None:
            bank_statement = bank_statement.where(Bank.id == actor.bank_id)
        banks = list((await self.session.execute(bank_statement)).scalars().all())
        period = (
            await self.session.execute(
                select(ReportingPeriod).where(
                    ReportingPeriod.year == year,
                    ReportingPeriod.calendar_system == calendar_system,
                )
            )
        ).scalar_one_or_none()
        covered: set[UUID] = set()
        if period is not None:
            covered = {
                bank_id
                for bank_id in (
                    await self.session.execute(
                        select(StatisticSource.bank_id)
                        .where(
                            StatisticSource.reporting_period_id == period.id,
                            StatisticSource.mime_type.is_not(None),
                            StatisticSource.bank_id.is_not(None),
                        )
                        .distinct()
                    )
                ).scalars()
                if bank_id is not None
            }
        missing = [bank for bank in banks if bank.id not in covered]
        expected = len(banks)
        observed = expected - len(missing)
        return DocumentCoverageRead(
            year=year,
            calendar_system=calendar_system.value,
            expected_banks=expected,
            banks_with_documents=observed,
            percentage=(observed / expected * 100) if expected else 0,
            missing_bank_ids=[str(bank.id) for bank in missing],
            missing_bank_names=[bank.name_en for bank in missing],
        )

    async def _period(self, year: int, calendar_system: CalendarSystem) -> ReportingPeriod:
        period = (
            await self.session.execute(
                select(ReportingPeriod).where(
                    ReportingPeriod.year == year,
                    ReportingPeriod.calendar_system == calendar_system,
                )
            )
        ).scalar_one_or_none()
        if period is None:
            period = ReportingPeriod(
                calendar_system=calendar_system,
                year=year,
                label=f"{year} {'E.C.' if calendar_system == CalendarSystem.ETHIOPIAN else 'G.C.'}",
                gregorian_start_year=(
                    year + 7 if calendar_system == CalendarSystem.ETHIOPIAN else year
                ),
                gregorian_end_year=(
                    year + 8 if calendar_system == CalendarSystem.ETHIOPIAN else year
                ),
            )
            self.session.add(period)
            await self.session.flush()
        return period

    async def _next_version(self, bank_id: UUID, period_id: UUID, title: str) -> int:
        result = await self.session.execute(
            select(func.coalesce(func.max(StatisticSource.document_version), 0)).where(
                StatisticSource.bank_id == bank_id,
                StatisticSource.reporting_period_id == period_id,
                func.lower(StatisticSource.title) == title.strip().lower(),
            )
        )
        return int(result.scalar_one()) + 1

    @staticmethod
    def _source(
        *,
        actor: User,
        bank: Bank,
        period: ReportingPeriod,
        title: str,
        notes: str | None,
        stored: StoredDocument,
        version: int,
    ) -> StatisticSource:
        return StatisticSource(
            source_type=stored.source_type,
            title=title.strip(),
            organization=bank.name_en,
            document_name=stored.original_filename,
            report_year=period.year,
            file_path=stored.relative_path,
            notes=notes.strip() if notes else None,
            created_by_id=actor.id,
            bank_id=bank.id,
            reporting_period_id=period.id,
            reporting_period=period,
            mime_type=stored.mime_type,
            file_size_bytes=stored.size_bytes,
            document_version=version,
        )
