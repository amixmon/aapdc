from uuid import UUID

from fastapi import APIRouter, Request, status

from app.dependencies.auth import AdminUser, CurrentUser, SessionDep
from app.dependencies.request import client_ip
from app.repositories.catalog import CatalogRepository
from app.schemas.catalog import (
    CurrencyCreate,
    CurrencyRead,
    MetricCreate,
    MetricRead,
    MetricUpdate,
    UnitCreate,
    UnitRead,
)
from app.schemas.common import ApiResponse, success_response
from app.services.catalog import CatalogService

router = APIRouter(tags=["Statistical catalogs"])


@router.get("/units", response_model=ApiResponse[list[UnitRead]])
async def list_units(session: SessionDep, _: CurrentUser) -> ApiResponse[list[UnitRead]]:
    units = await CatalogRepository(session).list_units()
    return success_response([UnitRead.model_validate(unit) for unit in units])


@router.post("/units", response_model=ApiResponse[UnitRead], status_code=status.HTTP_201_CREATED)
async def create_unit(
    payload: UnitCreate,
    request: Request,
    session: SessionDep,
    administrator: AdminUser,
) -> ApiResponse[UnitRead]:
    unit = await CatalogService(session).create_unit(
        payload, actor_user_id=administrator.id, ip_address=client_ip(request)
    )
    return success_response(UnitRead.model_validate(unit))


@router.get("/currencies", response_model=ApiResponse[list[CurrencyRead]])
async def list_currencies(session: SessionDep, _: CurrentUser) -> ApiResponse[list[CurrencyRead]]:
    currencies = await CatalogRepository(session).list_currencies()
    return success_response([CurrencyRead.model_validate(currency) for currency in currencies])


@router.post(
    "/currencies",
    response_model=ApiResponse[CurrencyRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_currency(
    payload: CurrencyCreate,
    request: Request,
    session: SessionDep,
    administrator: AdminUser,
) -> ApiResponse[CurrencyRead]:
    currency = await CatalogService(session).create_currency(
        payload, actor_user_id=administrator.id, ip_address=client_ip(request)
    )
    return success_response(CurrencyRead.model_validate(currency))


@router.get("/metrics", response_model=ApiResponse[list[MetricRead]])
async def list_metrics(session: SessionDep, _: CurrentUser) -> ApiResponse[list[MetricRead]]:
    metrics = await CatalogRepository(session).list_metrics()
    return success_response([MetricRead.model_validate(metric) for metric in metrics])


@router.post(
    "/metrics", response_model=ApiResponse[MetricRead], status_code=status.HTTP_201_CREATED
)
async def create_metric(
    payload: MetricCreate,
    request: Request,
    session: SessionDep,
    administrator: AdminUser,
) -> ApiResponse[MetricRead]:
    metric = await CatalogService(session).create_metric(
        payload, actor_user_id=administrator.id, ip_address=client_ip(request)
    )
    return success_response(MetricRead.model_validate(metric))


@router.patch("/metrics/{metric_id}", response_model=ApiResponse[MetricRead])
async def update_metric(
    metric_id: UUID,
    payload: MetricUpdate,
    request: Request,
    session: SessionDep,
    administrator: AdminUser,
) -> ApiResponse[MetricRead]:
    metric = await CatalogService(session).update_metric(
        metric_id,
        payload,
        actor_user_id=administrator.id,
        ip_address=client_ip(request),
    )
    return success_response(MetricRead.model_validate(metric))
