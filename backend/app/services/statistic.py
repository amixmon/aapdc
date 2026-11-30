from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, ConflictError, NotFoundError
from app.models.statistic import (
    CalendarSystem,
    Currency,
    MetricDefinition,
    ReportingPeriod,
    StatisticSource,
    StatisticStatus,
    StatisticValue,
    Unit,
)
from app.models.user import User
from app.repositories.bank import BankRepository
from app.repositories.catalog import CatalogRepository
from app.repositories.statistic import SourceRepository, StatisticRepository
from app.schemas.statistic import (
    StatisticCreate,
    StatisticReview,
    StatisticRevisionCreate,
    StatisticSourceCreate,
    StatisticUpdate,
)
from app.services.audit import AuditService
from app.services.notification import NotificationService


class StatisticService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = StatisticRepository(session)
        self.sources = SourceRepository(session)
        self.catalog = CatalogRepository(session)
        self.banks = BankRepository(session)
        self.audit = AuditService(session)
        self.notifications = NotificationService(session)

    @staticmethod
    def _enforce_bank_scope(actor: User, bank_id: UUID) -> None:
        if actor.bank_id is not None and actor.bank_id != bank_id:
            raise AuthorizationError("Your account is limited to its assigned bank")

    async def create_source(
        self, payload: StatisticSourceCreate, *, actor: User, ip_address: str | None
    ) -> StatisticSource:
        source = StatisticSource(**payload.model_dump(), created_by_id=actor.id)
        self.sources.add(source)
        await self.session.flush()
        self.audit.record(
            action="STATISTIC_SOURCE_CREATED",
            entity_type="statistic_source",
            entity_id=source.id,
            actor_user_id=actor.id,
            new_values={"title": source.title, "source_type": source.source_type.value},
            ip_address=ip_address,
        )
        return source

    async def create(
        self, payload: StatisticCreate, *, actor: User, ip_address: str | None
    ) -> StatisticValue:
        bank = await self.banks.get_by_id(payload.bank_id)
        if not bank:
            raise NotFoundError("bank", payload.bank_id)
        self._enforce_bank_scope(actor, bank.id)
        metric = await self.catalog.get_metric_by_code(payload.metric_code)
        if not metric or not metric.is_active:
            raise NotFoundError("metric", payload.metric_code)
        period = await self._get_or_create_period(payload.calendar_system, payload.year)
        if await self.repository.has_open_revision(bank.id, period.id, metric.id):
            raise ConflictError(
                "OPEN_STATISTIC_REVISION_EXISTS",
                "An open draft or review already exists for this bank, period, and metric",
            )
        input_unit = metric.default_unit
        if payload.unit_code:
            resolved_unit = await self.catalog.get_unit_by_code(payload.unit_code)
            if not resolved_unit or not resolved_unit.is_active:
                raise NotFoundError("unit", payload.unit_code)
            input_unit = resolved_unit
        self._validate_unit(metric, input_unit)
        currency = await self._resolve_currency(metric, payload.currency_code)
        source = await self._resolve_source(payload.source_id)
        canonical_value = self._canonical_value(payload.value, input_unit, metric.default_unit)
        self._validate_value(metric, canonical_value, payload.is_missing)
        statistic = StatisticValue(
            bank_id=bank.id,
            reporting_period=period,
            metric=metric,
            value=canonical_value,
            is_missing=payload.is_missing,
            original_value_text=payload.original_value_text
            or (str(payload.value) if payload.value is not None else None),
            original_unit_text=payload.original_unit_text
            or (input_unit.code if input_unit.code != metric.default_unit.code else None),
            unit=metric.default_unit,
            currency=currency,
            source=source,
            status=StatisticStatus.DRAFT,
            quality_confidence=payload.quality_confidence,
            notes=payload.notes,
            created_by_id=actor.id,
            updated_by_id=actor.id,
            version=await self.repository.next_version(bank.id, period.id, metric.id),
        )
        self.repository.add(statistic)
        await self.session.flush()
        self.audit.record(
            action="STATISTIC_CREATED",
            entity_type="statistic_value",
            entity_id=statistic.id,
            actor_user_id=actor.id,
            new_values=self._audit_values(statistic),
            ip_address=ip_address,
        )
        return statistic

    async def update(
        self,
        statistic_id: UUID,
        payload: StatisticUpdate,
        *,
        actor: User,
        ip_address: str | None,
    ) -> StatisticValue:
        statistic = await self._editable(statistic_id, actor)
        self._enforce_bank_scope(actor, statistic.bank_id)
        old_values = self._audit_values(statistic)
        is_missing = payload.is_missing if payload.is_missing is not None else statistic.is_missing
        if payload.unit_code and "value" not in payload.model_fields_set:
            raise ConflictError(
                "VALUE_REQUIRED_WITH_UNIT", "A value must be supplied when changing the input unit"
            )
        raw_value = payload.value if "value" in payload.model_fields_set else statistic.value
        if is_missing:
            raw_value = None
        input_unit = statistic.unit
        if payload.unit_code:
            resolved_unit = await self.catalog.get_unit_by_code(payload.unit_code)
            if not resolved_unit or not resolved_unit.is_active:
                raise NotFoundError("unit", payload.unit_code)
            input_unit = resolved_unit
        self._validate_unit(statistic.metric, input_unit)
        canonical_value = self._canonical_value(
            raw_value, input_unit, statistic.metric.default_unit
        )
        self._validate_value(statistic.metric, canonical_value, is_missing)
        if is_missing and not (payload.notes or statistic.notes):
            raise ConflictError("MISSING_NOTE_REQUIRED", "A missing statistic requires a note")
        statistic.value = canonical_value
        statistic.is_missing = is_missing
        statistic.unit = statistic.metric.default_unit
        if "currency_code" in payload.model_fields_set:
            statistic.currency = await self._resolve_currency(
                statistic.metric, payload.currency_code
            )
        if "source_id" in payload.model_fields_set:
            statistic.source = await self._resolve_source(payload.source_id)
        for field in (
            "original_value_text",
            "original_unit_text",
            "quality_confidence",
            "notes",
        ):
            if field in payload.model_fields_set:
                setattr(statistic, field, getattr(payload, field))
        statistic.status = StatisticStatus.DRAFT
        statistic.rejection_reason = None
        statistic.updated_by_id = actor.id
        await self.session.flush()
        self.audit.record(
            action="STATISTIC_UPDATED",
            entity_type="statistic_value",
            entity_id=statistic.id,
            actor_user_id=actor.id,
            old_values=old_values,
            new_values=self._audit_values(statistic),
            ip_address=ip_address,
        )
        return statistic

    async def submit(
        self, statistic_id: UUID, *, actor: User, ip_address: str | None
    ) -> StatisticValue:
        statistic = await self._editable(statistic_id, actor)
        self._enforce_bank_scope(actor, statistic.bank_id)
        statistic.status = StatisticStatus.NEEDS_REVIEW
        statistic.updated_by_id = actor.id
        await self.session.flush()
        self.audit.record(
            action="STATISTIC_SUBMITTED",
            entity_type="statistic_value",
            entity_id=statistic.id,
            actor_user_id=actor.id,
            new_values={"status": statistic.status.value},
            ip_address=ip_address,
        )
        await self.notifications.notify_roles(
            {"ADMIN", "REVIEWER"},
            kind="REVIEW_REQUEST",
            title="Statistic ready for review",
            message=(
                f"{statistic.metric.name_en} for {statistic.reporting_period.label} was submitted."
            ),
            link="/reviews",
        )
        return statistic

    async def create_revision(
        self,
        statistic_id: UUID,
        payload: StatisticRevisionCreate,
        *,
        actor: User,
        ip_address: str | None,
    ) -> StatisticValue:
        return await self._create_linked_revision(
            statistic_id,
            payload,
            actor=actor,
            ip_address=ip_address,
            status=StatisticStatus.DRAFT,
            audit_action="STATISTIC_REVISION_CREATED",
        )

    async def request_review(
        self,
        statistic_id: UUID,
        payload: StatisticRevisionCreate,
        *,
        actor: User,
        ip_address: str | None,
    ) -> StatisticValue:
        return await self._create_linked_revision(
            statistic_id,
            payload,
            actor=actor,
            ip_address=ip_address,
            status=StatisticStatus.NEEDS_REVIEW,
            audit_action="STATISTIC_REVIEW_REQUESTED",
        )

    async def _create_linked_revision(
        self,
        statistic_id: UUID,
        payload: StatisticRevisionCreate,
        *,
        actor: User,
        ip_address: str | None,
        status: StatisticStatus,
        audit_action: str,
    ) -> StatisticValue:
        approved = await self.repository.get_by_id(statistic_id)
        if not approved:
            raise NotFoundError("statistic", statistic_id)
        self._enforce_bank_scope(actor, approved.bank_id)
        if approved.status != StatisticStatus.VERIFIED or not approved.is_current_approved:
            raise ConflictError(
                "STATISTIC_NOT_CURRENT_APPROVED",
                "Only the current approved statistic can be revised",
            )
        if await self.repository.has_open_revision(
            approved.bank_id, approved.reporting_period_id, approved.metric_id
        ):
            raise ConflictError(
                "OPEN_STATISTIC_REVISION_EXISTS",
                "An open correction already exists for this bank, period, and metric",
            )

        revision = StatisticValue(
            bank_id=approved.bank_id,
            reporting_period=approved.reporting_period,
            metric=approved.metric,
            value=approved.value,
            is_missing=approved.is_missing,
            original_value_text=approved.original_value_text,
            original_unit_text=approved.original_unit_text,
            unit=approved.unit,
            currency=approved.currency,
            source=approved.source,
            status=status,
            quality_confidence=approved.quality_confidence,
            notes=approved.notes,
            created_by_id=actor.id,
            updated_by_id=actor.id,
            revised_from_id=approved.id,
            revision_reason=payload.reason,
            version=await self.repository.next_version(
                approved.bank_id, approved.reporting_period_id, approved.metric_id
            ),
            is_current_approved=False,
        )
        self.repository.add(revision)
        await self.session.flush()
        self.audit.record(
            action=audit_action,
            entity_type="statistic_value",
            entity_id=revision.id,
            actor_user_id=actor.id,
            old_values=self._audit_values(approved),
            new_values=self._audit_values(revision),
            reason=payload.reason,
            ip_address=ip_address,
        )
        if status == StatisticStatus.NEEDS_REVIEW:
            await self.notifications.notify_roles(
                {"ADMIN", "REVIEWER"},
                kind="REVIEW_REQUEST",
                title="Approved value needs correction review",
                message=f"A revision of {revision.metric.name_en} was submitted.",
                link="/reviews",
            )
        return revision

    async def approve(
        self,
        statistic_id: UUID,
        payload: StatisticReview,
        *,
        actor: User,
        ip_address: str | None,
    ) -> StatisticValue:
        statistic = await self._reviewable(statistic_id)
        await self.repository.clear_current_approved(
            statistic.bank_id, statistic.reporting_period_id, statistic.metric_id
        )
        statistic.status = StatisticStatus.VERIFIED
        statistic.is_current_approved = True
        statistic.approved_by_id = actor.id
        statistic.approved_at = datetime.now(UTC)
        statistic.updated_by_id = actor.id
        if payload.quality_confidence:
            statistic.quality_confidence = payload.quality_confidence
        await self.session.flush()
        self.audit.record(
            action="STATISTIC_APPROVED",
            entity_type="statistic_value",
            entity_id=statistic.id,
            actor_user_id=actor.id,
            new_values={"status": statistic.status.value, "version": statistic.version},
            reason=payload.reason,
            ip_address=ip_address,
        )
        self.notifications.create(
            user_id=statistic.created_by_id,
            kind="REVIEW_DECISION",
            title="Statistic approved",
            message=(
                f"{statistic.metric.name_en} for {statistic.reporting_period.label} was approved."
            ),
            link="/data-entry",
        )
        return statistic

    async def reject(
        self,
        statistic_id: UUID,
        payload: StatisticReview,
        *,
        actor: User,
        ip_address: str | None,
    ) -> StatisticValue:
        if not payload.reason:
            raise ConflictError("REJECTION_REASON_REQUIRED", "A rejection reason is required")
        statistic = await self._reviewable(statistic_id)
        statistic.status = StatisticStatus.REJECTED
        statistic.rejection_reason = payload.reason
        statistic.updated_by_id = actor.id
        await self.session.flush()
        self.audit.record(
            action="STATISTIC_REJECTED",
            entity_type="statistic_value",
            entity_id=statistic.id,
            actor_user_id=actor.id,
            new_values={"status": statistic.status.value},
            reason=payload.reason,
            ip_address=ip_address,
        )
        self.notifications.create(
            user_id=statistic.created_by_id,
            kind="REVIEW_DECISION",
            title="Statistic returned",
            message=f"{statistic.metric.name_en} was returned: {payload.reason}",
            link="/data-entry",
        )
        return statistic

    async def _editable(self, statistic_id: UUID, actor: User) -> StatisticValue:
        statistic = await self.repository.get_by_id(statistic_id)
        if not statistic:
            raise NotFoundError("statistic", statistic_id)
        if statistic.status not in {StatisticStatus.DRAFT, StatisticStatus.REJECTED}:
            raise ConflictError(
                "STATISTIC_NOT_EDITABLE", "Only draft or rejected statistics can be edited"
            )
        can_correct_requested_revision = statistic.revised_from_id is not None and actor.has_role(
            "DATA_ENTRY_OFFICER"
        )
        if (
            statistic.created_by_id != actor.id
            and not actor.has_role("ADMIN")
            and not can_correct_requested_revision
        ):
            raise AuthorizationError("You can only edit your own draft statistics")
        return statistic

    async def _reviewable(self, statistic_id: UUID) -> StatisticValue:
        statistic = await self.repository.get_by_id(statistic_id)
        if not statistic:
            raise NotFoundError("statistic", statistic_id)
        if statistic.status != StatisticStatus.NEEDS_REVIEW:
            raise ConflictError(
                "STATISTIC_NOT_REVIEWABLE", "Only submitted statistics can be reviewed"
            )
        return statistic

    async def _get_or_create_period(
        self, calendar_system: CalendarSystem, year: int
    ) -> ReportingPeriod:
        period = await self.catalog.get_period(calendar_system.value, year)
        if period:
            return period
        suffix = "E.C." if calendar_system == CalendarSystem.ETHIOPIAN else "G.C."
        period = ReportingPeriod(
            calendar_system=calendar_system,
            year=year,
            label=f"{year} {suffix}",
        )
        self.catalog.add(period)
        await self.session.flush()
        return period

    async def _resolve_currency(
        self, metric: MetricDefinition, code: str | None
    ) -> Currency | None:
        if code:
            currency = await self.catalog.get_currency_by_code(code)
            if not currency or not currency.is_active:
                raise NotFoundError("currency", code)
            return currency
        if metric.value_type.value == "MONEY":
            if metric.default_currency is None:
                raise ConflictError(
                    "METRIC_CURRENCY_REQUIRED", "This monetary metric has no default currency"
                )
            return metric.default_currency
        return None

    async def _resolve_source(self, source_id: UUID | None) -> StatisticSource | None:
        if source_id is None:
            return None
        source = await self.sources.get_by_id(source_id)
        if not source:
            raise NotFoundError("statistic_source", source_id)
        return source

    @staticmethod
    def _canonical_value(
        value: Decimal | None, input_unit: Unit, canonical_unit: Unit
    ) -> Decimal | None:
        if value is None:
            return None
        return value * input_unit.multiplier_to_base / canonical_unit.multiplier_to_base

    @staticmethod
    def _validate_unit(metric: MetricDefinition, unit: Unit) -> None:
        if unit.category != metric.default_unit.category:
            raise ConflictError(
                "UNIT_CATEGORY_MISMATCH",
                f"Unit {unit.code} is not compatible with metric {metric.code}",
            )

    @staticmethod
    def _validate_value(metric: MetricDefinition, value: Decimal | None, is_missing: bool) -> None:
        if is_missing:
            if value is not None:
                raise ConflictError("MISSING_VALUE_CONFLICT", "Missing values must be null")
            return
        if value is None:
            raise ConflictError("STATISTIC_VALUE_REQUIRED", "A numeric value is required")
        if value < 0 and not metric.allow_negative:
            raise ConflictError(
                "NEGATIVE_VALUE_NOT_ALLOWED", f"Metric {metric.code} cannot be negative"
            )
        if metric.minimum_value is not None and value < metric.minimum_value:
            raise ConflictError("VALUE_BELOW_MINIMUM", "The value is below the metric minimum")
        if metric.maximum_value is not None and value > metric.maximum_value:
            raise ConflictError("VALUE_ABOVE_MAXIMUM", "The value exceeds the metric maximum")

    @staticmethod
    def _audit_values(statistic: StatisticValue) -> dict[str, object]:
        return {
            "bank_id": str(statistic.bank_id),
            "metric": statistic.metric.code,
            "period": statistic.reporting_period.label,
            "value": str(statistic.value) if statistic.value is not None else None,
            "is_missing": statistic.is_missing,
            "status": statistic.status.value,
            "version": statistic.version,
            "revised_from_id": (
                str(statistic.revised_from_id) if statistic.revised_from_id else None
            ),
        }
