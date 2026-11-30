from uuid import UUID

from fastapi import APIRouter, Query

from app.core.exceptions import AuthorizationError, ConflictError
from app.dependencies.auth import CurrentUser, SessionDep
from app.schemas.common import ApiResponse, success_response
from app.schemas.forecast import ForecastMethod, ForecastRead
from app.services.forecast import ForecastService

router = APIRouter(prefix="/forecasts", tags=["Forecasts"])


@router.get("", response_model=ApiResponse[ForecastRead])
async def forecast(
    session: SessionDep,
    current_user: CurrentUser,
    bank_id: UUID,
    metric_code: str = Query(min_length=1, max_length=80),
    year_from: int | None = Query(default=None, ge=1900, le=2500),
    year_to: int | None = Query(default=None, ge=1900, le=2500),
    horizon: int = Query(default=3, ge=1, le=3),
    method: ForecastMethod = ForecastMethod.LINEAR,
) -> ApiResponse[ForecastRead]:
    if year_from is not None and year_to is not None and year_from > year_to:
        raise ConflictError("INVALID_YEAR_RANGE", "year_from cannot be greater than year_to")
    if current_user.bank_id is not None and current_user.bank_id != bank_id:
        raise AuthorizationError()
    return success_response(
        await ForecastService(session).calculate(
            bank_id=bank_id,
            metric_code=metric_code,
            year_from=year_from,
            year_to=year_to,
            horizon=horizon,
            method=method,
        )
    )
