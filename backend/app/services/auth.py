from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AuthenticationError
from app.core.security import (
    DUMMY_PASSWORD_HASH,
    create_token,
    decode_token,
    hash_token,
    verify_password,
)
from app.models.user import RefreshToken, User, UserStatus
from app.repositories.auth import RefreshTokenRepository
from app.repositories.user import UserRepository
from app.schemas.auth import TokenPair
from app.schemas.user import UserRead
from app.services.audit import AuditService


def _as_utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class AuthService:
    def __init__(self, session: AsyncSession, settings: Settings) -> None:
        self.session = session
        self.settings = settings
        self.users = UserRepository(session)
        self.tokens = RefreshTokenRepository(session)
        self.audit = AuditService(session)

    async def login(self, email: str, password: str, *, ip_address: str | None) -> TokenPair:
        user = await self.users.get_by_email(email)
        now = datetime.now(UTC)

        if user and user.locked_until and _as_utc(user.locked_until) > now:
            raise AuthenticationError("The account is temporarily locked")

        password_is_valid = verify_password(
            password, user.password_hash if user else DUMMY_PASSWORD_HASH
        )
        if not user or not password_is_valid:
            if user:
                user.failed_login_attempts += 1
                if user.failed_login_attempts >= self.settings.max_failed_login_attempts:
                    user.locked_until = now + timedelta(
                        minutes=self.settings.account_lockout_minutes
                    )
                    user.failed_login_attempts = 0
                self.audit.record(
                    action="USER_LOGIN_FAILED",
                    entity_type="user",
                    entity_id=user.id,
                    actor_user_id=user.id,
                    ip_address=ip_address,
                )
                await self.session.commit()
            raise AuthenticationError("The email or password is incorrect")

        if user.status != UserStatus.ACTIVE:
            raise AuthenticationError("The account is not active")

        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login_at = now
        pair, _ = await self._issue_pair(user, ip_address=ip_address)
        self.audit.record(
            action="USER_LOGGED_IN",
            entity_type="user",
            entity_id=user.id,
            actor_user_id=user.id,
            ip_address=ip_address,
        )
        return pair

    async def refresh(self, raw_token: str, *, ip_address: str | None) -> TokenPair:
        payload = decode_token(raw_token, expected_type="refresh", settings=self.settings)
        stored = await self.tokens.get_by_hash(hash_token(raw_token))
        if not stored or stored.revoked_at is not None:
            raise AuthenticationError("The refresh token is no longer valid")
        if _as_utc(stored.expires_at) <= datetime.now(UTC):
            raise AuthenticationError("The refresh token has expired")
        if str(stored.jti) != str(payload["jti"]):
            raise AuthenticationError("The refresh token is invalid")

        user = stored.user
        if user.status != UserStatus.ACTIVE:
            raise AuthenticationError("The account is not active")

        stored.revoked_at = datetime.now(UTC)
        pair, replacement = await self._issue_pair(user, ip_address=ip_address)
        stored.replaced_by_jti = replacement.jti
        return pair

    async def logout(self, raw_token: str, *, actor_user_id: UUID, ip_address: str | None) -> None:
        stored = await self.tokens.get_by_hash(hash_token(raw_token))
        if stored and stored.user_id == actor_user_id and stored.revoked_at is None:
            stored.revoked_at = datetime.now(UTC)
        self.audit.record(
            action="USER_LOGGED_OUT",
            entity_type="user",
            entity_id=actor_user_id,
            actor_user_id=actor_user_id,
            ip_address=ip_address,
        )

    async def _issue_pair(
        self, user: User, *, ip_address: str | None
    ) -> tuple[TokenPair, RefreshToken]:
        access_token, _, _ = create_token(
            subject=user.id,
            token_type="access",
            roles=user.role_codes,
            settings=self.settings,
        )
        refresh_token, refresh_jti, refresh_expires = create_token(
            subject=user.id,
            token_type="refresh",
            settings=self.settings,
        )
        stored = RefreshToken(
            user_id=user.id,
            jti=refresh_jti,
            token_hash=hash_token(refresh_token),
            expires_at=refresh_expires,
            created_by_ip=ip_address,
        )
        self.tokens.add(stored)
        await self.session.flush()
        return (
            TokenPair(
                access_token=access_token,
                refresh_token=refresh_token,
                expires_in=self.settings.access_token_ttl_minutes * 60,
                user=UserRead.model_validate(user),
            ),
            stored,
        )
