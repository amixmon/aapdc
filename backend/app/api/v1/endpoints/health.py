from fastapi import APIRouter, Request, Response, status
from sqlalchemy import text

from app.core.config import get_settings
from app.dependencies.auth import SessionDep
from app.schemas.common import ApiResponse, success_response
from app.schemas.health import HealthStatus

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/live", response_model=ApiResponse[HealthStatus])
async def liveness() -> ApiResponse[HealthStatus]:
    settings = get_settings()
    return success_response(HealthStatus(status="ok", environment=settings.app_env, components={}))


@router.get("/ready", response_model=ApiResponse[HealthStatus])
async def readiness(
    request: Request, response: Response, session: SessionDep
) -> ApiResponse[HealthStatus]:
    settings = get_settings()
    components: dict[str, str] = {}
    is_ready = True

    try:
        await session.execute(text("SELECT 1"))
        components["database"] = "ok"
    except Exception:
        components["database"] = "unavailable"
        is_ready = False

    if settings.redis_enabled:
        redis_client = getattr(request.app.state, "redis", None)
        try:
            if redis_client is None:
                raise RuntimeError("Redis client is unavailable")
            await redis_client.ping()
            components["redis"] = "ok"
        except Exception:
            components["redis"] = "unavailable"
            is_ready = False
    else:
        components["redis"] = "disabled"

    if not is_ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return success_response(
        HealthStatus(
            status="ready" if is_ready else "not_ready",
            environment=settings.app_env,
            components=components,
        )
    )
