from decimal import Decimal
from io import BytesIO

from httpx import AsyncClient
from openpyxl import load_workbook

from app.utils.formatting import format_compact_number, format_number


def test_report_number_formatting() -> None:
    assert format_compact_number(Decimal("7650000000")) == "7.65B"
    assert format_number(Decimal("123456.78")) == "123,456.78"


async def _create_approved_value(
    client: AsyncClient,
    headers: dict[str, str],
    *,
    bank_id: str,
    year: int,
    metric_code: str,
    value: str,
    confidence: str,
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
            "quality_confidence": confidence,
        },
    )
    assert created.status_code == 201
    statistic_id = created.json()["data"]["id"]
    submitted = await client.post(f"/api/v1/statistics/{statistic_id}/submit", headers=headers)
    assert submitted.status_code == 200
    approved = await client.post(
        f"/api/v1/statistics/{statistic_id}/approve", headers=headers, json={}
    )
    assert approved.status_code == 200


async def test_filtered_report_summary_exports_and_history(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    bank = await client.post(
        "/api/v1/banks",
        headers=admin_headers,
        json={"code": "RPT1", "name_en": "Reporting Bank"},
    )
    bank_id = bank.json()["data"]["id"]
    await _create_approved_value(
        client,
        admin_headers,
        bank_id=bank_id,
        year=2016,
        metric_code="TOTAL_REVENUE",
        value="100",
        confidence="HIGH",
    )
    await _create_approved_value(
        client,
        admin_headers,
        bank_id=bank_id,
        year=2017,
        metric_code="TOTAL_REVENUE",
        value="125",
        confidence="LOW",
    )

    summary = await client.get(
        "/api/v1/reports/summary",
        headers=admin_headers,
        params={"bank_id": bank_id, "year_from": 2016, "year_to": 2017},
    )
    assert summary.status_code == 200
    summary_data = summary.json()["data"]
    assert summary_data["approved_records"] == 2
    assert summary_data["banks"] == 1
    assert summary_data["metrics"] == 1
    assert summary_data["available_years"] == [2016, 2017]
    assert summary_data["confidence_counts"] == {"LOW": 1, "MEDIUM": 0, "HIGH": 1}

    csv_report = await client.get(
        "/api/v1/reports/export",
        headers=admin_headers,
        params={"format": "csv", "bank_id": bank_id, "confidence": "HIGH"},
    )
    assert csv_report.status_code == 200
    assert csv_report.headers["x-report-record-count"] == "1"
    assert csv_report.content.startswith(b"\xef\xbb\xbf")
    assert "Reporting Bank" in csv_report.text
    assert "125" not in csv_report.text

    excel_report = await client.get(
        "/api/v1/reports/export",
        headers=admin_headers,
        params={"format": "xlsx", "bank_id": bank_id},
    )
    assert excel_report.status_code == 200
    assert excel_report.content.startswith(b"PK")
    workbook = load_workbook(BytesIO(excel_report.content), read_only=True)
    sheet = workbook["Verified statistics"]
    assert sheet["G2"].value == 100
    assert sheet["G2"].number_format == "#,##0.00"

    pdf_report = await client.get(
        "/api/v1/reports/export",
        headers=admin_headers,
        params={"format": "pdf", "bank_id": bank_id},
    )
    assert pdf_report.status_code == 200
    assert pdf_report.content.startswith(b"%PDF")

    history = await client.get("/api/v1/reports/history", headers=admin_headers)
    assert history.status_code == 200
    history_data = history.json()["data"]
    assert [item["format"] for item in history_data[:3]] == ["PDF", "XLSX", "CSV"]
    assert history_data[0]["record_count"] == 2
