from typing import Any

from pydantic import BaseModel, Field


class ApiErrorPayload(BaseModel):
    code: str
    message: str
    details: list[Any] = Field(default_factory=list)


class ApiResponse[T](BaseModel):
    data: T | None
    meta: dict[str, Any] = Field(default_factory=dict)
    error: ApiErrorPayload | None = None


class PaginationMeta(BaseModel):
    page: int
    page_size: int
    total: int
    pages: int


def success_response[T](
    data: T,
    *,
    meta: dict[str, Any] | None = None,
) -> ApiResponse[T]:
    return ApiResponse(data=data, meta=meta or {}, error=None)
