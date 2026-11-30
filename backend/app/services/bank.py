from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.bank import Bank, BankProfile
from app.repositories.bank import BankRepository
from app.schemas.bank import BankCreate, BankProfileInput, BankUpdate
from app.services.audit import AuditService
from app.services.bank_logo import StoredBankLogo


def _profile_values(payload: BankProfileInput, *, exclude_unset: bool = False) -> dict[str, object]:
    values = payload.model_dump(exclude_unset=exclude_unset)
    if values.get("website") is not None:
        values["website"] = str(values["website"])
    return values


class BankService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = BankRepository(session)
        self.audit = AuditService(session)

    async def create(
        self,
        payload: BankCreate,
        *,
        actor_user_id: UUID,
        ip_address: str | None,
    ) -> Bank:
        if await self.repository.get_by_code(payload.code):
            raise ConflictError("BANK_CODE_EXISTS", "A bank with this code already exists")
        if await self.repository.name_exists(payload.name_en):
            raise ConflictError("BANK_NAME_EXISTS", "A bank with this name already exists")

        bank = Bank(
            code=payload.code,
            name_en=payload.name_en.strip(),
            name_am=payload.name_am,
            short_name=payload.short_name,
            bank_type=payload.bank_type.value,
            ownership_type=payload.ownership_type.value,
            is_active=payload.is_active,
            profile=BankProfile(**_profile_values(payload.profile)) if payload.profile else None,
        )
        self.repository.add(bank)
        await self.session.flush()
        self.audit.record(
            action="BANK_CREATED",
            entity_type="bank",
            entity_id=bank.id,
            actor_user_id=actor_user_id,
            new_values={"code": bank.code, "name_en": bank.name_en},
            ip_address=ip_address,
        )
        return bank

    async def update(
        self,
        bank_id: UUID,
        payload: BankUpdate,
        *,
        actor_user_id: UUID,
        ip_address: str | None,
    ) -> Bank:
        bank = await self.repository.get_by_id(bank_id)
        if not bank:
            raise NotFoundError("bank", bank_id)
        if payload.name_en and await self.repository.name_exists(
            payload.name_en, exclude_id=bank.id
        ):
            raise ConflictError("BANK_NAME_EXISTS", "A bank with this name already exists")

        old_values: dict[str, object] = {
            "name_en": bank.name_en,
            "is_active": bank.is_active,
        }
        scalar_fields = ("name_en", "name_am", "short_name", "is_active")
        for field in scalar_fields:
            if field in payload.model_fields_set:
                setattr(bank, field, getattr(payload, field))
        if payload.bank_type is not None:
            bank.bank_type = payload.bank_type.value
        if payload.ownership_type is not None:
            bank.ownership_type = payload.ownership_type.value
        if payload.profile is not None:
            values = _profile_values(payload.profile, exclude_unset=True)
            if bank.profile is None:
                bank.profile = BankProfile(**values)
            else:
                for field, value in values.items():
                    setattr(bank.profile, field, value)

        await self.session.flush()
        self.audit.record(
            action="BANK_UPDATED",
            entity_type="bank",
            entity_id=bank.id,
            actor_user_id=actor_user_id,
            old_values=old_values,
            new_values={"name_en": bank.name_en, "is_active": bank.is_active},
            ip_address=ip_address,
        )
        return bank

    async def update_logo(
        self,
        bank_id: UUID,
        logo: StoredBankLogo,
        *,
        actor_user_id: UUID,
        ip_address: str | None,
    ) -> tuple[Bank, str | None]:
        bank = await self.repository.get_by_id(bank_id)
        if not bank:
            raise NotFoundError("bank", bank_id)

        previous_path = bank.logo_path
        bank.logo_path = logo.relative_path
        bank.logo_width = logo.width
        bank.logo_height = logo.height
        bank.logo_size_bytes = logo.size_bytes
        await self.session.flush()
        self.audit.record(
            action="BANK_LOGO_UPDATED",
            entity_type="bank",
            entity_id=bank.id,
            actor_user_id=actor_user_id,
            old_values={"logo_path": previous_path},
            new_values={
                "logo_path": logo.relative_path,
                "width": logo.width,
                "height": logo.height,
                "size_bytes": logo.size_bytes,
                "format": "WEBP",
            },
            ip_address=ip_address,
        )
        return bank, previous_path
