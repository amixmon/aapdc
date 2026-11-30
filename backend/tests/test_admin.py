from io import BytesIO

from httpx import AsyncClient
from PIL import Image


async def test_admin_can_manage_users_and_roles(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    roles_response = await client.get("/api/v1/roles", headers=admin_headers)
    assert roles_response.status_code == 200
    assert {role["code"] for role in roles_response.json()["data"]} == {
        "ADMIN",
        "ANALYST",
        "DATA_ENTRY_OFFICER",
        "REVIEWER",
        "VIEWER",
    }

    create_response = await client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "email": "viewer@example.com",
            "full_name": "Portal Viewer",
            "password": "StrongViewerPass123!",
            "role_codes": ["VIEWER"],
            "status": "ACTIVE",
        },
    )
    assert create_response.status_code == 201
    user = create_response.json()["data"]["user"]
    assert user["role_codes"] == ["VIEWER"]

    list_response = await client.get(
        "/api/v1/users?role=VIEWER&status=ACTIVE", headers=admin_headers
    )
    assert list_response.status_code == 200
    assert list_response.json()["meta"]["pagination"]["total"] == 1

    viewer_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "viewer@example.com", "password": "StrongViewerPass123!"},
    )
    viewer_headers = {"Authorization": f"Bearer {viewer_login.json()['data']['access_token']}"}
    forbidden = await client.get("/api/v1/users", headers=viewer_headers)
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "ACCESS_DENIED"


async def test_admin_can_create_and_partially_update_a_bank(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    create_response = await client.post(
        "/api/v1/banks",
        headers=admin_headers,
        json={
            "code": "TST",
            "name_en": "Test Commercial Bank",
            "name_am": "የሙከራ ባንክ",
            "profile": {
                "year_established": 2010,
                "establishment_calendar": "GREGORIAN",
                "headquarters_address": "Addis Ababa",
            },
        },
    )
    assert create_response.status_code == 201
    bank = create_response.json()["data"]

    update_response = await client.patch(
        f"/api/v1/banks/{bank['id']}",
        headers=admin_headers,
        json={"profile": {"website": "https://example.com"}},
    )
    assert update_response.status_code == 200
    profile = update_response.json()["data"]["profile"]
    assert profile["website"] == "https://example.com/"
    assert profile["year_established"] == 2010
    assert profile["headquarters_address"] == "Addis Ababa"

    list_response = await client.get("/api/v1/banks?search=TST", headers=admin_headers)
    assert list_response.status_code == 200
    assert list_response.json()["meta"]["pagination"]["total"] == 1


async def test_admin_logo_upload_is_resized_compressed_and_served_as_webp(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    create_response = await client.post(
        "/api/v1/banks",
        headers=admin_headers,
        json={"code": "LOGO", "name_en": "Logo Test Bank"},
    )
    bank_id = create_response.json()["data"]["id"]
    source = BytesIO()
    Image.new("RGBA", (1200, 600), (34, 158, 217, 190)).save(source, format="PNG")

    upload_response = await client.post(
        f"/api/v1/banks/{bank_id}/logo",
        headers=admin_headers,
        files={"logo": ("bank-logo.png", source.getvalue(), "image/png")},
    )
    assert upload_response.status_code == 200
    bank = upload_response.json()["data"]
    assert bank["logo_url"].endswith(".webp")
    assert bank["logo_width"] == 512
    assert bank["logo_height"] == 256
    assert 0 < bank["logo_size_bytes"] < len(source.getvalue())

    media_response = await client.get(bank["logo_url"])
    assert media_response.status_code == 200
    assert media_response.headers["content-type"] == "image/webp"
    with Image.open(BytesIO(media_response.content)) as converted:
        assert converted.format == "WEBP"
        assert converted.size == (512, 256)

    invalid_response = await client.post(
        f"/api/v1/banks/{bank_id}/logo",
        headers=admin_headers,
        files={"logo": ("bank-logo.svg", b"<svg></svg>", "image/svg+xml")},
    )
    assert invalid_response.status_code == 400
    assert invalid_response.json()["error"]["code"] == "UNSUPPORTED_BANK_LOGO_TYPE"


async def test_final_active_admin_cannot_be_suspended(
    client: AsyncClient, admin_headers: dict[str, str], admin_tokens: dict[str, object]
) -> None:
    admin_id = admin_tokens["user"]["id"]  # type: ignore[index]
    response = await client.patch(
        f"/api/v1/users/{admin_id}",
        headers=admin_headers,
        json={"status": "SUSPENDED"},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] in {"LAST_ADMIN_REQUIRED", "SELF_SUSPENSION"}
