from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.repositories.analytics import AnalyticsRepository
from app.schemas.forecast import ForecastMethod, ForecastPoint, ForecastRead


class ForecastService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = AnalyticsRepository(session)

    async def calculate(
        self,
        *,
        bank_id: UUID,
        metric_code: str,
        year_from: int | None,
        year_to: int | None,
        horizon: int,
        method: ForecastMethod,
    ) -> ForecastRead:
        bank = await self.repository.get_bank(bank_id)
        if bank is None:
            raise NotFoundError("bank", bank_id)
        values = await self.repository.list_verified_values(
            bank_ids=[bank_id],
            metric_codes=[metric_code.upper()],
            year_from=year_from,
            year_to=year_to,
        )
        historical = sorted(
            (
                (value.reporting_period.year, float(value.value))
                for value in values
                if not value.is_missing and value.value is not None
            ),
            key=lambda item: item[0],
        )
        if not historical:
            raise NotFoundError("metric data", metric_code)
        warning = None
        if len(historical) < 2:
            warning = "At least two historical values are needed for a forecast."
            projected: list[tuple[int, float]] = []
        else:
            last_year, last_value = historical[-1]
            if method == ForecastMethod.CAGR and historical[0][1] > 0 and last_value >= 0:
                elapsed = historical[-1][0] - historical[0][0]
                rate = (last_value / historical[0][1]) ** (1 / elapsed) - 1 if elapsed > 0 else 0
                projected = [
                    (last_year + step, last_value * ((1 + rate) ** step))
                    for step in range(1, horizon + 1)
                ]
            else:
                if method == ForecastMethod.CAGR:
                    warning = "CAGR requires positive values; linear trend was used."
                mean_year = sum(year for year, _ in historical) / len(historical)
                mean_value = sum(value for _, value in historical) / len(historical)
                denominator = sum((year - mean_year) ** 2 for year, _ in historical)
                slope = (
                    sum((year - mean_year) * (value - mean_value) for year, value in historical)
                    / denominator
                    if denominator
                    else 0
                )
                intercept = mean_value - slope * mean_year
                projected = [
                    (last_year + step, intercept + slope * (last_year + step))
                    for step in range(1, horizon + 1)
                ]
        metric = values[0].metric
        return ForecastRead(
            bank_id=bank.id,
            bank_name=bank.name_en,
            metric_code=metric.code,
            metric_name=metric.name_en,
            unit_code=values[0].unit.code,
            method=method,
            horizon=horizon,
            points=[
                ForecastPoint(year=year, value=value, forecast=False) for year, value in historical
            ]
            + [ForecastPoint(year=year, value=value, forecast=True) for year, value in projected],
            warning=warning,
        )
