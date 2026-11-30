from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.importers.docx_extractor import ExtractedRow, extract_docx
from app.models.audit import AuditLog
from app.models.bank import Bank, BankProfile
from app.models.data_import import (
    ImportBatch,
    ImportBatchStatus,
    ImportRow,
    ImportRowStatus,
)
from app.models.operations import BankInfrastructure, BranchStatistic
from app.models.statistic import (
    CalendarSystem,
    Currency,
    MetricDefinition,
    QualityConfidence,
    ReportingPeriod,
    SourceType,
    StatisticSource,
    StatisticStatus,
    StatisticValue,
    Unit,
)
from app.models.user import User


def _checksum(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _extraction_counts(rows: list[ExtractedRow]) -> dict[str, int]:
    return {
        "total": len(rows),
        "ready": sum(row.status == "READY" for row in rows),
        "needs_review": sum(row.status == "NEEDS_REVIEW" for row in rows),
        "error": sum(row.status == "ERROR" for row in rows),
    }


def _write_artifact(
    *, source_path: Path, source_sha256: str, rows: list[ExtractedRow], artifact_dir: Path
) -> Path:
    artifact_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = artifact_dir / f"{source_path.stem}-{source_sha256[:12]}.json"
    payload = {
        "schema_version": 1,
        "source": {
            "name": source_path.name,
            "sha256": source_sha256,
            "logos_imported": False,
        },
        "summary": _extraction_counts(rows),
        "rows": [row.to_dict() for row in rows],
    }
    artifact_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8"
    )
    return artifact_path


async def _get_period(
    session: AsyncSession,
    cache: dict[tuple[str, int], ReportingPeriod],
    calendar: str,
    year: int,
) -> ReportingPeriod:
    key = (calendar, year)
    if key in cache:
        return cache[key]
    period = (
        await session.execute(
            select(ReportingPeriod).where(
                ReportingPeriod.calendar_system == calendar,
                ReportingPeriod.year == year,
            )
        )
    ).scalar_one_or_none()
    if period is None:
        calendar_value = CalendarSystem(calendar)
        period = ReportingPeriod(
            calendar_system=calendar_value,
            year=year,
            label=f"{year} {'E.C.' if calendar_value == CalendarSystem.ETHIOPIAN else 'G.C.'}",
            gregorian_start_year=year + 7 if calendar_value == CalendarSystem.ETHIOPIAN else year,
            gregorian_end_year=year + 8 if calendar_value == CalendarSystem.ETHIOPIAN else year,
        )
        session.add(period)
        await session.flush()
    cache[key] = period
    return period


async def _stage_rows(
    session: AsyncSession, batch: ImportBatch, rows: list[ExtractedRow]
) -> list[ImportRow]:
    staged: list[ImportRow] = []
    for row_number, row in enumerate(rows, start=1):
        entity = ImportRow(
            batch_id=batch.id,
            row_number=row_number,
            record_type=row.record_type,
            bank_source_name=row.bank_source_name,
            bank_code=row.bank_code,
            source_locator=row.source_locator,
            raw_label=row.raw_label,
            raw_year=row.raw_year,
            raw_value=row.raw_value,
            raw_unit=row.raw_unit,
            normalized_data=row.normalized_data,
            issues=row.issues,
            status=ImportRowStatus(row.status),
        )
        session.add(entity)
        staged.append(entity)
    await session.flush()
    return staged


async def _import_banks(
    session: AsyncSession, rows: list[ImportRow]
) -> tuple[dict[str, Bank], int]:
    banks: dict[str, Bank] = {}
    imported = 0
    for row in rows:
        if row.record_type != "BANK" or row.normalized_data is None or row.bank_code is None:
            continue
        data = row.normalized_data
        bank = (
            await session.execute(select(Bank).where(Bank.code == row.bank_code))
        ).scalar_one_or_none()
        if bank is None:
            bank = Bank(
                code=row.bank_code,
                name_en=str(data["name_en"]),
                name_am=str(data["name_am"]) if data.get("name_am") else None,
                short_name=str(data["short_name"]) if data.get("short_name") else None,
                bank_type=str(data["bank_type"]),
                ownership_type=str(data["ownership_type"]),
                is_active=True,
            )
            session.add(bank)
            await session.flush()
            imported += 1
        else:
            bank.name_am = bank.name_am or (str(data["name_am"]) if data.get("name_am") else None)
            bank.short_name = bank.short_name or (
                str(data["short_name"]) if data.get("short_name") else None
            )
        banks[row.bank_code] = bank
        row.status = ImportRowStatus.IMPORTED
        row.imported_entity_type = "Bank"
        row.imported_entity_id = str(bank.id)
    return banks, imported


async def _import_profiles(
    session: AsyncSession, rows: list[ImportRow], banks: dict[str, Bank]
) -> int:
    imported = 0
    for row in rows:
        if (
            row.record_type != "BANK_PROFILE"
            or row.normalized_data is None
            or row.bank_code not in banks
        ):
            continue
        bank = banks[row.bank_code]
        profile = (
            await session.execute(select(BankProfile).where(BankProfile.bank_id == bank.id))
        ).scalar_one_or_none()
        if profile is None:
            profile = BankProfile(bank_id=bank.id)
            session.add(profile)
            imported += 1
        data = row.normalized_data
        if profile.year_established is None and data.get("year_established") is not None:
            profile.year_established = int(str(data["year_established"]))
        if profile.establishment_calendar is None and data.get("establishment_calendar"):
            profile.establishment_calendar = str(data["establishment_calendar"])
        if profile.headquarters_address is None and data.get("headquarters_address"):
            profile.headquarters_address = str(data["headquarters_address"])
        row.status = ImportRowStatus.IMPORTED
        row.imported_entity_type = "BankProfile"
        await session.flush()
        row.imported_entity_id = str(profile.id)
    return imported


async def _import_branches(
    session: AsyncSession,
    rows: list[ImportRow],
    banks: dict[str, Bank],
    source: StatisticSource,
    actor: User,
    periods: dict[tuple[str, int], ReportingPeriod],
) -> int:
    imported = 0
    for row in rows:
        if row.record_type != "BRANCH" or row.normalized_data is None or row.bank_code not in banks:
            continue
        data = row.normalized_data
        period = await _get_period(
            session, periods, str(data["calendar_system"]), int(str(data["year"]))
        )
        bank = banks[row.bank_code]
        entity = (
            await session.execute(
                select(BranchStatistic).where(
                    BranchStatistic.bank_id == bank.id,
                    BranchStatistic.reporting_period_id == period.id,
                )
            )
        ).scalar_one_or_none()
        if entity is not None and entity.status == StatisticStatus.VERIFIED:
            row.status = ImportRowStatus.SKIPPED
            row.issues = [*row.issues, "Existing verified branch record was protected."]
            continue
        if entity is None:
            entity = BranchStatistic(
                bank_id=bank.id,
                reporting_period_id=period.id,
                addis_ababa_branches=int(str(data["addis_ababa_branches"])),
                regional_branches=int(str(data["regional_branches"])),
                nationwide_total_branches=int(str(data["nationwide_total_branches"])),
                source_id=source.id,
                status=StatisticStatus.NEEDS_REVIEW,
                notes="; ".join(row.issues) or row.source_locator,
                created_by_id=actor.id,
                updated_by_id=actor.id,
            )
            session.add(entity)
            imported += 1
        row.status = ImportRowStatus.IMPORTED
        row.imported_entity_type = "BranchStatistic"
        await session.flush()
        row.imported_entity_id = str(entity.id)
    return imported


async def _import_infrastructure(
    session: AsyncSession,
    rows: list[ImportRow],
    banks: dict[str, Bank],
    source: StatisticSource,
    actor: User,
    etb: Currency,
) -> int:
    imported = 0
    for row in rows:
        if (
            row.record_type != "INFRASTRUCTURE"
            or row.normalized_data is None
            or row.bank_code not in banks
        ):
            continue
        bank = banks[row.bank_code]
        existing = (
            await session.execute(
                select(BankInfrastructure).where(
                    BankInfrastructure.bank_id == bank.id,
                    BankInfrastructure.source_id == source.id,
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            row.status = ImportRowStatus.SKIPPED
            row.imported_entity_type = "BankInfrastructure"
            row.imported_entity_id = str(existing.id)
            continue
        data = row.normalized_data
        entity = BankInfrastructure(
            bank_id=bank.id,
            headquarters_ownership=str(data["headquarters_ownership"]),
            building_name=str(data["building_name"]) if data.get("building_name") else None,
            address=str(data["address"]) if data.get("address") else None,
            cost=Decimal(str(data["cost"])) if data.get("cost") else None,
            currency_id=etb.id if data.get("cost") else None,
            number_of_floors=int(str(data["number_of_floors"]))
            if data.get("number_of_floors") is not None
            else None,
            basement_floors=int(str(data["basement_floors"]))
            if data.get("basement_floors") is not None
            else None,
            height_meters=Decimal(str(data["height_meters"]))
            if data.get("height_meters") is not None
            else None,
            status=str(data["status"]) if data.get("status") else None,
            source_id=source.id,
            notes=str(data["notes"]) if data.get("notes") else row.source_locator,
            created_by_id=actor.id,
            updated_by_id=actor.id,
        )
        session.add(entity)
        await session.flush()
        imported += 1
        row.status = ImportRowStatus.IMPORTED
        row.imported_entity_type = "BankInfrastructure"
        row.imported_entity_id = str(entity.id)
    return imported


async def _import_statistics(
    session: AsyncSession,
    rows: list[ImportRow],
    banks: dict[str, Bank],
    source: StatisticSource,
    actor: User,
    periods: dict[tuple[str, int], ReportingPeriod],
) -> int:
    metrics = {
        metric.code: metric
        for metric in (await session.execute(select(MetricDefinition))).scalars().all()
    }
    units = {unit.code: unit for unit in (await session.execute(select(Unit))).scalars().all()}
    etb = (await session.execute(select(Currency).where(Currency.code == "ETB"))).scalar_one()
    imported = 0
    exact_seen: set[tuple[object, ...]] = set()
    version_cache = {
        (bank_id, period_id, metric_id): int(version)
        for bank_id, period_id, metric_id, version in (
            await session.execute(
                select(
                    StatisticValue.bank_id,
                    StatisticValue.reporting_period_id,
                    StatisticValue.metric_id,
                    func.max(StatisticValue.version),
                ).group_by(
                    StatisticValue.bank_id,
                    StatisticValue.reporting_period_id,
                    StatisticValue.metric_id,
                )
            )
        ).all()
    }
    pending: list[tuple[ImportRow, StatisticValue]] = []
    for row in rows:
        if (
            row.record_type != "STATISTIC"
            or row.normalized_data is None
            or row.bank_code not in banks
        ):
            continue
        data = row.normalized_data
        metric_code = str(data["metric_code"])
        metric = metrics.get(metric_code)
        unit = units.get(str(data["unit_code"]))
        if metric is None or unit is None:
            row.status = ImportRowStatus.ERROR
            row.issues = [*row.issues, "Required metric or unit catalog entry is missing."]
            continue
        signature = (
            row.bank_code,
            metric_code,
            data["calendar_system"],
            data["year"],
            data.get("value"),
            data["is_missing"],
        )
        if signature in exact_seen:
            row.status = ImportRowStatus.SKIPPED
            row.issues = [*row.issues, "Exact duplicate of another source representation."]
            continue
        exact_seen.add(signature)
        period = await _get_period(
            session, periods, str(data["calendar_system"]), int(str(data["year"]))
        )
        bank = banks[row.bank_code]
        version_key = (bank.id, period.id, metric.id)
        version = version_cache.get(version_key, 0) + 1
        version_cache[version_key] = version
        needs_review = bool(row.issues) or row.status == ImportRowStatus.NEEDS_REVIEW
        entity = StatisticValue(
            bank_id=bank.id,
            reporting_period_id=period.id,
            metric_id=metric.id,
            value=Decimal(str(data["value"])) if data.get("value") is not None else None,
            is_missing=bool(data["is_missing"]),
            original_value_text=row.raw_value,
            original_unit_text=row.raw_unit,
            unit_id=unit.id,
            currency_id=etb.id if metric.default_currency_id is not None else None,
            source_id=source.id,
            status=StatisticStatus.NEEDS_REVIEW if needs_review else StatisticStatus.DRAFT,
            quality_confidence=QualityConfidence.LOW if needs_review else QualityConfidence.HIGH,
            notes=f"{row.source_locator}. {'; '.join(row.issues)}".strip(),
            created_by_id=actor.id,
            updated_by_id=actor.id,
            version=version,
            is_current_approved=False,
        )
        session.add(entity)
        pending.append((row, entity))
        imported += 1
    await session.flush()
    for row, entity in pending:
        row.status = ImportRowStatus.IMPORTED
        row.imported_entity_type = "StatisticValue"
        row.imported_entity_id = str(entity.id)
    return imported


async def import_docx(
    session: AsyncSession,
    *,
    source_path: Path,
    artifact_dir: Path,
    actor_email: str,
) -> dict[str, Any]:
    source_path = source_path.resolve()  # noqa: ASYNC240
    if not source_path.is_file():
        raise FileNotFoundError(f"DOCX source does not exist: {source_path}")
    source_sha256 = _checksum(source_path)
    existing = (
        await session.execute(select(ImportBatch).where(ImportBatch.source_sha256 == source_sha256))
    ).scalar_one_or_none()
    if existing is not None:
        return {
            "batch_id": str(existing.id),
            "status": existing.status.value,
            "already_imported": True,
            "total_rows": existing.total_rows,
            "imported_rows": existing.imported_rows,
            "artifact_path": existing.artifact_path,
        }
    actor = (
        await session.execute(select(User).where(func.lower(User.email) == actor_email.lower()))
    ).scalar_one_or_none()
    if actor is None:
        raise ValueError(f"Import actor does not exist: {actor_email}")
    extracted = extract_docx(source_path)
    counts = _extraction_counts(extracted)
    artifact_path = _write_artifact(
        source_path=source_path,
        source_sha256=source_sha256,
        rows=extracted,
        artifact_dir=artifact_dir,
    )
    batch = ImportBatch(
        source_type="DOCX",
        source_name=source_path.name,
        source_path=str(source_path),
        source_sha256=source_sha256,
        status=ImportBatchStatus.EXTRACTED,
        total_rows=counts["total"],
        ready_rows=counts["ready"],
        review_rows=counts["needs_review"],
        error_rows=counts["error"],
        imported_rows=0,
        artifact_path=str(artifact_path.resolve()),
        notes="Bank logos intentionally excluded; they remain available for manual upload.",
        created_by_id=actor.id,
    )
    session.add(batch)
    await session.flush()
    staged = await _stage_rows(session, batch, extracted)
    source = StatisticSource(
        source_type=SourceType.DOCX,
        title="2018 Ethiopian Banks Statistical Analysis",
        organization="Addis Ababa City Administration Plan and Development Bureau",
        document_name=source_path.name,
        report_year=2018,
        page_or_section="Complete document; 23 bank sections",
        file_path=str(source_path),
        notes=f"SHA-256: {source_sha256}. Imported values are drafts or need review.",
        created_by_id=actor.id,
    )
    session.add(source)
    await session.flush()
    banks, banks_created = await _import_banks(session, staged)
    profiles_created = await _import_profiles(session, staged, banks)
    periods: dict[tuple[str, int], ReportingPeriod] = {}
    branches_created = await _import_branches(session, staged, banks, source, actor, periods)
    etb = (await session.execute(select(Currency).where(Currency.code == "ETB"))).scalar_one()
    infrastructure_created = await _import_infrastructure(
        session, staged, banks, source, actor, etb
    )
    statistics_created = await _import_statistics(session, staged, banks, source, actor, periods)
    batch.imported_rows = sum(row.status == ImportRowStatus.IMPORTED for row in staged)
    unresolved = sum(
        row.status in {ImportRowStatus.NEEDS_REVIEW, ImportRowStatus.ERROR} for row in staged
    )
    batch.status = ImportBatchStatus.PARTIAL if unresolved else ImportBatchStatus.IMPORTED
    session.add(
        AuditLog(
            actor_user_id=actor.id,
            action="DOCX_IMPORT",
            entity_type="ImportBatch",
            entity_id=str(batch.id),
            old_values=None,
            new_values={
                "source_sha256": source_sha256,
                "banks_created": banks_created,
                "profiles_created": profiles_created,
                "branches_created": branches_created,
                "infrastructure_created": infrastructure_created,
                "statistics_created": statistics_created,
                "unresolved_rows": unresolved,
                "logos_imported": False,
            },
            reason="Import company and statistical data from approved DOCX source",
            ip_address=None,
            occurred_at=datetime.now(UTC),
        )
    )
    await session.commit()
    return {
        "batch_id": str(batch.id),
        "status": batch.status.value,
        "already_imported": False,
        "total_rows": batch.total_rows,
        "ready_rows": batch.ready_rows,
        "review_rows": batch.review_rows,
        "error_rows": batch.error_rows,
        "imported_rows": batch.imported_rows,
        "banks_created": banks_created,
        "profiles_created": profiles_created,
        "branches_created": branches_created,
        "infrastructure_created": infrastructure_created,
        "statistics_created": statistics_created,
        "unresolved_rows": unresolved,
        "artifact_path": batch.artifact_path,
        "logos_imported": False,
    }
