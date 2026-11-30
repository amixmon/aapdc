from fastapi import APIRouter

from app.api.v1.endpoints import (
    analytics,
    audit,
    auth,
    banks,
    catalogs,
    documents,
    forecasts,
    health,
    imports,
    operations,
    reports,
    roles,
    statistics,
    users,
    workflows,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(roles.router)
api_v1_router.include_router(banks.router)
api_v1_router.include_router(catalogs.router)
api_v1_router.include_router(statistics.router)
api_v1_router.include_router(operations.router)
api_v1_router.include_router(audit.router)
api_v1_router.include_router(analytics.router)
api_v1_router.include_router(reports.router)
api_v1_router.include_router(forecasts.router)
api_v1_router.include_router(workflows.router)
api_v1_router.include_router(imports.router)
api_v1_router.include_router(documents.router)
