from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query, Request
from fastapi.responses import Response

from app.core.exceptions import ConflictError
from app.dependencies.auth import (
    CurrentUser,
    ReportExporter,
    SessionDep,
    enforce_bank_scope,
)
from app.dependencies.request import client_ip
from app.models.statistic import QualityConfidence
from app.schemas.common import ApiResponse, success_response
from app.schemas.report import ReportHistoryRead, ReportSummaryRead
from app.services.report import ReportFilters, ReportService

router = APIRouter(prefix="/reports", tags=["Reports"])


def _filters(
    bank_id: UUID | None,
    year_from: int | None,
    year_to: int | None,
    metric_code: str | None,
    confidence: QualityConfidence | None,
) -> ReportFilters:
    if year_from is not None and year_to is not None and year_from > year_to:
        raise ConflictError("INVALID_YEAR_RANGE", "year_from cannot be greater than year_to")
    return ReportFilters(
        bank_id=bank_id,
        year_from=year_from,
        year_to=year_to,
        metric_code=metric_code.strip().upper() if metric_code else None,
        confidence=confidence,
    )


@router.get("/summary", response_model=ApiResponse[ReportSummaryRead])
async def report_summary(
    session: SessionDep,
    current_user: CurrentUser,
    bank_id: UUID | None = None,
    year_from: int | None = Query(default=None, ge=1900, le=2500),
    year_to: int | None = Query(default=None, ge=1900, le=2500),
    metric_code: str | None = Query(default=None, max_length=80),
    confidence: QualityConfidence | None = None,
) -> ApiResponse[ReportSummaryRead]:
    if bank_id is not None:
        enforce_bank_scope(current_user, bank_id)
    result = await ReportService(session).summary(
        _filters(current_user.bank_id or bank_id, year_from, year_to, metric_code, confidence)
    )
    return success_response(result)


@router.get("/history", response_model=ApiResponse[list[ReportHistoryRead]])
async def report_history(
    session: SessionDep, _: CurrentUser
) -> ApiResponse[list[ReportHistoryRead]]:
    return success_response(await ReportService(session).history())


@router.get("/export")
async def export_report(
    request: Request,
    session: SessionDep,
    current_user: ReportExporter,
    format: Literal["csv", "xlsx", "pdf"],
    bank_id: UUID | None = None,
    year_from: int | None = Query(default=None, ge=1900, le=2500),
    year_to: int | None = Query(default=None, ge=1900, le=2500),
    metric_code: str | None = Query(default=None, max_length=80),
    confidence: QualityConfidence | None = None,
) -> Response:
    if bank_id is not None:
        enforce_bank_scope(current_user, bank_id)
    filters = _filters(
        current_user.bank_id or bank_id,
        year_from,
        year_to,
        metric_code,
        confidence,
    )
    report = await ReportService(session).export(
        format,
        filters,
        actor=current_user,
        ip_address=client_ip(request),
    )
    return Response(
        content=report.content,
        media_type=report.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{report.filename}"',
            "X-Report-Record-Count": str(report.record_count),
        },
    )
