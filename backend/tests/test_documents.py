from httpx import AsyncClient


async def test_source_documents_are_versioned_downloadable_and_counted(
    client: AsyncClient, admin_headers: dict[str, str]
) -> None:
    bank_response = await client.post(
        "/api/v1/banks",
        headers=admin_headers,
        json={"code": "DOC", "name_en": "Document Test Bank"},
    )
    bank_id = bank_response.json()["data"]["id"]
    form = {
        "bank_id": bank_id,
        "year": "2017",
        "calendar_system": "ETHIOPIAN",
        "title": "Annual report",
    }
    first = await client.post(
        "/api/v1/documents",
        headers=admin_headers,
        data=form,
        files={"file": ("annual-report.pdf", b"%PDF-1.4\nsource", "application/pdf")},
    )
    assert first.status_code == 200
    document = first.json()["data"]
    assert document["document_version"] == 1
    assert document["bank_id"] == bank_id
    assert document["report_year"] == 2017

    second = await client.post(
        "/api/v1/documents",
        headers=admin_headers,
        data=form,
        files={"file": ("annual-report-revised.pdf", b"%PDF-1.4\nrevision", "application/pdf")},
    )
    assert second.status_code == 200
    assert second.json()["data"]["document_version"] == 2

    listing = await client.get(
        f"/api/v1/documents?bank_id={bank_id}&year=2017", headers=admin_headers
    )
    assert listing.status_code == 200
    assert len(listing.json()["data"]) == 2

    coverage = await client.get("/api/v1/documents/coverage?year=2017", headers=admin_headers)
    assert coverage.status_code == 200
    assert coverage.json()["data"]["percentage"] == 100

    public_download = await client.get(f"/api/v1/media/{document['file_path']}")
    assert public_download.status_code == 404

    unauthenticated_download = await client.get(
        f"/api/v1/documents/{document['id']}/download"
    )
    assert unauthenticated_download.status_code == 401

    download = await client.get(
        f"/api/v1/documents/{document['id']}/download", headers=admin_headers
    )
    assert download.status_code == 200
    assert download.content == b"%PDF-1.4\nsource"
