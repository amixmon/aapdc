from httpx import AsyncClient


async def test_login_me_refresh_and_logout(
    client: AsyncClient, admin_tokens: dict[str, object]
) -> None:
    access_token = str(admin_tokens["access_token"])
    refresh_token = str(admin_tokens["refresh_token"])

    me_response = await client.get(
        "/api/v1/auth/me", headers={"Authorization": f"Bearer {access_token}"}
    )
    assert me_response.status_code == 200
    assert me_response.json()["data"]["email"] == "admin@example.com"
    assert me_response.json()["data"]["role_codes"] == ["ADMIN"]

    refresh_response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
    )
    assert refresh_response.status_code == 200
    replacement = refresh_response.json()["data"]
    assert replacement["refresh_token"] != refresh_token

    reused_response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
    )
    assert reused_response.status_code == 401
    assert reused_response.json()["error"]["code"] == "AUTHENTICATION_REQUIRED"

    logout_response = await client.post(
        "/api/v1/auth/logout",
        json={"refresh_token": replacement["refresh_token"]},
        headers={"Authorization": f"Bearer {replacement['access_token']}"},
    )
    assert logout_response.status_code == 200

    revoked_response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": replacement["refresh_token"]}
    )
    assert revoked_response.status_code == 401


async def test_invalid_login_uses_standard_error_envelope(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "incorrect-password"},
    )
    assert response.status_code == 401
    assert response.json() == {
        "data": None,
        "meta": {},
        "error": {
            "code": "AUTHENTICATION_REQUIRED",
            "message": "The email or password is incorrect",
            "details": [],
        },
    }


async def test_health_endpoints_are_available_without_authentication(
    client: AsyncClient,
) -> None:
    live = await client.get("/api/v1/health/live")
    ready = await client.get("/api/v1/health/ready")

    assert live.status_code == 200
    assert live.json()["data"]["status"] == "ok"
    assert ready.status_code == 200
    assert ready.json()["data"]["components"] == {
        "database": "ok",
        "redis": "disabled",
    }
