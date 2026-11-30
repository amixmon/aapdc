from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import Role, User, UserStatus


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, user_id: UUID) -> User | None:
        result = await self.session.execute(
            select(User).where(User.id == user_id).options(selectinload(User.roles))
        )
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(
            select(User)
            .where(func.lower(User.email) == email.strip().lower())
            .options(selectinload(User.roles))
        )
        return result.scalar_one_or_none()

    async def list_users(
        self,
        *,
        page: int,
        page_size: int,
        search: str | None = None,
        role_code: str | None = None,
        status: UserStatus | None = None,
    ) -> tuple[list[User], int]:
        statement = select(User).options(selectinload(User.roles))

        if search:
            pattern = f"%{search.strip()}%"
            statement = statement.where(
                or_(User.full_name.ilike(pattern), User.email.ilike(pattern))
            )
        if role_code:
            statement = statement.join(User.roles).where(Role.code == role_code.upper())
        if status:
            statement = statement.where(User.status == status)

        count_statement = select(func.count()).select_from(statement.order_by(None).subquery())
        total = int((await self.session.execute(count_statement)).scalar_one())
        result = await self.session.execute(
            statement.order_by(User.full_name).offset((page - 1) * page_size).limit(page_size)
        )
        return list(result.scalars().unique().all()), total

    async def get_roles(self, role_codes: list[str]) -> list[Role]:
        normalized = {code.strip().upper() for code in role_codes}
        result = await self.session.execute(select(Role).where(Role.code.in_(normalized)))
        return list(result.scalars().all())

    async def active_admin_count(self) -> int:
        result = await self.session.execute(
            select(func.count(func.distinct(User.id)))
            .select_from(User)
            .join(User.roles)
            .where(User.status == UserStatus.ACTIVE, Role.code == "ADMIN")
        )
        return int(result.scalar_one())

    def add(self, user: User) -> None:
        self.session.add(user)


class RoleRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list(self) -> list[Role]:
        result = await self.session.execute(select(Role).order_by(Role.name))
        return list(result.scalars().all())

    async def get_by_code(self, code: str) -> Role | None:
        result = await self.session.execute(select(Role).where(Role.code == code.strip().upper()))
        return result.scalar_one_or_none()

    def add(self, role: Role) -> None:
        self.session.add(role)
