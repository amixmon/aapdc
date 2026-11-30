from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.statistic import QualityConfidence, StatisticStatus, StatisticValue
from app.models.user import User
from app.services.audit import AuditService


class StatisticBulkPublisher:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.audit = AuditService(session)

    async def publish_all(self, *, actor: User) -> dict[str, int]:
        result = await self.session.execute(
            select(StatisticValue).order_by(
                StatisticValue.bank_id,
                StatisticValue.reporting_period_id,
                StatisticValue.metric_id,
                StatisticValue.version,
            )
        )
        statistics = list(result.scalars().all())
        newly_approved = [
            statistic for statistic in statistics if statistic.status != StatisticStatus.VERIFIED
        ]
        if not statistics:
            return {
                "total_records": 0,
                "newly_approved": 0,
                "current_approved": 0,
                "low_confidence": 0,
            }

        # Clear the partial unique index first so replacing current versions is safe.
        for statistic in statistics:
            statistic.is_current_approved = False
        await self.session.flush()

        approved_at = datetime.now(UTC)
        latest_by_series: dict[tuple[object, object, object], StatisticValue] = {}
        for statistic in statistics:
            if statistic.status != StatisticStatus.VERIFIED:
                statistic.status = StatisticStatus.VERIFIED
                statistic.approved_by_id = actor.id
                statistic.approved_at = approved_at
                statistic.updated_by_id = actor.id
            key = (
                statistic.bank_id,
                statistic.reporting_period_id,
                statistic.metric_id,
            )
            current_latest = latest_by_series.get(key)
            if current_latest is None or statistic.version > current_latest.version:
                latest_by_series[key] = statistic

        for statistic in latest_by_series.values():
            statistic.is_current_approved = True
        await self.session.flush()

        summary = {
            "total_records": len(statistics),
            "newly_approved": len(newly_approved),
            "current_approved": len(latest_by_series),
            "low_confidence": sum(
                statistic.quality_confidence == QualityConfidence.LOW for statistic in statistics
            ),
        }
        audit_values: dict[str, object] = {**summary}
        self.audit.record(
            action="STATISTICS_BULK_APPROVED",
            entity_type="statistic_value_collection",
            entity_id="all",
            actor_user_id=actor.id,
            new_values=audit_values,
            reason="Administrator explicitly approved all imported statistics for publication",
        )
        await self.session.commit()
        return summary
