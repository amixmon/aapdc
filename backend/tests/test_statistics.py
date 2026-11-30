from decimal import Decimal

from httpx import AsyncClient


async def create_bank(client: AsyncClient, headers: dict[str, str]) -> dict[str, object]:
    response = await client.post(
        "/api/v1/banks",
        headers=headers,
        json={"code": "PH2", "name_en": "Phase Two Bank"},
    )
    assert response.status_code == 201
    return response.json()["data"]


async def create_user_and_login(
    client: AsyncClient,
    admin_headers: dict[str, str],
    *,
    email: str,
    role: str,
) -> dict[str, str]:
    password = "StrongWorkflowPass123!"
    create_response = await client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "email": email,
            "full_name": f"{role} User",
            "password": password,
            "role_codes": [role],
            "status": "ACTIVE",
        },
    )
    assert create_response.status_code == 201
    login_response = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert login_response.status_code == 200
    token = login_response.json()["data"]["access_token"]
    return {"Authorization": f"Bearer {token}"}


async def test_seeded_statistical_catalogs_are_available(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    metrics = await client.get("/api/v1/metrics", headers=admin_headers)
    units = await client.get("/api/v1/units", headers=admin_headers)
    currencies = await client.get("/api/v1/currencies", headers=admin_headers)

    assert metrics.status_code == 200
    assert "TOTAL_REVENUE" in {metric["code"] for metric in metrics.json()["data"]}
    assert "NPL" in {metric["code"] for metric in metrics.json()["data"]}
    assert "BILLION_ETB" in {unit["code"] for unit in units.json()["data"]}
    assert [currency["code"] for currency in currencies.json()["data"]] == ["ETB"]


async def test_statistic_workflow_normalizes_units_and_versions_approval(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    bank = await create_bank(client, admin_headers)
    data_entry_headers = await create_user_and_login(
        client,
        admin_headers,
        email="entry@example.com",
        role="DATA_ENTRY_OFFICER",
    )
    reviewer_headers = await create_user_and_login(
        client,
        admin_headers,
        email="reviewer@example.com",
        role="REVIEWER",
    )
    viewer_headers = await create_user_and_login(
        client,
        admin_headers,
        email="worker@example.com",
        role="VIEWER",
    )
    source_response = await client.post(
        "/api/v1/sources",
        headers=data_entry_headers,
        json={
            "source_type": "ANNUAL_REPORT",
            "title": "Phase Two Bank 2017 E.C. Annual Report",
            "organization": "Phase Two Bank",
            "report_year": 2017,
            "page_or_section": "Financial statements",
        },
    )
    assert source_response.status_code == 201
    source_id = source_response.json()["data"]["id"]

    payload = {
        "bank_id": bank["id"],
        "year": 2017,
        "calendar_system": "ETHIOPIAN",
        "metric_code": "TOTAL_REVENUE",
        "value": "15.5",
        "unit_code": "BILLION_ETB",
        "currency_code": "ETB",
        "source_id": source_id,
        "quality_confidence": "HIGH",
    }
    create_response = await client.post(
        "/api/v1/statistics", headers=data_entry_headers, json=payload
    )
    assert create_response.status_code == 201
    first = create_response.json()["data"]
    assert Decimal(str(first["value"])) == Decimal("15500000000")
    assert first["unit"]["code"] == "ETB"
    assert first["original_unit_text"] == "BILLION_ETB"
    assert first["reporting_period"]["label"] == "2017 E.C."
    assert first["status"] == "DRAFT"
    assert first["version"] == 1

    submit_response = await client.post(
        f"/api/v1/statistics/{first['id']}/submit", headers=data_entry_headers
    )
    assert submit_response.status_code == 200
    forbidden_approval = await client.post(
        f"/api/v1/statistics/{first['id']}/approve",
        headers=data_entry_headers,
        json={},
    )
    assert forbidden_approval.status_code == 403
    approval = await client.post(
        f"/api/v1/statistics/{first['id']}/approve",
        headers=reviewer_headers,
        json={"reason": "Matched the annual report", "quality_confidence": "HIGH"},
    )
    assert approval.status_code == 200
    assert approval.json()["data"]["is_current_approved"] is True

    immutable = await client.patch(
        f"/api/v1/statistics/{first['id']}",
        headers=data_entry_headers,
        json={"value": "16"},
    )
    assert immutable.status_code == 409
    assert immutable.json()["error"]["code"] == "STATISTIC_NOT_EDITABLE"

    blank_reason = await client.post(
        f"/api/v1/statistics/{first['id']}/review-requests",
        headers=viewer_headers,
        json={"reason": "   "},
    )
    assert blank_reason.status_code == 422

    second_response = await client.post(
        f"/api/v1/statistics/{first['id']}/review-requests",
        headers=viewer_headers,
        json={"reason": "The published total needs correction"},
    )
    assert second_response.status_code == 201
    second = second_response.json()["data"]
    assert second["version"] == 2
    assert second["status"] == "NEEDS_REVIEW"
    assert second["revised_from_id"] == first["id"]
    assert second["revision_reason"] == "The published total needs correction"

    duplicate_revision = await client.post(
        f"/api/v1/statistics/{first['id']}/review-requests",
        headers=viewer_headers,
        json={"reason": "Try to open another correction"},
    )
    assert duplicate_revision.status_code == 409
    assert duplicate_revision.json()["error"]["code"] == "OPEN_STATISTIC_REVISION_EXISTS"

    still_current = await client.get(
        f"/api/v1/statistics?bank_id={bank['id']}&metric_code=TOTAL_REVENUE"
        "&current_verified_only=true",
        headers=reviewer_headers,
    )
    assert still_current.json()["data"][0]["version"] == 1

    worker_cannot_edit = await client.patch(
        f"/api/v1/statistics/{second['id']}",
        headers=viewer_headers,
        json={"value": "16000000000"},
    )
    assert worker_cannot_edit.status_code == 403

    correction_requested = await client.post(
        f"/api/v1/statistics/{second['id']}/reject",
        headers=reviewer_headers,
        json={"reason": "Data Entry must confirm and correct the value"},
    )
    assert correction_requested.status_code == 200
    assert correction_requested.json()["data"]["status"] == "REJECTED"

    correction = await client.patch(
        f"/api/v1/statistics/{second['id']}",
        headers=data_entry_headers,
        json={"value": "16000000000", "notes": "Corrected after publication"},
    )
    assert correction.status_code == 200
    assert Decimal(str(correction.json()["data"]["value"])) == Decimal("16000000000")
    await client.post(f"/api/v1/statistics/{second['id']}/submit", headers=data_entry_headers)
    second_approval = await client.post(
        f"/api/v1/statistics/{second['id']}/approve",
        headers=reviewer_headers,
        json={},
    )
    assert second_approval.status_code == 200

    current = await client.get(
        f"/api/v1/statistics?bank_id={bank['id']}&metric_code=TOTAL_REVENUE"
        "&current_verified_only=true",
        headers=reviewer_headers,
    )
    assert current.status_code == 200
    assert current.json()["meta"]["pagination"]["total"] == 1
    assert current.json()["data"][0]["version"] == 2

    direct_revision = await client.post(
        f"/api/v1/statistics/{second['id']}/revisions",
        headers=data_entry_headers,
        json={"reason": "Data Entry identified another possible correction"},
    )
    assert direct_revision.status_code == 201
    assert direct_revision.json()["data"]["status"] == "DRAFT"
    assert direct_revision.json()["data"]["version"] == 3

    superseded_revision = await client.post(
        f"/api/v1/statistics/{first['id']}/revisions",
        headers=data_entry_headers,
        json={"reason": "Old versions cannot branch"},
    )
    assert superseded_revision.status_code == 409
    assert superseded_revision.json()["error"]["code"] == "STATISTIC_NOT_CURRENT_APPROVED"


async def test_missing_values_and_unit_categories_are_validated(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    bank = await create_bank(client, admin_headers)
    base = {
        "bank_id": bank["id"],
        "year": 2016,
        "calendar_system": "ETHIOPIAN",
        "metric_code": "TOTAL_ASSETS",
    }
    missing_without_note = await client.post(
        "/api/v1/statistics",
        headers=admin_headers,
        json={**base, "is_missing": True},
    )
    assert missing_without_note.status_code == 422

    incompatible_unit = await client.post(
        "/api/v1/statistics",
        headers=admin_headers,
        json={**base, "value": "10", "unit_code": "COUNT"},
    )
    assert incompatible_unit.status_code == 409
    assert incompatible_unit.json()["error"]["code"] == "UNIT_CATEGORY_MISMATCH"

    explicit_missing = await client.post(
        "/api/v1/statistics",
        headers=admin_headers,
        json={**base, "is_missing": True, "notes": "Not reported in the source"},
    )
    assert explicit_missing.status_code == 201
    assert explicit_missing.json()["data"]["value"] is None


async def test_branch_and_infrastructure_history_can_be_recorded(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    bank = await create_bank(client, admin_headers)
    branches = await client.post(
        f"/api/v1/banks/{bank['id']}/branches",
        headers=admin_headers,
        json={
            "year": 2017,
            "calendar_system": "ETHIOPIAN",
            "addis_ababa_branches": 25,
            "regional_branches": 75,
            "nationwide_total_branches": 100,
            "branch_growth_percentage": "8.5",
        },
    )
    assert branches.status_code == 201
    assert branches.json()["data"]["reporting_period"]["label"] == "2017 E.C."

    infrastructure = await client.post(
        f"/api/v1/banks/{bank['id']}/infrastructure",
        headers=admin_headers,
        json={
            "headquarters_ownership": "OWNED",
            "building_name": "Phase Two Headquarters",
            "cost": "1250000000",
            "currency_code": "ETB",
            "number_of_floors": 18,
            "basement_floors": 3,
            "year_completed": 2016,
            "completion_calendar": "ETHIOPIAN",
            "status": "OPERATIONAL",
        },
    )
    assert infrastructure.status_code == 201

    branch_list = await client.get(f"/api/v1/banks/{bank['id']}/branches", headers=admin_headers)
    infrastructure_list = await client.get(
        f"/api/v1/banks/{bank['id']}/infrastructure", headers=admin_headers
    )
    assert len(branch_list.json()["data"]) == 1
    assert infrastructure_list.json()["data"][0]["building_name"] == "Phase Two Headquarters"
