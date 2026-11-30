from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Query

from app.core.exceptions import ConflictError
from app.dependencies.auth import CurrentUser, SessionDep, enforce_bank_scope
from app.schemas.analytics import (
    BankAnalyticsRead,
    ComparisonAnalyticsRead,
    DashboardAnalyticsRead,
)
from app.schemas.common import ApiResponse, success_response
from app.services.analytics import DEFAULT_DETAIL_METRIC_CODES, AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _validate_year_range(year_from: int | None, year_to: int | None) -> None:
    if year_from is not None and year_to is not None and year_from > year_to:
        raise ConflictError("INVALID_YEAR_RANGE", "year_from cannot be greater than year_to")


@router.get("/dashboard", response_model=ApiResponse[DashboardAnalyticsRead])
async def dashboard_analytics(
    session: SessionDep,
    current_user: CurrentUser,
    bank_id: UUID | None = None,
    year_from: int | None = Query(default=None, ge=1900, le=2500),
    year_to: int | None = Query(default=None, ge=1900, le=2500),
    ranking_year: int | None = Query(default=None, ge=1900, le=2500),
) -> ApiResponse[DashboardAnalyticsRead]:
    _validate_year_range(year_from, year_to)
    result = await AnalyticsService(session).dashboard(
        bank_id=current_user.bank_id or bank_id,
        year_from=year_from,
        year_to=year_to,
        ranking_year=ranking_year,
    )
    return success_response(result)


@router.get("/banks/{bank_id}", response_model=ApiResponse[BankAnalyticsRead])
async def bank_analytics(
    bank_id: UUID,
    session: SessionDep,
    current_user: CurrentUser,
    metric_codes: Annotated[list[str] | None, Query()] = None,
    year_from: int | None = Query(default=None, ge=1900, le=2500),
    year_to: int | None = Query(default=None, ge=1900, le=2500),
) -> ApiResponse[BankAnalyticsRead]:
    _validate_year_range(year_from, year_to)
    enforce_bank_scope(current_user, bank_id)
    normalized_codes = (
        [code.strip().upper() for code in metric_codes if code.strip()]
        if metric_codes
        else DEFAULT_DETAIL_METRIC_CODES
    )
    result = await AnalyticsService(session).bank_detail(
        bank_id,
        metric_codes=normalized_codes,
        year_from=year_from,
        year_to=year_to,
    )
    return success_response(result)


@router.get("/compare", response_model=ApiResponse[ComparisonAnalyticsRead])
async def comparison_analytics(
    bank_ids: Annotated[list[UUID], Query(min_length=2, max_length=5)],
    metric_codes: Annotated[list[str], Query(min_length=1, max_length=4)],
    session: SessionDep,
    current_user: CurrentUser,
    year_from: int | None = Query(default=None, ge=1900, le=2500),
    year_to: int | None = Query(default=None, ge=1900, le=2500),
    mode: Literal["ABSOLUTE", "GROWTH", "INDEXED", "NORMALIZED"] = "ABSOLUTE",
) -> ApiResponse[ComparisonAnalyticsRead]:
    _validate_year_range(year_from, year_to)
    if current_user.bank_id is not None:
        for bank_id in bank_ids:
            enforce_bank_scope(current_user, bank_id)
    normalized_codes = [code.strip().upper() for code in metric_codes if code.strip()]
    result = await AnalyticsService(session).compare(
        bank_ids=list(dict.fromkeys(bank_ids)),
        metric_codes=list(dict.fromkeys(normalized_codes)),
        year_from=year_from,
        year_to=year_to,
        mode=mode,
    )
    return success_response(result)
