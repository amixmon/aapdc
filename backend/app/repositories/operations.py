from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.operations import BankInfrastructure, BranchStatistic


class OperationsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_branches(self, bank_id: UUID) -> list[BranchStatistic]:
        result = await self.session.execute(
            select(BranchStatistic)
            .where(BranchStatistic.bank_id == bank_id)
            .options(
                selectinload(BranchStatistic.reporting_period),
                selectinload(BranchStatistic.source),
            )
            .order_by(BranchStatistic.created_at.desc())
        )
        return list(result.scalars().all())

    async def branch_period_exists(self, bank_id: UUID, period_id: UUID) -> bool:
        result = await self.session.execute(
            select(BranchStatistic.id).where(
                BranchStatistic.bank_id == bank_id,
                BranchStatistic.reporting_period_id == period_id,
            )
        )
        return result.scalar_one_or_none() is not None

    async def list_infrastructure(self, bank_id: UUID) -> list[BankInfrastructure]:
        result = await self.session.execute(
            select(BankInfrastructure)
            .where(BankInfrastructure.bank_id == bank_id)
            .options(selectinload(BankInfrastructure.source))
            .order_by(BankInfrastructure.created_at.desc())
        )
        return list(result.scalars().all())

    def add(self, entity: BranchStatistic | BankInfrastructure) -> None:
        self.session.add(entity)
