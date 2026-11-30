from httpx import AsyncClient

from app.analytics.calculations import correlation, describe, indexed, interpret_series


def test_descriptive_calculations_and_interpretation_are_deterministic() -> None:
    points = [
        {"year": 2015, "value": 100.0},
        {"year": 2016, "value": 120.0},
        {"year": 2017, "value": 150.0},
    ]
    summary = describe(points)
    assert summary["count"] == 3
    assert summary["mean"] == 123.33333333333333
    assert summary["median"] == 120.0
    assert summary["minimum"] == 100.0
    assert summary["maximum"] == 150.0
    assert summary["percentage_change"] == 50.0
    assert indexed(points)[-1]["value"] == 150.0
    assert correlation(points, points) == 1.0
    assert "increased by 50.0%" in interpret_series("Revenue", points)[0]


async def _approved_statistic(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    bank_id: str,
    year: int,
    metric_code: str,
    value: str,
) -> None:
    created = await client.post(
        "/api/v1/statistics",
        headers=headers,
        json={
            "bank_id": bank_id,
            "year": year,
            "calendar_system": "ETHIOPIAN",
            "metric_code": metric_code,
            "value": value,
            "quality_confidence": "HIGH",
        },
    )
    assert created.status_code == 201
    statistic_id = created.json()["data"]["id"]
    assert (
        await client.post(f"/api/v1/statistics/{statistic_id}/submit", headers=headers)
    ).status_code == 200
    assert (
        await client.post(f"/api/v1/statistics/{statistic_id}/approve", headers=headers, json={})
    ).status_code == 200


async def test_analytics_dashboard_bank_detail_and_comparison(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    first_response = await client.post(
        "/api/v1/banks",
        headers=admin_headers,
        json={"code": "ANA1", "name_en": "Analytics One Bank"},
    )
    second_response = await client.post(
        "/api/v1/banks",
        headers=admin_headers,
        json={"code": "ANA2", "name_en": "Analytics Two Bank"},
    )
    first_id = first_response.json()["data"]["id"]
    second_id = second_response.json()["data"]["id"]

    for year, revenue, expense, profit in (
        (2016, "100", "70", "20"),
        (2017, "120", "80", "30"),
    ):
        for metric_code, value in (
            ("TOTAL_REVENUE", revenue),
            ("TOTAL_EXPENSE", expense),
            ("PROFIT_BEFORE_TAX", profit),
        ):
            await _approved_statistic(
                client,
                admin_headers,
                bank_id=first_id,
                year=year,
                metric_code=metric_code,
                value=value,
            )
    for year, value in ((2016, "80"), (2017, "100")):
        await _approved_statistic(
            client,
            admin_headers,
            bank_id=second_id,
            year=year,
            metric_code="TOTAL_REVENUE",
            value=value,
        )

    dashboard = await client.get("/api/v1/analytics/dashboard", headers=admin_headers)
    assert dashboard.status_code == 200
    dashboard_data = dashboard.json()["data"]
    assert dashboard_data["kpis"]["current_verified_records"] == 8
    assert dashboard_data["available_years"] == [2016, 2017]
    revenue_series = next(
        item for item in dashboard_data["metric_trends"] if item["metric_code"] == "TOTAL_REVENUE"
    )
    assert revenue_series["points"][-1]["value"] == 220.0

    historical_ranking = await client.get(
        "/api/v1/analytics/dashboard",
        headers=admin_headers,
        params={"year_from": 2016, "year_to": 2017, "ranking_year": 2016},
    )
    assert historical_ranking.status_code == 200
    historical_revenue = next(
        item
        for item in historical_ranking.json()["data"]["rankings"]
        if item["metric_code"] == "TOTAL_REVENUE"
    )
    assert [entry["year"] for entry in historical_revenue["entries"]] == [2016, 2016]
    assert [entry["value"] for entry in historical_revenue["entries"]] == [100.0, 80.0]

    detail = await client.get(f"/api/v1/analytics/banks/{first_id}", headers=admin_headers)
    assert detail.status_code == 200
    detail_data = detail.json()["data"]
    profit_margin = next(
        item for item in detail_data["ratio_series"] if item["metric_code"] == "PROFIT_MARGIN"
    )
    assert profit_margin["points"][-1]["value"] == 25.0
    assert detail_data["completeness"]["percentage"] == 50.0

    comparison = await client.get(
        "/api/v1/analytics/compare",
        headers=admin_headers,
        params=[
            ("bank_ids", first_id),
            ("bank_ids", second_id),
            ("metric_codes", "TOTAL_REVENUE"),
            ("mode", "INDEXED"),
        ],
    )
    assert comparison.status_code == 200
    comparison_data = comparison.json()["data"]
    assert comparison_data["mode"] == "INDEXED"
    assert len(comparison_data["series"]) == 2
    assert all(item["points"][0]["value"] == 100 for item in comparison_data["series"])
