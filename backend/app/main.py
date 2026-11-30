from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from time import perf_counter
from uuid import uuid4

import structlog
from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from redis.asyncio import Redis
from sqlalchemy.exc import IntegrityError
from starlette.responses import Response

from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.exceptions import AppError, AuthenticationError
from app.core.logging import configure_logging
from app.schemas.common import ApiErrorPayload, ApiResponse, success_response

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    app.state.redis = (
        Redis.from_url(settings.redis_url, decode_responses=True)
        if settings.redis_enabled
        else None
    )
    logger.info("application_started", environment=settings.app_env)
    try:
        yield
    finally:
        if app.state.redis is not None:
            await app.state.redis.aclose()
        logger.info("application_stopped")


def _error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    details: list[object] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    envelope = ApiResponse[object](
        data=None,
        meta={},
        error=ApiErrorPayload(code=code, message=message, details=details or []),
    )
    return JSONResponse(
        status_code=status_code,
        content=jsonable_encoder(envelope),
        headers=headers,
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    application_settings = settings or get_settings()
    configure_logging(application_settings.log_level)

    app = FastAPI(
        title=application_settings.app_name,
        version="0.1.0",
        description="Offline-first banking statistics and analytics API",
        lifespan=lifespan,
    )
    public_logo_root = application_settings.media_root / "bank-logos"
    public_logo_root.mkdir(parents=True, exist_ok=True)
    app.mount(
        f"{application_settings.api_v1_prefix}/media/bank-logos",
        StaticFiles(directory=public_logo_root),
        name="media",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=application_settings.cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
    )

    @app.middleware("http")
    async def request_context(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        request_id = request.headers.get("x-request-id", str(uuid4()))
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            request_id=request_id,
            method=request.method,
            path=request.url.path,
        )
        started_at = perf_counter()
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("request_failed")
            raise
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "request_completed",
            status_code=response.status_code,
            duration_ms=round((perf_counter() - started_at) * 1000, 2),
        )
        return response

    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if isinstance(exc, AuthenticationError) else None
        return _error_response(
            status_code=exc.status_code,
            code=exc.code,
            message=exc.message,
            details=exc.details,
            headers=headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        return _error_response(
            status_code=422,
            code="VALIDATION_ERROR",
            message="One or more fields are invalid",
            details=jsonable_encoder(exc.errors()),
        )

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(_: Request, exc: IntegrityError) -> JSONResponse:
        logger.warning("database_integrity_error", exception=str(exc.orig))
        return _error_response(
            status_code=409,
            code="DATA_CONFLICT",
            message="The request conflicts with an existing record",
        )

    @app.exception_handler(Exception)
    async def unhandled_error_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled_application_error", exception=str(exc))
        return _error_response(
            status_code=500,
            code="INTERNAL_SERVER_ERROR",
            message="An unexpected error occurred",
        )

    @app.get("/", include_in_schema=False)
    async def root() -> ApiResponse[dict[str, str]]:
        return success_response({"service": application_settings.app_name, "docs": "/docs"})

    app.include_router(api_v1_router, prefix=application_settings.api_v1_prefix)
    return app


app = create_app()
