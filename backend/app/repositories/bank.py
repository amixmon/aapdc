from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.bank import Bank


class BankRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, bank_id: UUID) -> Bank | None:
        result = await self.session.execute(
            select(Bank).where(Bank.id == bank_id).options(selectinload(Bank.profile))
        )
        return result.scalar_one_or_none()

    async def get_by_code(self, code: str) -> Bank | None:
        result = await self.session.execute(
            select(Bank)
            .where(Bank.code == code.strip().upper())
            .options(selectinload(Bank.profile))
        )
        return result.scalar_one_or_none()

    async def name_exists(self, name_en: str, *, exclude_id: UUID | None = None) -> bool:
        statement = (
            select(func.count())
            .select_from(Bank)
            .where(func.lower(Bank.name_en) == name_en.strip().lower())
        )
        if exclude_id:
            statement = statement.where(Bank.id != exclude_id)
        return int((await self.session.execute(statement)).scalar_one()) > 0

    async def list(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        active_only: bool = False,
    ) -> tuple[list[Bank], int]:
        statement = select(Bank).options(selectinload(Bank.profile))
        if search:
            pattern = f"%{search.strip()}%"
            statement = statement.where(
                or_(
                    Bank.code.ilike(pattern),
                    Bank.name_en.ilike(pattern),
                    Bank.name_am.ilike(pattern),
                    Bank.short_name.ilike(pattern),
                )
            )
        if active_only:
            statement = statement.where(Bank.is_active.is_(True))

        total = int(
            (
                await self.session.execute(
                    select(func.count()).select_from(statement.order_by(None).subquery())
                )
            ).scalar_one()
        )
        result = await self.session.execute(
            statement.order_by(Bank.name_en).offset((page - 1) * page_size).limit(page_size)
        )
        return list(result.scalars().unique().all()), total

    def add(self, bank: Bank) -> None:
        self.session.add(bank)
