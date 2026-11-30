import os
import shutil
from collections.abc import AsyncIterator
from pathlib import Path

TEST_MEDIA_ROOT = Path("/tmp/banklytics-test-media")

os.environ.update(
    {
        "APP_ENV": "test",
        "APP_SECRET": "test-secret-key-that-is-long-enough-for-jwt-signing",
        "DATABASE_URL": "sqlite+aiosqlite:///:memory:",
        "REDIS_ENABLED": "false",
        "MEDIA_ROOT": str(TEST_MEDIA_ROOT),
        "INITIAL_ADMIN_EMAIL": "admin@example.com",
        "INITIAL_ADMIN_PASSWORD": "StrongAdminPass123!",
        "INITIAL_ADMIN_NAME": "Test Administrator",
    }
)

import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.bootstrap import seed_foundation  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import AsyncSessionFactory, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest_asyncio.fixture(autouse=True)
async def reset_database() -> AsyncIterator[None]:
    shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
        await connection.run_sync(Base.metadata.create_all)
    async with AsyncSessionFactory() as session:
        await seed_foundation(session, get_settings())
    yield
    shutil.rmtree(TEST_MEDIA_ROOT, ignore_errors=True)


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client


@pytest_asyncio.fixture
async def admin_tokens(client: AsyncClient) -> dict[str, object]:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "StrongAdminPass123!"},
    )
    assert response.status_code == 200
    return response.json()["data"]


@pytest_asyncio.fixture
async def admin_headers(admin_tokens: dict[str, object]) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_tokens['access_token']}"}
