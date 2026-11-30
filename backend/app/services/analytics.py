from __future__ import annotations

from collections import defaultdict
from itertools import combinations
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.analytics.calculations import (
    NumericPoint,
    correlation,
    describe,
    indexed,
    interpret_series,
    year_over_year,
)
from app.core.exceptions import NotFoundError
from app.models.bank import Bank
from app.models.operations import BranchStatistic
from app.models.statistic import QualityConfidence, StatisticValue
from app.repositories.analytics import AnalyticsRepository
from app.schemas.analytics import (
    AnalyticsPoint,
    BankAnalyticsRead,
    ComparisonAnalyticsRead,
    ComparisonSeriesRead,
    CompletenessRead,
    DashboardAnalyticsRead,
    MetricRankingRead,
    MetricSeriesRead,
)
from app.schemas.bank import BankRead
from app.schemas.operations import BranchStatisticRead, InfrastructureRead

DASHBOARD_METRIC_CODES = [
    "TOTAL_REVENUE",
    "TOTAL_EXPENSE",
    "PROFIT_BEFORE_TAX",
    "CUSTOMER_DEPOSITS",
    "TOTAL_CAPITAL",
    "NPL",
]
DEFAULT_DETAIL_METRIC_CODES = [
    *DASHBOARD_METRIC_CODES,
    "LOANS",
    "CUSTOMER_COUNT",
]
CORE_COMPLETENESS_CODES = DASHBOARD_METRIC_CODES


def _numeric_points(points: list[AnalyticsPoint]) -> list[NumericPoint]:
    return [{"year": point.year, "value": point.value} for point in points]


def _series_from_values(
    metric_code: str,
    values: list[StatisticValue],
    *,
    aggregate: bool,
    expected_years: list[int],
) -> MetricSeriesRead | None:
    matching = [
        value
        for value in values
        if value.metric.code == metric_code and not value.is_missing and value.value is not None
    ]
    if not matching:
        return None
    by_year: dict[int, list[float]] = defaultdict(list)
    calendars: dict[int, str] = {}
    for value in matching:
        year = value.reporting_period.year
        by_year[year].append(float(value.value) if value.value is not None else 0)
        calendars[year] = value.reporting_period.calendar_system.value
    points = [
        {
            "year": year,
            "calendar_system": calendars[year],
            "value": sum(year_values) if aggregate else year_values[-1],
        }
        for year, year_values in sorted(by_year.items())
    ]
    point_models = [AnalyticsPoint.model_validate(point) for point in points]
    numeric = _numeric_points(point_models)
    metric = matching[0].metric
    return MetricSeriesRead.model_validate(
        {
            "metric_code": metric.code,
            "metric_name": metric.name_en,
            "unit_code": metric.default_unit.code,
            "points": point_models,
            "summary": describe(numeric),
            "observations": interpret_series(
                metric.name_en, numeric, expected_years=expected_years
            ),
        }
    )


def _ratio_series(
    code: str,
    name: str,
    numerator: list[NumericPoint],
    denominator: list[NumericPoint],
) -> MetricSeriesRead | None:
    numerator_by_year = {point["year"]: point["value"] for point in numerator}
    denominator_by_year = {point["year"]: point["value"] for point in denominator}
    points = [
        {
            "year": year,
            "calendar_system": "ETHIOPIAN",
            "value": (numerator_by_year[year] / denominator_by_year[year]) * 100,
        }
        for year in sorted(numerator_by_year.keys() & denominator_by_year.keys())
        if denominator_by_year[year] != 0
    ]
    if not points:
        return None
    point_models = [AnalyticsPoint.model_validate(point) for point in points]
    numeric = _numeric_points(point_models)
    return MetricSeriesRead.model_validate(
        {
            "metric_code": code,
            "metric_name": name,
            "unit_code": "PERCENT",
            "points": point_models,
            "summary": describe(numeric),
            "observations": interpret_series(name, numeric),
        }
    )


def _rankings(
    values: list[StatisticValue],
    metric_codes: list[str],
    *,
    ranking_year: int | None = None,
) -> list[MetricRankingRead]:
    rankings: list[MetricRankingRead] = []
    for metric_code in metric_codes:
        matching = [
            value
            for value in values
            if value.metric.code == metric_code and not value.is_missing and value.value is not None
        ]
        if not matching:
            continue
        selected_year = ranking_year or max(value.reporting_period.year for value in matching)
        selected = [value for value in matching if value.reporting_period.year == selected_year]
        if not selected:
            continue
        selected.sort(key=lambda value: float(value.value or 0), reverse=True)
        rankings.append(
            MetricRankingRead.model_validate(
                {
                    "metric_code": metric_code,
                    "metric_name": matching[0].metric.name_en,
                    "unit_code": matching[0].unit.code,
                    "entries": [
                        {
                            "bank_id": value.bank_id,
                            "bank_name": value.bank.name_en,
                            "value": float(value.value or 0),
                            "year": selected_year,
                        }
                        for value in selected
                    ],
                }
            )
        )
    return rankings


def _completeness(
    banks: list[Bank],
    values: list[StatisticValue],
    years: list[int],
) -> CompletenessRead:
    expected_codes = CORE_COMPLETENESS_CODES
    present: dict[tuple[UUID, int], set[str]] = defaultdict(set)
    for value in values:
        if value.metric.code in expected_codes and not value.is_missing and value.value is not None:
            present[(value.bank_id, value.reporting_period.year)].add(value.metric.code)
    cells: list[dict[str, object]] = []
    for bank in banks:
        bank_id = bank.id
        bank_name = bank.name_en
        for year in years:
            observed_codes = present[(bank_id, year)]
            cells.append(
                {
                    "bank_id": bank_id,
                    "bank_name": bank_name,
                    "year": year,
                    "observed": len(observed_codes),
                    "expected": len(expected_codes),
                    "percentage": (len(observed_codes) / len(expected_codes)) * 100,
                    "missing_metric_codes": sorted(set(expected_codes) - observed_codes),
                }
            )
    observed = sum(len(present[(bank.id, year)]) for bank in banks for year in years)
    expected = len(cells) * len(expected_codes)
    return CompletenessRead.model_validate(
        {
            "expected_metric_codes": expected_codes,
            "observed": observed,
            "expected": expected,
            "percentage": (observed / expected) * 100 if expected else 0,
            "cells": cells,
        }
    )


class AnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = AnalyticsRepository(session)

    async def dashboard(
        self,
        *,
        bank_id: UUID | None,
        year_from: int | None,
        year_to: int | None,
        ranking_year: int | None,
    ) -> DashboardAnalyticsRead:
        bank_ids = [bank_id] if bank_id else None
        banks = await self.repository.list_banks(bank_ids)
        all_values = await self.repository.list_verified_values(
            bank_ids=bank_ids, year_from=year_from, year_to=year_to
        )
        years = sorted({value.reporting_period.year for value in all_values})
        trends = [
            series
            for code in DASHBOARD_METRIC_CODES
            if (
                series := _series_from_values(
                    code, all_values, aggregate=True, expected_years=years
                )
            )
            is not None
        ]
        branches = await self.repository.list_branches(
            bank_ids=bank_ids, year_from=year_from, year_to=year_to
        )
        latest_branch_by_bank: dict[UUID, BranchStatistic] = {}
        for branch in branches:
            current = latest_branch_by_bank.get(branch.bank_id)
            if current is None or branch.reporting_period.year > current.reporting_period.year:
                latest_branch_by_bank[branch.bank_id] = branch
        latest_branches = list(latest_branch_by_bank.values())
        completeness = _completeness(banks, all_values, years)
        observations = [observation for series in trends for observation in series.observations[:1]]
        series_by_code = {series.metric_code: series for series in trends}
        revenue = series_by_code.get("TOTAL_REVENUE")
        expense = series_by_code.get("TOTAL_EXPENSE")
        if revenue and expense:
            revenue_points = {point.year: point.value for point in revenue.points}
            expense_points = {point.year: point.value for point in expense.points}
            common = sorted(revenue_points.keys() & expense_points.keys())
            if common and revenue_points[common[-1]]:
                ratio = expense_points[common[-1]] / revenue_points[common[-1]] * 100
                observations.append(
                    f"Industry expenses were {ratio:.1f}% of revenue in {common[-1]}."
                )
        return DashboardAnalyticsRead.model_validate(
            {
                "available_years": years,
                "kpis": {
                    "total_banks": len(banks),
                    "banks_with_verified_data": len({value.bank_id for value in all_values}),
                    "reporting_periods": len(years),
                    "current_verified_records": len(all_values),
                    "low_confidence_records": sum(
                        value.quality_confidence == QualityConfidence.LOW for value in all_values
                    ),
                },
                "metric_trends": trends,
                "rankings": _rankings(
                    all_values,
                    DASHBOARD_METRIC_CODES,
                    ranking_year=ranking_year,
                ),
                "branch_distribution": {
                    "addis_ababa": sum(item.addis_ababa_branches for item in latest_branches),
                    "regional": sum(item.regional_branches for item in latest_branches),
                    "nationwide": sum(item.nationwide_total_branches for item in latest_branches),
                    "banks_reporting": len(latest_branches),
                },
                "completeness": completeness,
                "observations": observations[:7],
            }
        )

    async def bank_detail(
        self,
        bank_id: UUID,
        *,
        metric_codes: list[str] | None,
        year_from: int | None,
        year_to: int | None,
    ) -> BankAnalyticsRead:
        bank = await self.repository.get_bank(bank_id)
        if bank is None:
            raise NotFoundError("bank", bank_id)
        values = await self.repository.list_verified_values(
            bank_ids=[bank_id], year_from=year_from, year_to=year_to
        )
        years = sorted({value.reporting_period.year for value in values})
        selected_codes = metric_codes or DEFAULT_DETAIL_METRIC_CODES
        series = [
            item
            for code in selected_codes
            if (item := _series_from_values(code, values, aggregate=False, expected_years=years))
            is not None
        ]
        numeric_by_code = {item.metric_code: _numeric_points(item.points) for item in series}
        ratio_series = [
            ratio
            for ratio in (
                _ratio_series(
                    "PROFIT_MARGIN",
                    "Profit margin",
                    numeric_by_code.get("PROFIT_BEFORE_TAX", []),
                    numeric_by_code.get("TOTAL_REVENUE", []),
                ),
                _ratio_series(
                    "EXPENSE_TO_INCOME",
                    "Expense-to-income ratio",
                    numeric_by_code.get("TOTAL_EXPENSE", []),
                    numeric_by_code.get("TOTAL_REVENUE", []),
                ),
                _ratio_series(
                    "NPL_TO_LOANS",
                    "NPL-to-loans ratio",
                    numeric_by_code.get("NPL", []),
                    numeric_by_code.get("LOANS", []),
                ),
            )
            if ratio is not None
        ]
        branches = await self.repository.list_branches(
            bank_ids=[bank_id], year_from=year_from, year_to=year_to
        )
        branch_points: list[NumericPoint] = [
            {
                "year": branch.reporting_period.year,
                "value": float(branch.nationwide_total_branches),
            }
            for branch in branches
        ]
        if len(branch_points) > 1:
            growth_points = [
                point for point in year_over_year(branch_points) if point["percentage"] is not None
            ]
            branch_series = MetricSeriesRead.model_validate(
                {
                    "metric_code": "BRANCH_GROWTH",
                    "metric_name": "Branch growth",
                    "unit_code": "PERCENT",
                    "points": [
                        {
                            "year": point["year"],
                            "calendar_system": "ETHIOPIAN",
                            "value": point["percentage"],
                        }
                        for point in growth_points
                    ],
                    "summary": describe(
                        [
                            {
                                "year": point["year"],
                                "value": float(point["percentage"] or 0),
                            }
                            for point in growth_points
                        ]
                    ),
                    "observations": interpret_series("Branch count", branch_points),
                }
            )
            ratio_series.append(branch_series)
        correlations = []
        for first_code, second_code in combinations(numeric_by_code, 2):
            coefficient = correlation(numeric_by_code[first_code], numeric_by_code[second_code])
            if coefficient is not None:
                common_years = {point["year"] for point in numeric_by_code[first_code]} & {
                    point["year"] for point in numeric_by_code[second_code]
                }
                correlations.append(
                    {
                        "first_metric_code": first_code,
                        "second_metric_code": second_code,
                        "coefficient": coefficient,
                        "observations": len(common_years),
                    }
                )
        observations = [
            observation
            for item in [*series, *ratio_series]
            for observation in item.observations[:1]
        ]
        return BankAnalyticsRead.model_validate(
            {
                "bank": BankRead.model_validate(bank),
                "available_years": years,
                "metric_series": series,
                "ratio_series": ratio_series,
                "correlations": correlations,
                "completeness": _completeness([bank], values, years),
                "quality": {
                    "total": len(values),
                    "low_confidence": sum(
                        value.quality_confidence == QualityConfidence.LOW for value in values
                    ),
                    "missing": sum(value.is_missing for value in values),
                    "without_source": sum(value.source_id is None for value in values),
                },
                "branches": [BranchStatisticRead.model_validate(item) for item in branches],
                "infrastructure": [
                    InfrastructureRead.model_validate(item)
                    for item in await self.repository.list_infrastructure(bank_id)
                ],
                "observations": observations[:8],
            }
        )

    async def compare(
        self,
        *,
        bank_ids: list[UUID],
        metric_codes: list[str],
        year_from: int | None,
        year_to: int | None,
        mode: str,
    ) -> ComparisonAnalyticsRead:
        values = await self.repository.list_verified_values(
            bank_ids=bank_ids,
            metric_codes=metric_codes,
            year_from=year_from,
            year_to=year_to,
        )
        years = sorted({value.reporting_period.year for value in values})
        raw_series: list[ComparisonSeriesRead] = []
        for bank_id in bank_ids:
            bank_values = [value for value in values if value.bank_id == bank_id]
            for metric_code in metric_codes:
                item = _series_from_values(
                    metric_code, bank_values, aggregate=False, expected_years=years
                )
                if item is not None:
                    raw_series.append(
                        ComparisonSeriesRead(
                            **item.model_dump(),
                            bank_id=bank_id,
                            bank_name=bank_values[0].bank.name_en,
                        )
                    )

        if mode == "GROWTH":
            for item in raw_series:
                growth = year_over_year(_numeric_points(item.points))
                item.points = [
                    AnalyticsPoint(
                        year=point["year"],
                        calendar_system="ETHIOPIAN",
                        value=float(point["percentage"] or 0),
                    )
                    for point in growth
                    if point["percentage"] is not None
                ]
                item.unit_code = "PERCENT"
        elif mode == "INDEXED":
            for item in raw_series:
                item.points = [
                    AnalyticsPoint(**point, calendar_system="ETHIOPIAN")
                    for point in indexed(_numeric_points(item.points))
                ]
                item.unit_code = "INDEX"
        elif mode == "NORMALIZED":
            leaders: dict[tuple[str, int], float] = defaultdict(float)
            for item in raw_series:
                for point in item.points:
                    key = (item.metric_code, point.year)
                    leaders[key] = max(leaders[key], abs(point.value))
            for item in raw_series:
                item.points = [
                    AnalyticsPoint(
                        year=point.year,
                        calendar_system=point.calendar_system,
                        value=(
                            point.value / leaders[(item.metric_code, point.year)] * 100
                            if leaders[(item.metric_code, point.year)]
                            else 0
                        ),
                    )
                    for point in item.points
                ]
                item.unit_code = "PERCENT_OF_LEADER"
        for item in raw_series:
            numeric = _numeric_points(item.points)
            item.summary = item.summary.model_validate(describe(numeric))
            item.observations = interpret_series(item.metric_name, numeric)
        return ComparisonAnalyticsRead.model_validate(
            {
                "mode": mode,
                "available_years": years,
                "series": raw_series,
                "rankings": _rankings(values, metric_codes),
            }
        )
