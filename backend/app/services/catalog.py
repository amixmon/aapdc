from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictError, NotFoundError
from app.models.statistic import Currency, MetricDefinition, Unit
from app.repositories.catalog import CatalogRepository
from app.schemas.catalog import CurrencyCreate, MetricCreate, MetricUpdate, UnitCreate
from app.services.audit import AuditService


class CatalogService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = CatalogRepository(session)
        self.audit = AuditService(session)

    async def create_unit(
        self, payload: UnitCreate, *, actor_user_id: UUID, ip_address: str | None
    ) -> Unit:
        if await self.repository.get_unit_by_code(payload.code):
            raise ConflictError("UNIT_CODE_EXISTS", "A unit with this code already exists")
        unit = Unit(**payload.model_dump())
        self.repository.add(unit)
        await self.session.flush()
        self.audit.record(
            action="UNIT_CREATED",
            entity_type="unit",
            entity_id=unit.id,
            actor_user_id=actor_user_id,
            new_values={"code": unit.code, "name_en": unit.name_en},
            ip_address=ip_address,
        )
        return unit

    async def create_currency(
        self, payload: CurrencyCreate, *, actor_user_id: UUID, ip_address: str | None
    ) -> Currency:
        if await self.repository.get_currency_by_code(payload.code):
            raise ConflictError("CURRENCY_CODE_EXISTS", "A currency with this code already exists")
        currency = Currency(**payload.model_dump())
        self.repository.add(currency)
        await self.session.flush()
        self.audit.record(
            action="CURRENCY_CREATED",
            entity_type="currency",
            entity_id=currency.id,
            actor_user_id=actor_user_id,
            new_values={"code": currency.code, "name_en": currency.name_en},
            ip_address=ip_address,
        )
        return currency

    async def create_metric(
        self, payload: MetricCreate, *, actor_user_id: UUID, ip_address: str | None
    ) -> MetricDefinition:
        if await self.repository.get_metric_by_code(payload.code):
            raise ConflictError("METRIC_CODE_EXISTS", "A metric with this code already exists")
        unit = await self.repository.get_unit_by_code(payload.default_unit_code)
        if not unit:
            raise NotFoundError("unit", payload.default_unit_code)
        currency = None
        if payload.default_currency_code:
            currency = await self.repository.get_currency_by_code(payload.default_currency_code)
            if not currency:
                raise NotFoundError("currency", payload.default_currency_code)
        values = payload.model_dump(exclude={"default_unit_code", "default_currency_code"})
        metric = MetricDefinition(
            **values,
            default_unit=unit,
            default_currency=currency,
        )
        self.repository.add(metric)
        await self.session.flush()
        self.audit.record(
            action="METRIC_CREATED",
            entity_type="metric_definition",
            entity_id=metric.id,
            actor_user_id=actor_user_id,
            new_values={"code": metric.code, "name_en": metric.name_en},
            ip_address=ip_address,
        )
        return metric

    async def update_metric(
        self,
        metric_id: UUID,
        payload: MetricUpdate,
        *,
        actor_user_id: UUID,
        ip_address: str | None,
    ) -> MetricDefinition:
        metric = await self.repository.get_metric_by_id(metric_id)
        if not metric:
            raise NotFoundError("metric", metric_id)
        old_values = {"name_en": metric.name_en, "is_active": metric.is_active}
        scalar_fields = (
            "name_en",
            "name_am",
            "category",
            "is_required",
            "allow_negative",
            "minimum_value",
            "maximum_value",
            "description",
            "is_active",
        )
        for field in scalar_fields:
            if field in payload.model_fields_set:
                setattr(metric, field, getattr(payload, field))
        if payload.default_unit_code is not None:
            unit = await self.repository.get_unit_by_code(payload.default_unit_code)
            if not unit:
                raise NotFoundError("unit", payload.default_unit_code)
            metric.default_unit = unit
        if "default_currency_code" in payload.model_fields_set:
            if payload.default_currency_code is None:
                metric.default_currency = None
            else:
                currency = await self.repository.get_currency_by_code(payload.default_currency_code)
                if not currency:
                    raise NotFoundError("currency", payload.default_currency_code)
                metric.default_currency = currency
        if (
            metric.minimum_value is not None
            and metric.maximum_value is not None
            and metric.minimum_value > metric.maximum_value
        ):
            raise ConflictError(
                "INVALID_METRIC_BOUNDS", "Minimum value cannot exceed maximum value"
            )
        await self.session.flush()
        self.audit.record(
            action="METRIC_UPDATED",
            entity_type="metric_definition",
            entity_id=metric.id,
            actor_user_id=actor_user_id,
            old_values=old_values,
            new_values={"name_en": metric.name_en, "is_active": metric.is_active},
            ip_address=ip_address,
        )
        return metric
