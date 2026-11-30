from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.models.user import Role, User
from app.models.workflow import Notification


class NotificationService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list_for_user(self, user_id: UUID, *, unread_only: bool) -> list[Notification]:
        statement = select(Notification).where(Notification.user_id == user_id)
        if unread_only:
            statement = statement.where(Notification.read_at.is_(None))
        result = await self.session.execute(
            statement.order_by(Notification.created_at.desc()).limit(50)
        )
        return list(result.scalars().all())

    async def mark_read(self, notification_id: UUID, user_id: UUID) -> Notification:
        notification = (
            await self.session.execute(
                select(Notification).where(
                    Notification.id == notification_id, Notification.user_id == user_id
                )
            )
        ).scalar_one_or_none()
        if notification is None:
            raise NotFoundError("notification", notification_id)
        notification.read_at = datetime.now(UTC)
        return notification

    async def mark_all_read(self, user_id: UUID) -> None:
        for notification in await self.list_for_user(user_id, unread_only=True):
            notification.read_at = datetime.now(UTC)

    def create(
        self, *, user_id: UUID, kind: str, title: str, message: str, link: str | None = None
    ) -> None:
        self.session.add(
            Notification(user_id=user_id, kind=kind, title=title, message=message, link=link)
        )

    async def notify_roles(
        self, role_codes: set[str], *, kind: str, title: str, message: str, link: str | None = None
    ) -> None:
        users = (
            (
                await self.session.execute(
                    select(User).join(User.roles).where(Role.code.in_(role_codes)).distinct()
                )
            )
            .scalars()
            .all()
        )
        for user in users:
            self.create(user_id=user.id, kind=kind, title=title, message=message, link=link)
