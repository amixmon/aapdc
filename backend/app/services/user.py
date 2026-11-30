import secrets
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.core.security import hash_password
from app.models.user import Role, User, UserStatus
from app.repositories.auth import RefreshTokenRepository
from app.repositories.user import UserRepository
from app.schemas.user import PasswordResetResult, UserCreate, UserCreated, UserRead, UserUpdate
from app.services.audit import AuditService


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = UserRepository(session)
        self.tokens = RefreshTokenRepository(session)
        self.audit = AuditService(session)

    async def create(
        self,
        payload: UserCreate,
        *,
        actor_user_id: UUID,
        ip_address: str | None,
    ) -> UserCreated:
        email = str(payload.email).strip().lower()
        if await self.repository.get_by_email(email):
            raise ConflictError("EMAIL_ALREADY_EXISTS", "A user with this email already exists")

        roles = await self._resolve_roles(payload.role_codes)
        if payload.bank_id is not None:
            await self._validate_bank(payload.bank_id)
        generated_password = payload.password is None
        password = payload.password or secrets.token_urlsafe(18)
        user = User(
            email=email,
            full_name=payload.full_name.strip(),
            password_hash=hash_password(password),
            status=payload.status,
            roles=roles,
            bank_id=payload.bank_id,
        )
        self.repository.add(user)
        await self.session.flush()
        self.audit.record(
            action="USER_CREATED",
            entity_type="user",
            entity_id=user.id,
            actor_user_id=actor_user_id,
            new_values={
                "email": user.email,
                "full_name": user.full_name,
                "status": user.status.value,
                "roles": user.role_codes,
                "bank_id": str(user.bank_id) if user.bank_id else None,
            },
            ip_address=ip_address,
        )
        return UserCreated(
            user=UserRead.model_validate(user),
            one_time_password=password if generated_password else None,
        )

    async def update(
        self,
        user_id: UUID,
        payload: UserUpdate,
        *,
        actor_user_id: UUID,
        ip_address: str | None,
    ) -> User:
        user = await self.repository.get_by_id(user_id)
        if not user:
            raise NotFoundError("user", user_id)

        old_values: dict[str, object] = {
            "full_name": user.full_name,
            "status": user.status.value,
            "roles": user.role_codes,
            "bank_id": str(user.bank_id) if user.bank_id else None,
        }

        removes_admin = payload.role_codes is not None and "ADMIN" not in {
            code.upper() for code in payload.role_codes
        }
        suspends_admin = payload.status == UserStatus.SUSPENDED
        if user.has_role("ADMIN") and (removes_admin or suspends_admin):
            if await self.repository.active_admin_count() <= 1:
                raise ConflictError(
                    "LAST_ADMIN_REQUIRED", "The final active administrator cannot be removed"
                )
        if user.id == actor_user_id and payload.status == UserStatus.SUSPENDED:
            raise ConflictError("SELF_SUSPENSION", "You cannot suspend your own account")

        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
        if payload.status is not None:
            user.status = payload.status
            if payload.status != UserStatus.ACTIVE:
                await self.tokens.revoke_all_for_user(user.id)
        if payload.role_codes is not None:
            user.roles = await self._resolve_roles(payload.role_codes)
        if "bank_id" in payload.model_fields_set:
            if payload.bank_id is not None:
                await self._validate_bank(payload.bank_id)
            user.bank_id = payload.bank_id

        await self.session.flush()
        self.audit.record(
            action="USER_UPDATED",
            entity_type="user",
            entity_id=user.id,
            actor_user_id=actor_user_id,
            old_values=old_values,
            new_values={
                "full_name": user.full_name,
                "status": user.status.value,
                "roles": user.role_codes,
                "bank_id": str(user.bank_id) if user.bank_id else None,
            },
            ip_address=ip_address,
        )
        return user

    async def reset_password(
        self,
        user_id: UUID,
        *,
        actor_user_id: UUID,
        ip_address: str | None,
    ) -> PasswordResetResult:
        user = await self.repository.get_by_id(user_id)
        if not user:
            raise NotFoundError("user", user_id)
        one_time_password = secrets.token_urlsafe(18)
        user.password_hash = hash_password(one_time_password)
        await self.tokens.revoke_all_for_user(user.id)
        self.audit.record(
            action="USER_PASSWORD_RESET",
            entity_type="user",
            entity_id=user.id,
            actor_user_id=actor_user_id,
            ip_address=ip_address,
        )
        return PasswordResetResult(user_id=user.id, one_time_password=one_time_password)

    async def _resolve_roles(self, role_codes: list[str]) -> list[Role]:
        roles = await self.repository.get_roles(role_codes)
        requested = {code.strip().upper() for code in role_codes}
        found = {role.code for role in roles}
        if requested != found:
            missing = sorted(requested - found)
            raise AppError(
                code="UNKNOWN_ROLE",
                message=f"Unknown role codes: {', '.join(missing)}",
                details=missing,
            )
        return roles

    async def _validate_bank(self, bank_id: UUID) -> None:
        from app.repositories.bank import BankRepository

        if await BankRepository(self.session).get_by_id(bank_id) is None:
            raise NotFoundError("bank", bank_id)
